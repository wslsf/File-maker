"""
主窗口
- 整合所有 UI 组件（InputPanel, PreviewTable, ProgressDialog, etc.）
- 连接信号槽
- 后台线程处理解析和创建
- 配置持久化
"""
import os

from PyQt6.QtWidgets import (
    QMainWindow, QVBoxLayout, QHBoxLayout, QWidget, QPushButton,
    QLabel, QFileDialog, QMessageBox, QComboBox, QCheckBox,
    QGroupBox, QGridLayout, QLineEdit, QFrame, QSplitter,
    QApplication,
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal, QTimer
from PyQt6.QtGui import QAction

from ui.input_panel import InputPanel
from ui.preview_table import PreviewTable
from ui.progress_dialog import ProgressDialog, CreateResult
from ui.import_preview import ImportPreviewDialog
from ui.history_dialog import HistoryDialog
from core.parser_engine import ParserEngine
from core.name_pipeline import NamePipeline
from core.folder_creator import FolderCreator
from core.template_engine import TemplateEngine
from core.config_manager import ConfigManager


class CreateWorker(QThread):
    """后台创建线程"""
    progress = pyqtSignal(int, int, str, str, str)  # current, total, name, status, message
    finished = pyqtSignal(dict)
    cancelled = pyqtSignal()

    def __init__(self, names, target_dir, rename_strategy, subfolder_template):
        super().__init__()
        self.names = names
        self.target_dir = target_dir
        self.rename_strategy = rename_strategy
        self.subfolder_template = subfolder_template
        self.creator = FolderCreator()

    def run(self):
        def on_progress(current, total, name, status, message):
            self.progress.emit(current, total, name, status, message)

        result = self.creator.create_all(
            names=self.names,
            target_dir=self.target_dir,
            rename_strategy=self.rename_strategy,
            on_progress=on_progress,
            subfolder_template=self.subfolder_template,
        )
        self.finished.emit(result)

    def cancel(self):
        self.creator.cancel()


class ParseWorker(QThread):
    """后台解析线程"""
    parsed = pyqtSignal(object, str)  # (list[dict], suggested_col)
    error = pyqtSignal(str)

    def __init__(self, file_path):
        super().__init__()
        self.file_path = file_path

    def run(self):
        try:
            data, suggested = ParserEngine.parse(self.file_path)
            self.parsed.emit(data, suggested)
        except Exception as e:
            self.error.emit(str(e))


class MainWindow(QMainWindow):
    """主窗口"""

    def __init__(self):
        super().__init__()
        self.config = ConfigManager()
        self.name_pipeline = NamePipeline()
        self.template_engine = TemplateEngine()
        self._current_names: list[str] = []
        self._debounce_timer = QTimer(self)
        self._debounce_timer.setSingleShot(True)
        self._debounce_timer.setInterval(200)
        self._debounce_timer.timeout.connect(self._process_input_text)
        self._setup_ui()
        self._setup_menu()
        self._load_config()
        self._setup_connections()

    def _setup_ui(self):
        self.setWindowTitle("批量新建文件夹工具")
        self.setMinimumSize(800, 700)

        # 中央部件
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QVBoxLayout(central)
        main_layout.setContentsMargins(12, 12, 12, 12)
        main_layout.setSpacing(10)

        # ── 输入面板 ──
        self.input_panel = InputPanel()
        main_layout.addWidget(self.input_panel)

        # ── 预览表格 ──
        self.preview_table = PreviewTable()
        main_layout.addWidget(self.preview_table, stretch=1)

        # ── 底部操作栏 ──
        bottom_frame = QFrame()
        bottom_frame.setFrameStyle(QFrame.Shape.StyledPanel)
        bottom_layout = QGridLayout(bottom_frame)
        bottom_layout.setContentsMargins(12, 8, 12, 8)

        # 目标目录
        bottom_layout.addWidget(QLabel("目标目录:"), 0, 0)
        self.dir_edit = QLineEdit()
        self.dir_edit.setPlaceholderText("请选择文件夹创建位置...")
        self.dir_edit.setReadOnly(True)
        bottom_layout.addWidget(self.dir_edit, 0, 1)
        self.btn_browse = QPushButton("📂 浏览")
        self.btn_browse.setFixedWidth(80)
        bottom_layout.addWidget(self.btn_browse, 0, 2)
        self.btn_history = QPushButton("📜 历史")
        self.btn_history.setFixedWidth(80)
        bottom_layout.addWidget(self.btn_history, 0, 3)

        # 子文件夹模板
        bottom_layout.addWidget(QLabel("子目录模板:"), 1, 0)
        self.template_edit = QLineEdit()
        self.template_edit.setPlaceholderText("例如: 文档,图纸,照片  （用逗号分隔）")
        bottom_layout.addWidget(self.template_edit, 1, 1)
        self.chk_subfolder = QCheckBox("启用子目录模板")
        self.chk_subfolder.setChecked(False)
        bottom_layout.addWidget(self.chk_subfolder, 1, 2)

        # 重名策略
        bottom_layout.addWidget(QLabel("重名处理:"), 2, 0)
        self.combo_rename = QComboBox()
        self.combo_rename.addItems([
            "自动加后缀 (1)(2)(3)...",
            "跳过已存在的",
            "覆盖已存在的",
        ])
        bottom_layout.addWidget(self.combo_rename, 2, 1)

        # 层级创建
        self.chk_hierarchy = QCheckBox("✓ 启用层级创建（A/B/C）")
        self.chk_hierarchy.setChecked(True)
        bottom_layout.addWidget(self.chk_hierarchy, 2, 2)

        # 创建按钮
        self.btn_create = QPushButton("🚀 开始创建")
        self.btn_create.setMinimumHeight(40)
        self.btn_create.setStyleSheet("""
            QPushButton {
                padding: 8px 40px;
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #4a90d9, stop:1 #357abd);
                color: white;
                border: none;
                border-radius: 6px;
                font-size: 16px;
                font-weight: bold;
            }
            QPushButton:hover { background: #2a6cb5; }
            QPushButton:pressed { background: #1a5ca5; }
            QPushButton:disabled { background: #ccc; }
        """)
        bottom_layout.addWidget(self.btn_create, 3, 1, 1, 3, Qt.AlignmentFlag.AlignCenter)

        main_layout.addWidget(bottom_frame)

    def _setup_menu(self):
        menubar = self.menuBar()
        file_menu = menubar.addMenu("文件(&F)")
        file_menu.addAction("导入 TXT(&T)...", lambda: self.input_panel._import_file("txt"))
        file_menu.addAction("导入 CSV(&C)...", lambda: self.input_panel._import_file("csv"))
        file_menu.addAction("导入 Excel(&E)...", lambda: self.input_panel._import_file("excel"))
        file_menu.addSeparator()
        file_menu.addAction("退出(&Q)", self.close)

        view_menu = menubar.addMenu("查看(&V)")
        view_menu.addAction("历史记录(&H)...", self._show_history)
        view_menu.addAction("清空全部(&C)", self._clear_all)

        help_menu = menubar.addMenu("帮助(&H)")
        help_menu.addAction("关于(&A)", self._show_about)

    def _setup_connections(self):
        # 输入面板
        self.input_panel.text_changed.connect(self._on_text_changed_debounce)
        self.input_panel.file_imported.connect(self._on_file_imported)

        # 预览表格
        self.preview_table.data_changed.connect(self._on_preview_data_changed)

        # 底部栏
        self.btn_browse.clicked.connect(self._browse_target_dir)
        self.btn_history.clicked.connect(self._show_history)
        self.btn_create.clicked.connect(self._start_create)

    # ── 输入处理 ──
    def _on_text_changed_debounce(self, text: str):
        """输入变化防抖"""
        self._debounce_timer.start()

    def _process_input_text(self):
        """处理手动输入的文本"""
        text = self.input_panel.get_text()
        if not text.strip():
            self._current_names = []
            self.preview_table.set_names([])
            return

        lines = [l.rstrip("\n\r") for l in text.split("\n") if l.strip()]
        # 模板展开
        expanded = self.template_engine.expand_many(lines)
        # 流水线处理
        cleaned = self.name_pipeline.process_full(
            expanded, enable_hierarchy=self.chk_hierarchy.isChecked()
        )
        self._current_names = cleaned
        self.preview_table.set_names(cleaned)

    def _on_preview_data_changed(self, names: list[str]):
        """预览表数据变化时同步"""
        self._current_names = list(names)

    # ── 文件导入 ──
    def _on_file_imported(self, file_path: str):
        """文件导入后的处理"""
        self.parse_worker = ParseWorker(file_path)
        self.parse_worker.parsed.connect(self._on_parse_done)
        self.parse_worker.error.connect(self._on_parse_error)
        self.parse_worker.start()

    def _on_parse_done(self, data: list[dict], suggested_col: str):
        """解析完成 → 弹出预览对话框"""
        if not data:
            QMessageBox.information(self, "提示", "文件为空，没有读取到数据")
            return

        dialog = ImportPreviewDialog(
            file_path=self.parse_worker.file_path,
            raw_data=data,
            suggested_col=suggested_col,
            parent=self,
        )
        dialog.confirmed.connect(self._on_import_confirmed)
        dialog.exec()

    def _on_import_confirmed(self, names: list[str]):
        """导入确认 → 追加到预览表"""
        # 整合到当前名称列表
        all_names = list(self._current_names) + names
        cleaned = self.name_pipeline.process_full(
            all_names, enable_hierarchy=self.chk_hierarchy.isChecked()
        )
        self._current_names = cleaned
        self.preview_table.set_names(cleaned)
        # 回显到输入框
        current_text = self.input_panel.get_text()
        new_text = "\n".join(names)
        if current_text.strip():
            self.input_panel.append_text("\n" + new_text)
        else:
            self.input_panel.set_text(new_text)

    def _on_parse_error(self, error_msg: str):
        QMessageBox.critical(self, "解析错误", f"文件解析失败:\n{error_msg}")

    # ── 目标目录 ──
    def _browse_target_dir(self):
        dir_path = QFileDialog.getExistingDirectory(
            self, "选择目标目录", self.dir_edit.text() or self.config.get_last_target_dir()
        )
        if dir_path:
            self.dir_edit.setText(dir_path)
            self.config.set_last_target_dir(dir_path)

    # ── 历史记录 ──
    def _show_history(self):
        history = self.config.get_history()
        if not history:
            QMessageBox.information(self, "历史记录", "暂无历史记录")
            return
        dialog = HistoryDialog(history, parent=self)
        dialog.history_loaded.connect(self._on_history_loaded)
        if dialog.exec() == HistoryDialog.Accepted:
            # 如果历史已被清除，保存
            self.config.save()

    def _on_history_loaded(self, names: list[str]):
        """加载历史名称"""
        self.input_panel.set_text("\n".join(names))
        # 触发处理
        cleaned = self.name_pipeline.process_full(
            names, enable_hierarchy=self.chk_hierarchy.isChecked()
        )
        self._current_names = cleaned
        self.preview_table.set_names(cleaned)

    # ── 创建文件夹 ──
    def _start_create(self):
        names = self._current_names
        if not names:
            QMessageBox.warning(self, "提示", "没有可创建的文件夹名称")
            return

        target_dir = self.dir_edit.text()
        if not target_dir or not os.path.isdir(target_dir):
            QMessageBox.warning(self, "提示", "请先选择有效的目标目录")
            return

        # 解析重名策略
        rename_map = {
            "自动加后缀 (1)(2)(3)...": "suffix",
            "跳过已存在的": "skip",
            "覆盖已存在的": "overwrite",
        }
        rename_strategy = rename_map.get(self.combo_rename.currentText(), "suffix")

        # 解析子文件夹模板
        subfolder_template = []
        if self.chk_subfolder.isChecked():
            template_text = self.template_edit.text().strip()
            if template_text:
                subfolder_template = [s.strip() for s in template_text.split(",") if s.strip()]

        # 禁用按钮
        self.btn_create.setEnabled(False)
        self.btn_create.setText("⏳ 创建中...")

        # 创建进度弹窗
        self.progress_dialog = ProgressDialog(len(names), parent=self)
        self.progress_dialog.cancelled.connect(self._on_create_cancelled)

        # 启动后台线程
        self.create_worker = CreateWorker(
            names=names,
            target_dir=target_dir,
            rename_strategy=rename_strategy,
            subfolder_template=subfolder_template,
        )
        self.create_worker.progress.connect(self._on_create_progress)
        self.create_worker.finished.connect(self._on_create_finished)
        self.create_worker.start()

        self.progress_dialog.exec()

    def _on_create_progress(self, current: int, total: int, name: str, status: str, message: str):
        self.progress_dialog.update_progress(current, name)
        result = CreateResult(name=name, status=status, message=message)
        self.progress_dialog.append_log(result)

    def _on_create_finished(self, result: dict):
        success = result.get("success", 0)
        skipped = result.get("skipped", 0)
        failed = result.get("failed", 0)

        self.progress_dialog.finish(success, skipped, failed)

        # 保存历史
        self.config.add_history(
            names=self._current_names,
            target_dir=self.dir_edit.text(),
            created_count=success,
            skipped_count=skipped,
            failed_count=failed,
        )

        # 恢复按钮
        self.btn_create.setEnabled(True)
        self.btn_create.setText("🚀 开始创建")

    def _on_create_cancelled(self):
        self.create_worker.cancel()

    # ── 配置 ──
    def _load_config(self):
        """加载配置"""
        dir_path = self.config.get_last_target_dir()
        if os.path.isdir(dir_path):
            self.dir_edit.setText(dir_path)

        template = self.config.get_subfolder_template()
        if template:
            self.template_edit.setText(",".join(template))

        strategy = self.config.get_rename_strategy()
        strategy_map = {
            "suffix": "自动加后缀 (1)(2)(3)...",
            "skip": "跳过已存在的",
            "overwrite": "覆盖已存在的",
        }
        idx = self.combo_rename.findText(strategy_map.get(strategy, ""))
        if idx >= 0:
            self.combo_rename.setCurrentIndex(idx)

        # 恢复窗口几何
        geometry = self.config.get_window_geometry()
        if geometry:
            try:
                self.restoreGeometry(bytes(geometry, "latin-1") if isinstance(geometry, str) else geometry)
            except Exception:
                pass

    def _clear_all(self):
        self.input_panel.clear_all()
        self.preview_table.clear_all()
        self._current_names = []

    def closeEvent(self, event):
        """保存配置后关闭"""
        self.config.set_window_geometry(self.saveGeometry())
        self.config.save()
        super().closeEvent(event)

    @staticmethod
    def _show_about():
        QMessageBox.about(None, "关于",
                          "批量新建文件夹工具 v1.0\n\n"
                          "功能：从 TXT / CSV / Excel 文件或手动输入中提取名称，批量创建文件夹。\n\n"
                          "技术：Python + PyQt6\n"
                          "绿色免安装版，无需 Python 环境即可运行。")
