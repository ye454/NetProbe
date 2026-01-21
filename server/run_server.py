"""
Socket服务端测试工具 - 启动脚本
直接运行此文件即可启动服务端
"""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from server.server_window import ServerWindow
from PySide6.QtWidgets import QApplication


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
