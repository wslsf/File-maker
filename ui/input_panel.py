"""
输入面板组件
- 多行文本框（手动输入/粘贴）
- 导入 TXT / CSV / Excel 按钮
- 拖拽文件导入
"""
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
    QTextEdit, QLabel, QFrame, QFileDialog, QMessageBox,
)
from PyQt6.QtCore import Qt, pyqtSignal, QTimer
from PyQt6.QtGui import QDragEnterEvent, QDropEvent
import os


class InputPanel(QFrame):
    """输入面板：手动输入 + 文件导入"""

    # 信号：文本内容变化（防抖后发射）
    text_changed = pyqtSignal(str)
    # 信号：导入文件（发射文件路径）
    file_imported = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._debounce_timer = QTimer(self)
        self._debounce_timer.setSingleShot(True)
        self._debounce_timer.setInterval(200)
        self._debounce_timer.timeout.connect(self._emit_text)
        self._setup_ui()
        self._setup_connections()

    def _setup_ui(self):
        self.setFrameStyle(QFrame.Shape.StyledPanel)
        self.setAcceptDrops(True)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)

        # ── 标题行 ──
        title_layout = QHBoxLayout()
        lbl = QLabel("📝 输入文件夹名称")
        lbl.setStyleSheet("font-size: 14px; font-weight: bold;")
        title_layout.addWidget(lbl)
        title_layout.addStretch()
        layout.addLayout(title_layout)

        # ── 文本框区域 ──
        self.text_edit = QTextEdit()
        self.text_edit.setPlaceholderText(
            "每行输入一个文件夹名称…\n\n"
            "💡 支持层级：省份/城市/区县  （自动创建嵌套文件夹）\n"
            "💡 支持模板：项目{01~10}     （展开为 项目01~项目10）\n"
            "💡 粘贴(TXT/CSV)：Ctrl+V 直接粘贴表格内容，自动按行拆分\n"
            "💡 拖拽文件到此处也可导入"
        )
        self.text_edit.setMinimumHeight(150)
        self.text_edit.setMaximumHeight(250)
        self.text_edit.setStyleSheet("""
            QTextEdit {
                font-size: 13px;
                padding: 8px;
                border: 2px dashed #aaa;
                border-radius: 6px;
                background-color: #fafafa;
            }
            QTextEdit:focus {
                border-color: #4a90d9;
                background-color: #fff;
            }
        """)
        layout.addWidget(self.text_edit)

        # ── 按钮行 ──
        btn_layout = QHBoxLayout()

        self.btn_import_txt = QPushButton("📄 导入 TXT")
        self.btn_import_csv = QPushButton("📊 导入 CSV")
        self.btn_import_excel = QPushButton("📗 导入 Excel")

        for btn in (self.btn_import_txt, self.btn_import_csv, self.btn_import_excel):
            btn.setMinimumHeight(32)
            btn.setStyleSheet("""
                QPushButton {
                    padding: 4px 16px;
                    border: 1px solid #ccc;
                    border-radius: 4px;
                    background: #f0f0f0;
                    font-size: 13px;
                }
                QPushButton:hover { background: #e0e0e0; border-color: #4a90d9; }
                QPushButton:pressed { background: #d0d0d0; }
            """)

        btn_layout.addWidget(self.btn_import_txt)
        btn_layout.addWidget(self.btn_import_csv)
        btn_layout.addWidget(self.btn_import_excel)
        btn_layout.addStretch()

        self.btn_clear = QPushButton("🗑 清空")
        self.btn_clear.setMinimumHeight(32)
        self.btn_clear.setStyleSheet("""
            QPushButton {
                padding: 4px 16px;
                border: 1px solid #ccc;
                border-radius: 4px;
                background: #fff0f0;
                font-size: 13px;
                color: #c00;
            }
            QPushButton:hover { background: #ffe0e0; border-color: #c00; }
            QPushButton:pressed { background: #ffd0d0; }
        """)
        btn_layout.addWidget(self.btn_clear)

        layout.addLayout(btn_layout)

        # ── 提示标签 ──
        self.info_label = QLabel("")
        self.info_label.setStyleSheet("color: #666; font-size: 12px;")
        layout.addWidget(self.info_label)

    def _setup_connections(self):
        self.text_edit.textChanged.connect(self._on_text_changed)
        self.btn_import_txt.clicked.connect(lambda: self._import_file("txt"))
        self.btn_import_csv.clicked.connect(lambda: self._import_file("csv"))
        self.btn_import_excel.clicked.connect(lambda: self._import_file("excel"))
        self.btn_clear.clicked.connect(self.clear_all)

    # ── 防抖 ──
    def _on_text_changed(self):
        self._debounce_timer.start()

    def _emit_text(self):
        text = self.text_edit.toPlainText()
        self.text_changed.emit(text)
        lines = [l.strip() for l in text.split("\n") if l.strip()]
        self.info_label.setText(f"已识别 {len(lines)} 个名称" if lines else "")

    # ── 文件导入 ──
    def _import_file(self, fmt):
        filters = {
            "txt": "文本文件 (*.txt);;所有文件 (*.*)",
            "csv": "CSV/TSV 文件 (*.csv *.tsv);;所有文件 (*.*)",
            "excel": "Excel 文件 (*.xlsx *.xls);;所有文件 (*.*)",
        }
        file_path, _ = QFileDialog.getOpenFileName(
            self, "选择文件", "", filters.get(fmt, "所有文件 (*.*)")
        )
        if file_path:
            self.file_imported.emit(file_path)

    # ── 拖拽导入文件 ──
    def dragEnterEvent(self, event: QDragEnterEvent):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event: QDropEvent):
        for url in event.mimeData().urls():
            path = url.toLocalFile()
            if os.path.isfile(path):
                ext = os.path.splitext(path)[1].lower()
                if ext in (".txt", ".csv", ".tsv", ".xlsx", ".xls"):
                    self.file_imported.emit(path)
                    return
        QMessageBox.warning(self, "不支持", "请拖入 TXT / CSV / TSV / Excel 文件")

    # ── 公共方法 ──
    def get_text(self) -> str:
        return self.text_edit.toPlainText()

    def set_text(self, text: str):
        self.text_edit.setPlainText(text)

    def append_text(self, text: str):
        current = self.text_edit.toPlainText()
        if current and not current.endswith("\n"):
            text = "\n" + text
        self.text_edit.append(text)

    def clear_all(self):
        self.text_edit.clear()
        self.info_label.clear()
