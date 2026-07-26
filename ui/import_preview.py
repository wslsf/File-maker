"""
导入文件回显对话框
导入 TXT / CSV / Excel 后弹出，展示：
- 文件路径、识别格式
- 原始数据 ↔ 清洗后文件夹名对照
- 列选择下拉（CSV/Excel）
- 有效/无效统计
- 确认/取消 按钮
"""
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QTableWidget, QTableWidgetItem, QHeaderView, QComboBox,
    QGroupBox, QGridLayout, QFrame, QMessageBox,
)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QColor, QFont
import os


class ImportPreviewDialog(QDialog):
    """导入文件预览对话框"""

    confirmed = pyqtSignal(list)  # 确认后发射清洗后的名称列表

    def __init__(self, file_path: str, raw_data: list[dict],
                 suggested_col: str = None, parent=None):
        """
        :param file_path: 导入的文件路径
        :param raw_data: 原始数据，每行一个 dict
        :param suggested_col: 建议提取的列名
        """
        super().__init__(parent)
        self.file_path = file_path
        self.raw_data = raw_data
        self.suggested_col = suggested_col or ""
        self._names: list[str] = []
        self._setup_ui()
        self._populate()

    def _setup_ui(self):
        self.setWindowTitle("📋 导入预览")
        self.setMinimumSize(700, 500)
        self.setModal(True)

        layout = QVBoxLayout(self)

        # ── 文件信息 ──
        info_group = QGroupBox("文件信息")
        info_layout = QGridLayout(info_group)

        ext = os.path.splitext(self.file_path)[1].lower()
        fmt_map = {".txt": "文本文件 (TXT)", ".csv": "CSV 表格",
                   ".tsv": "TSV 表格", ".xlsx": "Excel 工作簿",
                   ".xls": "Excel 工作簿 (97-2003)"}
        fmt = fmt_map.get(ext, "未知格式")

        info_layout.addWidget(QLabel("文件路径："), 0, 0)
        info_layout.addWidget(QLabel(self.file_path), 0, 1)
        info_layout.addWidget(QLabel("识别格式："), 1, 0)
        info_layout.addWidget(QLabel(fmt), 1, 1)

        # 列选择（CSV/Excel 多列时显示）
        self.col_combo = QComboBox()
        if self.raw_data and len(self.raw_data[0]) > 1:
            info_layout.addWidget(QLabel("选择列："), 2, 0)
            info_layout.addWidget(self.col_combo, 2, 1)
            self.col_combo.currentTextChanged.connect(self._on_col_changed)

        layout.addWidget(info_group)

        # ── 数据预览表 ──
        preview_group = QGroupBox("数据预览（原始 → 文件夹名）")
        preview_layout = QVBoxLayout(preview_group)

        self.table = QTableWidget()
        self.table.setColumnCount(4)
        self.table.setHorizontalHeaderLabels(["#", "原始数据", "→ 文件夹名称", "状态"])
        self.table.horizontalHeader().setStretchLastSection(False)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.verticalHeader().setVisible(False)

        preview_layout.addWidget(self.table)
        layout.addWidget(preview_group)

        # ── 统计信息 ──
        self.stats_label = QLabel("")
        self.stats_label.setStyleSheet(
            "font-size: 13px; color: #333; padding: 4px 0;"
        )
        layout.addWidget(self.stats_label)

        # ── 按钮 ──
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        self.btn_cancel = QPushButton("取消")
        self.btn_cancel.setMinimumHeight(32)
        self.btn_cancel.clicked.connect(self.reject)
        self.btn_confirm = QPushButton("✅ 确认导入")
        self.btn_confirm.setMinimumHeight(32)
        self.btn_confirm.setStyleSheet("""
            QPushButton {
                padding: 6px 24px;
                background: #4a90d9;
                color: white;
                border: none;
                border-radius: 4px;
                font-size: 14px;
                font-weight: bold;
            }
            QPushButton:hover { background: #357abd; }
            QPushButton:pressed { background: #2a6cb5; }
        """)
        self.btn_confirm.clicked.connect(self._on_confirm)
        btn_layout.addWidget(self.btn_cancel)
        btn_layout.addWidget(self.btn_confirm)
        layout.addLayout(btn_layout)

    def _populate(self):
        if not self.raw_data:
            return

        # 填充列选择
        columns = list(self.raw_data[0].keys())
        if len(columns) > 1:
            self.col_combo.clear()
            self.col_combo.addItems(columns)
            if self.suggested_col in columns:
                self.col_combo.setCurrentText(self.suggested_col)

        # 默认选择第一列或建议列
        target_col = self.suggested_col if self.suggested_col in columns else columns[0]
        self._rebuild_table(target_col)

    def _on_col_changed(self, col: str):
        if col:
            self._rebuild_table(col)

    def _rebuild_table(self, col: str):
        """根据选择的列重建表格"""
        from core.name_pipeline import NamePipeline
        pipeline = NamePipeline()

        self.table.setRowCount(len(self.raw_data))
        valid_count = 0
        invalid_count = 0
        clean_names = []

        for i, row in enumerate(self.raw_data):
            raw = str(row.get(col, ""))
            cleaned = pipeline.process([raw])

            self.table.setItem(i, 0, QTableWidgetItem(str(i + 1)))
            self.table.setItem(i, 1, QTableWidgetItem(raw))

            if cleaned:
                name = cleaned[0]
                clean_names.append(name)
                item_name = QTableWidgetItem(name)

                if self._name_has_warning(raw, name):
                    item_status = QTableWidgetItem("⚠ 已清理")
                    item_status.setForeground(QColor("#e67e22"))
                    invalid_count += 1
                else:
                    item_status = QTableWidgetItem("✓")
                    item_status.setForeground(QColor("#27ae60"))
                    valid_count += 1

                self.table.setItem(i, 2, item_name)
            else:
                clean_names.append("")
                self.table.setItem(i, 2, QTableWidgetItem("（空行/非法）"))
                item_status = QTableWidgetItem("✗ 已跳过")
                item_status.setForeground(QColor("#e74c3c"))
                invalid_count += 1

            self.table.setItem(i, 3, item_status)

        self._names = clean_names
        total = len(self.raw_data)
        self.stats_label.setText(
            f"共识别 {total} 条  |  ✓ 有效 {valid_count} 条  "
            f"|  ⚠/✗ 无效/已清理 {invalid_count} 条"
        )

    @staticmethod
    def _name_has_warning(raw: str, cleaned: str) -> bool:
        """判断原始名称是否被清理过"""
        if raw.strip() != cleaned:
            return True
        return False

    def _on_confirm(self):
        valid_names = [n for n in self._names if n]
        if not valid_names:
            QMessageBox.warning(self, "无有效名称", "没有可用的文件夹名称，请检查数据。")
            return
        self.confirmed.emit(valid_names)
        self.accept()

    def get_names(self) -> list[str]:
        return [n for n in self._names if n]
