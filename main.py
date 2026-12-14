"""程序入口"""
import sys
import os
from PyQt5.QtWidgets import QApplication
from PyQt5.QtGui import QIcon
from ui.main_window import MainWindow

WINDOW_TITLE = "堆垛机互锁工装配置工具_v1.0 20260627"


def main():
    app = QApplication(sys.argv)
    app.setStyle("Fusion")

    # 全局样式
    app.setStyleSheet("""
        QMainWindow {
            background-color: #f5f5f5;
        }
        QTableWidget {
            gridline-color: #d0d0d0;
            font-size: 12px;
        }
        QTableWidget::item:selected {
            background-color: #1a73e8;
            color: white;
        }
        QPushButton {
            border: 1px solid #c0c0c0;
            border-radius: 3px;
            padding: 4px 12px;
            background-color: #ffffff;
        }
        QPushButton:hover {
            background-color: #e8f0fe;
            border-color: #1a73e8;
        }
        QPushButton:pressed {
            background-color: #d2e3fc;
        }
        QLineEdit, QComboBox, QSpinBox {
            border: 1px solid #c0c0c0;
            border-radius: 3px;
            padding: 3px 6px;
        }
        QLineEdit:focus, QComboBox:focus, QSpinBox:focus {
            border-color: #1a73e8;
        }
        QHeaderView::section {
            background-color: #e8e8e8;
            padding: 4px;
            border: 1px solid #d0d0d0;
            font-weight: bold;
        }
    """)

    # 设置应用图标
    icon_path = os.path.join(os.path.dirname(__file__), "ui", "app.ico")
    app_icon = QIcon(icon_path)
    app.setWindowIcon(app_icon)

    window = MainWindow()
    window.setWindowTitle(WINDOW_TITLE)
    window.setWindowIcon(app_icon)
    window.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
