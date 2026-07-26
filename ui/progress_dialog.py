"""
创建进度弹窗
- 进度条 + 百分比 + X/N 计数
- 实时滚动日志（✓成功 ⚠跳过 ✗失败）
- 成功/跳过/失败 分类统计
- 取消按钮
- 后台线程执行，UI 不卡顿
"""
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QProgressBar, QTextEdit, QFrame, QApplication,
)
from PyQt6.QtCore import Qt, pyqtSignal, QThread
from dataclasses import dataclass


@dataclass
class CreateResult:
    """单次创建结果"""
    name: str
    status: str  # success / skipped / failed
    message: str = ""


class ProgressDialog(QDialog):
    """创建进度弹窗"""

    cancelled = pyqtSignal()

    def __init__(self, total: int, parent=None):
        super().__init__(parent)
        self.total = total
        self._success = 0
        self._skipped = 0
        self._failed = 0
        self._cancelled = False
        self._setup_ui()

    def _setup_ui(self):
        self.setWindowTitle("⏳ 正在创建文件夹...")
        self.setFixedSize(500, 400)
        self.setModal(True)
        self.setWindowFlags(
            self.windowFlags() & ~Qt.WindowType.WindowCloseButtonHint
        )

        layout = QVBoxLayout(self)

        # ── 进度条 ──
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, self.total)
        self.progress_bar.setValue(0)
        self.progress_bar.setTextVisible(True)
        self.progress_bar.setFormat(f"%v / {self.total}  (%p%)")
        self.progress_bar.setMinimumHeight(28)
        self.progress_bar.setStyleSheet("""
            QProgressBar {
                border: 1px solid #ccc;
                border-radius: 4px;
                text-align: center;
                font-size: 13px;
                background: #f0f0f0;
            }
            QProgressBar::chunk {
                background: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 #4a90d9, stop:1 #357abd
                );
                border-radius: 3px;
            }
        """)
        layout.addWidget(self.progress_bar)

        # ── 当前操作 ──
        self.current_label = QLabel("准备中...")
        self.current_label.setStyleSheet("font-size: 13px; color: #333;")
        layout.addWidget(self.current_label)

        # ── 滚动日志 ──
        self.log = QTextEdit()
        self.log.setReadOnly(True)
        self.log.setMinimumHeight(180)
        self.log.setStyleSheet("""
            QTextEdit {
                font-family: Consolas, monospace;
                font-size: 12px;
                background: #fafafa;
                border: 1px solid #ddd;
                border-radius: 4px;
                padding: 6px;
            }
        """)
        layout.addWidget(self.log)

        # ── 统计 ──
        self.stats_label = QLabel("成功: 0  |  跳过: 0  |  失败: 0")
        self.stats_label.setStyleSheet("font-size: 13px; font-weight: bold; color: #333;")
        layout.addWidget(self.stats_label)

        # ── 按钮 ──
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        self.btn_cancel = QPushButton("取消")
        self.btn_cancel.setMinimumHeight(32)
        self.btn_cancel.setStyleSheet("""
            QPushButton {
                padding: 6px 24px;
                border: 1px solid #ccc;
                border-radius: 4px;
                background: #f0f0f0;
                font-size: 13px;
            }
            QPushButton:hover { background: #e0e0e0; border-color: #e74c3c; color: #e74c3c; }
        """)
        self.btn_cancel.clicked.connect(self._on_cancel)
        btn_layout.addWidget(self.btn_cancel)
        layout.addLayout(btn_layout)

    # ── 直接更新方法（由主线程信号处理程序调用） ──
    def update_progress(self, current: int, name: str):
        """更新进度"""
        self.progress_bar.setValue(current)
        self.current_label.setText(f"正在创建: {name}")

    def append_log(self, result: CreateResult):
        """添加日志条目"""
        icon_map = {
            "success": "✓",
            "skipped": "⚠",
            "failed": "✗",
        }
        color_map = {
            "success": "#27ae60",
            "skipped": "#e67e22",
            "failed": "#e74c3c",
        }
        icon = icon_map.get(result.status, "·")
        color = color_map.get(result.status, "#333")

        # 更新统计
        if result.status == "success":
            self._success += 1
        elif result.status == "skipped":
            self._skipped += 1
        elif result.status == "failed":
            self._failed += 1

        # 追加日志
        self.log.insertHtml(
            f'<span style="color:{color}">{icon} {result.name}'
            f'{" — " + result.message if result.message else ""}'
            f"</span><br>"
        )
        # 自动滚动到底部
        scrollbar = self.log.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())

        self.stats_label.setText(
            f"成功: {self._success}  |  跳过: {self._skipped}  |  失败: {self._failed}"
        )

    def finish(self, success: int, skipped: int, failed: int):
        """完成"""
        self.progress_bar.setValue(self.total)
        self.current_label.setText("✅ 创建完成")
        self._success = success
        self._skipped = skipped
        self._failed = failed
        self.stats_label.setText(
            f"成功: {success}  |  跳过: {skipped}  |  失败: {failed}"
        )
        self.btn_cancel.setText("关闭")
        self.btn_cancel.clicked.disconnect()
        self.btn_cancel.clicked.connect(self.accept)

    def _on_cancel(self):
        self._cancelled = True
        self.current_label.setText("⏹ 正在取消...")
        self.btn_cancel.setEnabled(False)
        self.cancelled.emit()

    def is_cancelled(self) -> bool:
        return self._cancelled
