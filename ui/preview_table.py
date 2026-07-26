"""
预览表格组件
- 展示待创建的文件夹列表
- 双击编辑名称
- 排序（字母升/降、数字）
- 拖拽行调整顺序
- 实时名称校验
- 添加/删除行
- 批量修改（前缀/后缀/替换/大小写）
"""
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QTableWidget,
    QTableWidgetItem, QHeaderView, QAbstractItemView, QMenu,
    QInputDialog, QMessageBox, QLabel, QFrame,
)
from PyQt6.QtCore import Qt, pyqtSignal, QTimer
from PyQt6.QtGui import QColor, QBrush, QFont, QAction, QDragEnterEvent, QDropEvent
import re


class PreviewTable(QFrame):
    """可编辑的文件夹名称预览表格"""

    # 信号：数据变化时发射（名称列表）
    data_changed = pyqtSignal(list)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._names: list[str] = []
        self._drag_row = None
        self._setup_ui()
        self._setup_connections()

    def _setup_ui(self):
        self.setFrameStyle(QFrame.Shape.StyledPanel)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)

        # ── 标题行 ──
        title_layout = QHBoxLayout()
        lbl = QLabel("📂 待创建的文件夹")
        lbl.setStyleSheet("font-size: 14px; font-weight: bold;")
        title_layout.addWidget(lbl)
        title_layout.addStretch()

        self.count_label = QLabel("共 0 项")
        self.count_label.setStyleSheet("color: #666; font-size: 12px;")
        title_layout.addWidget(self.count_label)
        layout.addLayout(title_layout)

        # ── 表格 ──
        self.table = QTableWidget()
        self.table.setColumnCount(4)
        self.table.setHorizontalHeaderLabels(["", "名称", "状态", "说明"])
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.table.setColumnWidth(0, 40)
        self.table.setColumnWidth(2, 60)
        self.table.setColumnWidth(3, 120)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.table.setEditTriggers(
            QAbstractItemView.EditTrigger.DoubleClicked
            | QAbstractItemView.EditTrigger.EditKeyPressed
        )
        self.table.verticalHeader().setVisible(False)
        self.table.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)
        self.table.setDragEnabled(True)
        self.table.setAcceptDrops(True)
        self.table.setDropIndicatorShown(True)

        # 表头样式
        self.table.horizontalHeader().setStyleSheet("""
            QHeaderView::section {
                background: #f5f5f5;
                padding: 4px;
                border: 1px solid #ddd;
                font-weight: bold;
                font-size: 12px;
            }
        """)

        # 设置行高
        self.table.verticalHeader().setDefaultSectionSize(28)

        layout.addWidget(self.table)

        # ── 工具栏 ──
        tool_layout = QHBoxLayout()

        self.btn_add = QPushButton("＋ 添加")
        self.btn_add.setMinimumHeight(28)
        self.btn_delete = QPushButton("－ 删除选中")
        self.btn_delete.setMinimumHeight(28)
        self.btn_clear = QPushButton("✕ 清空全部")
        self.btn_clear.setMinimumHeight(28)

        tool_layout.addWidget(self.btn_add)
        tool_layout.addWidget(self.btn_delete)
        tool_layout.addWidget(self.btn_clear)

        tool_layout.addStretch()

        # 排序按钮
        self.btn_sort_asc = QPushButton("▲ 升序")
        self.btn_sort_desc = QPushButton("▼ 降序")
        self.btn_sort_asc.setMinimumHeight(28)
        self.btn_sort_desc.setMinimumHeight(28)
        tool_layout.addWidget(self.btn_sort_asc)
        tool_layout.addWidget(self.btn_sort_desc)

        # 批量修改按钮
        self.btn_batch = QPushButton("✏️ 批量修改")
        self.btn_batch.setMinimumHeight(28)
        tool_layout.addWidget(self.btn_batch)

        for btn in (self.btn_add, self.btn_delete, self.btn_clear,
                    self.btn_sort_asc, self.btn_sort_desc, self.btn_batch):
            btn.setStyleSheet("""
                QPushButton {
                    padding: 2px 12px;
                    border: 1px solid #ccc;
                    border-radius: 3px;
                    background: #f8f8f8;
                    font-size: 12px;
                }
                QPushButton:hover { background: #e8e8e8; border-color: #4a90d9; }
                QPushButton:pressed { background: #d8d8d8; }
            """)

        layout.addLayout(tool_layout)

    def _setup_connections(self):
        self.table.cellChanged.connect(self._on_cell_changed)
        self.btn_add.clicked.connect(self._add_row)
        self.btn_delete.clicked.connect(self._delete_selected)
        self.btn_clear.clicked.connect(self.clear_all)
        self.btn_sort_asc.clicked.connect(lambda: self._sort(True))
        self.btn_sort_desc.clicked.connect(lambda: self._sort(False))
        self.btn_batch.clicked.connect(self._batch_edit)

    # ── 设置数据 ──
    def set_names(self, names: list[str]):
        self._names = list(names)
        self._rebuild_table()

    def get_names(self) -> list[str]:
        return self._names.copy()

    def _rebuild_table(self):
        """重建表格"""
        self.table.blockSignals(True)
        self.table.setRowCount(len(self._names))

        for i, name in enumerate(self._names):
            self._set_row(i, name)

        self.table.blockSignals(False)
        self.count_label.setText(f"共 {len(self._names)} 项")
        self.data_changed.emit(self._names)

    def _set_row(self, row: int, name: str):
        """设置表格行内容"""
        # 序号
        item_idx = QTableWidgetItem(str(row + 1))
        item_idx.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
        item_idx.setFlags(item_idx.flags() & ~Qt.ItemFlag.ItemIsEditable)
        self.table.setItem(row, 0, item_idx)

        # 名称
        item_name = QTableWidgetItem(name)
        self.table.setItem(row, 1, item_name)

        # 校验状态
        is_valid, reason = self._validate_name(name)
        if is_valid:
            status_item = QTableWidgetItem("✓")
            status_item.setForeground(QBrush(QColor("#27ae60")))
            desc_item = QTableWidgetItem("")
        else:
            status_item = QTableWidgetItem("✗")
            status_item.setForeground(QBrush(QColor("#e74c3c")))
            desc_item = QTableWidgetItem(reason)
            desc_item.setForeground(QBrush(QColor("#e74c3c")))

        status_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
        status_item.setFlags(status_item.flags() & ~Qt.ItemFlag.ItemIsEditable)
        desc_item.setFlags(desc_item.flags() & ~Qt.ItemFlag.ItemIsEditable)
        self.table.setItem(row, 2, status_item)
        self.table.setItem(row, 3, desc_item)

    # ── 名称校验 ──
    @staticmethod
    def _validate_name(name: str) -> tuple[bool, str]:
        """校验文件夹名合法性"""
        if not name or not name.strip():
            return False, "名称为空"
        illegal_chars = r'[\\/:*?"<>|]'
        if re.search(illegal_chars, name):
            return False, "包含非法字符 \\ / : * ? \" < > |"
        if name.strip() in (".", ".."):
            return False, "不能是 . 或 .."
        if len(name.strip()) > 240:
            return False, "名称过长"
        return True, ""

    # ── 单元格编辑 ──
    def _on_cell_changed(self, row: int, col: int):
        if col != 1:
            return
        item = self.table.item(row, 1)
        if item is None:
            return
        new_name = item.text().strip()
        self._names[row] = new_name
        self._set_row(row, new_name)
        self.data_changed.emit(self._names)

    # ── 添加/删除/清空 ──
    def _add_row(self):
        self._names.append("新文件夹")
        self._rebuild_table()
        # 滚动到底部
        self.table.scrollToBottom()

    def _delete_selected(self):
        rows = set()
        for idx in self.table.selectedIndexes():
            rows.add(idx.row())
        if not rows:
            QMessageBox.information(self, "提示", "请先选中要删除的行")
            return
        for row in sorted(rows, reverse=True):
            if row < len(self._names):
                self._names.pop(row)
        self._rebuild_table()

    def clear_all(self):
        if not self._names:
            return
        reply = QMessageBox.question(
            self, "确认清空", "确定要清空所有文件夹名称吗？",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            self._names.clear()
            self._rebuild_table()

    # ── 排序 ──
    def _sort(self, ascending: bool):
        self._names.sort(reverse=not ascending)
        self._rebuild_table()

    # ── 批量修改 ──
    def _batch_edit(self):
        if not self._names:
            QMessageBox.information(self, "提示", "没有可修改的名称")
            return

        items = ["添加前缀", "添加后缀", "替换文字", "转为大写", "转为小写"]
        action, ok = QInputDialog.getItem(
            self, "批量修改", "选择操作：", items, 0, False
        )
        if not ok:
            return

        if action == "添加前缀":
            text, ok = QInputDialog.getText(self, "添加前缀", "输入前缀：")
            if ok and text:
                self._names = [text + n for n in self._names]

        elif action == "添加后缀":
            text, ok = QInputDialog.getText(self, "添加后缀", "输入后缀：")
            if ok and text:
                self._names = [n + text for n in self._names]

        elif action == "替换文字":
            old, ok = QInputDialog.getText(self, "替换文字", "查找：")
            if not ok or not old:
                return
            new, ok = QInputDialog.getText(self, "替换文字", f"将「{old}」替换为：")
            if ok:
                self._names = [n.replace(old, new) for n in self._names]

        elif action == "转为大写":
            self._names = [n.upper() for n in self._names]

        elif action == "转为小写":
            self._names = [n.lower() for n in self._names]

        self._rebuild_table()
