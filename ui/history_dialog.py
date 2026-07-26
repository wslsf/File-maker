"""
历史记录对话框
- 展示最近 N 次创建操作
- 查看详情（名称列表、目标目录、时间）
- 复用历史名称
- 清除历史
"""
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QTableWidget, QTableWidgetItem, QHeaderView, QAbstractItemView,
    QGroupBox, QTextEdit, QSplitter, QMessageBox,
)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFont


class HistoryDialog(QDialog):
    """历史记录对话框"""

    history_loaded = pyqtSignal(list)  # 复用历史时发射名称列表

    def __init__(self, history: list[dict], parent=None):
        """
        :param history: config_manager 中的历史记录列表
        """
        super().__init__(parent)
        self.history = history
        self._setup_ui()
        self._populate()

    def _setup_ui(self):
        self.setWindowTitle("📜 历史记录")
        self.setMinimumSize(700, 500)
        self.setModal(True)

        layout = QVBoxLayout(self)

        # 说明
        lbl = QLabel("最近 20 次创建操作 — 双击行可查看详情")
        lbl.setStyleSheet("color: #666; font-size: 12px;")
        layout.addWidget(lbl)

        # ── 分割布局：表格 + 详情 ──
        splitter = QSplitter(Qt.Orientation.Vertical)

        # 历史列表
        self.table = QTableWidget()
        self.table.setColumnCount(5)
        self.table.setHorizontalHeaderLabels([
            "时间", "目标目录", "数量", "成功", "操作"
        ])
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.verticalHeader().setVisible(False)
        self.table.setStyleSheet("""
            QTableWidget { font-size: 12px; }
            QHeaderView::section {
                background: #f5f5f5; padding: 4px;
                border: 1px solid #ddd; font-weight: bold;
            }
        """)
        self.table.itemDoubleClicked.connect(self._show_detail)
        splitter.addWidget(self.table)

        # 详情面板
        detail_group = QGroupBox("详情")
        detail_layout = QVBoxLayout(detail_group)
        self.detail_text = QTextEdit()
        self.detail_text.setReadOnly(True)
        self.detail_text.setMaximumHeight(120)
        self.detail_text.setStyleSheet("font-size: 12px; font-family: Consolas;")
        detail_layout.addWidget(self.detail_text)
        splitter.addWidget(detail_group)

        layout.addWidget(splitter)

        # ── 按钮 ──
        btn_layout = QHBoxLayout()
        self.btn_use = QPushButton("🔄 使用选中项")
        self.btn_use.setMinimumHeight(32)
        self.btn_use.setStyleSheet("""
            QPushButton { padding: 6px 20px; background: #4a90d9; color: white;
                border: none; border-radius: 4px; font-size: 13px; font-weight: bold; }
            QPushButton:hover { background: #357abd; }
        """)
        self.btn_use.clicked.connect(self._use_selected)

        self.btn_clear = QPushButton("🗑 清除历史")
        self.btn_clear.setMinimumHeight(32)
        self.btn_clear.clicked.connect(self._clear_history)

        self.btn_close = QPushButton("关闭")
        self.btn_close.setMinimumHeight(32)
        self.btn_close.clicked.connect(self.accept)

        btn_layout.addWidget(self.btn_use)
        btn_layout.addWidget(self.btn_clear)
        btn_layout.addStretch()
        btn_layout.addWidget(self.btn_close)
        layout.addLayout(btn_layout)

    def _populate(self):
        self.table.setRowCount(len(self.history))
        for i, h in enumerate(self.history):
            self.table.setItem(i, 0, QTableWidgetItem(h.get("timestamp", "")))
            self.table.setItem(i, 1, QTableWidgetItem(h.get("target_dir", "")))
            self.table.setItem(i, 2, QTableWidgetItem(str(len(h.get("names", [])))))
            self.table.setItem(i, 3, QTableWidgetItem(str(h.get("created_count", 0))))

            btn_widget = QPushButton("📋 复用")
            btn_widget.setFixedSize(60, 24)
            btn_widget.clicked.connect(lambda checked, idx=i: self._use_idx(idx))
            self.table.setCellWidget(i, 4, btn_widget)

    def _show_detail(self, item):
        row = item.row()
        if row < len(self.history):
            h = self.history[row]
            detail = (
                f"时间：{h.get('timestamp', '')}\n"
                f"目标目录：{h.get('target_dir', '')}\n"
                f"总数量：{len(h.get('names', []))}  "
                f"成功：{h.get('created_count', 0)}  "
                f"跳过：{h.get('skipped_count', 0)}  "
                f"失败：{h.get('failed_count', 0)}\n\n"
                f"文件夹列表：\n" + "\n".join(f"  {n}" for n in h.get("names", []))
            )
            self.detail_text.setPlainText(detail)

    def _use_selected(self):
        rows = self.table.selectedIndexes()
        if not rows:
            QMessageBox.information(self, "提示", "请先选中一条历史记录")
            return
        row = rows[0].row()
        self._use_idx(row)

    def _use_idx(self, row: int):
        if row < len(self.history):
            names = self.history[row].get("names", [])
            self.history_loaded.emit(names)
            self.accept()

    def _clear_history(self):
        reply = QMessageBox.question(
            self, "确认清除", "确定要清除所有历史记录吗？",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.history.clear()
            self._populate()
            self.detail_text.clear()
