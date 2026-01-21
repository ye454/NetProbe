"""
NetProbe - 一体化桌面 TCP/HTTP 测试工具
主程序入口
"""
import sys
from PySide6.QtWidgets import QApplication
from ui.main_window import MainWindow


def main():
    """主函数"""
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    try:
        sys.exit(app.exec())
    except KeyboardInterrupt:
        app.quit()
        sys.exit(0)


if __name__ == "__main__":
    main()
