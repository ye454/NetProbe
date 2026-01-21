"""
Socket服务端测试工具 - 主程序入口
"""
import sys
from PySide6.QtWidgets import QApplication
try:
    from .server_window import ServerWindow
except ImportError:
    from server_window import ServerWindow


def main():
    """主函数"""
    app = QApplication(sys.argv)
    window = ServerWindow()
    window.show()
    try:
        sys.exit(app.exec())
    except KeyboardInterrupt:
        app.quit()
        sys.exit(0)


if __name__ == "__main__":
    main()
