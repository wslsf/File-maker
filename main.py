"""
批量新建文件夹工具 — 入口
"""
import sys
import os

# 确保导入路径正确（PyInstaller 打包时也能工作）
if getattr(sys, 'frozen', False):
    # 打包后的 exe 环境
    base_dir = os.path.dirname(sys.executable)
else:
    base_dir = os.path.dirname(os.path.abspath(__file__))

sys.path.insert(0, base_dir)

from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import Qt

# 高 DPI 适配
QApplication.setHighDpiScaleFactorRoundingPolicy(
    Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
)

from ui.main_window import MainWindow


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("批量新建文件夹工具")
    app.setOrganizationName("BatchFolderTool")

    # 样式
    app.setStyle("Fusion")

    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
