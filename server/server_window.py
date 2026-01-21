"""
Socket服务端测试窗口
"""
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QTextEdit,
                               QPushButton, QLabel, QLineEdit, QComboBox,
                               QGroupBox, QMessageBox, QSpinBox)
from PySide6.QtCore import Qt, Signal, QObject
from PySide6.QtGui import QTextCursor
try:
    from .server_core import SocketServer
except ImportError:
    from server_core import SocketServer


class ServerSignals(QObject):
    """服务端信号类"""
    client_connected = Signal(str, tuple)
    client_disconnected = Signal(str)
    message_received = Signal(str, bytes)
    log_message = Signal(str)


class ServerWindow(QWidget):
    """服务端测试窗口"""
    
    def __init__(self):
        super().__init__()
        self.server = SocketServer()
        self.signals = ServerSignals()
        self.setup_signals()
        self.init_ui()
    
    def setup_signals(self):
        """设置信号连接"""
        self.server.on_client_connected = lambda cid, addr: self.signals.client_connected.emit(cid, addr)
        self.server.on_client_disconnected = lambda cid: self.signals.client_disconnected.emit(cid)
        self.server.on_message_received = lambda cid, data: self.signals.message_received.emit(cid, data)
        self.server.on_log = lambda msg: self.signals.log_message.emit(msg)
        
        self.signals.client_connected.connect(self.on_client_connected)
        self.signals.client_disconnected.connect(self.on_client_disconnected)
        self.signals.message_received.connect(self.on_message_received)
        self.signals.log_message.connect(self.on_log_message)
    
    def init_ui(self):
        """初始化UI"""
        layout = QVBoxLayout()
        
        # 服务控制区域
        control_group = QGroupBox("服务控制")
        control_layout = QVBoxLayout()
        
        port_layout = QHBoxLayout()
        port_layout.addWidget(QLabel("端口:"))
        self.port_spin = QSpinBox()
        self.port_spin.setRange(1, 65535)
        self.port_spin.setValue(8888)
        port_layout.addWidget(self.port_spin)
        port_layout.addStretch()
        control_layout.addLayout(port_layout)
        
        btn_layout = QHBoxLayout()
        self.start_btn = QPushButton("启动服务")
        self.start_btn.clicked.connect(self.start_server)
        self.stop_btn = QPushButton("停止服务")
        self.stop_btn.clicked.connect(self.stop_server)
        self.stop_btn.setEnabled(False)
        btn_layout.addWidget(self.start_btn)
        btn_layout.addWidget(self.stop_btn)
        btn_layout.addStretch()
        control_layout.addLayout(btn_layout)
        
        self.status_label = QLabel("状态: 未启动")
        self.status_label.setStyleSheet("padding: 5px; background-color: #f0f0f0;")
        control_layout.addWidget(self.status_label)
        
        control_group.setLayout(control_layout)
        layout.addWidget(control_group)
        
        # 客户端列表区域
        client_group = QGroupBox("已连接客户端")
        client_layout = QVBoxLayout()
        
        self.client_list = QComboBox()
        self.client_list.setEditable(False)
        client_layout.addWidget(self.client_list)
        
        disconnect_btn = QPushButton("断开选中客户端")
        disconnect_btn.clicked.connect(self.disconnect_selected_client)
        client_layout.addWidget(disconnect_btn)
        
        client_group.setLayout(client_layout)
        layout.addWidget(client_group)
        
        # 消息发送区域
        send_group = QGroupBox("发送消息")
        send_layout = QVBoxLayout()
        
        target_layout = QHBoxLayout()
        target_layout.addWidget(QLabel("发送目标:"))
        self.target_combo = QComboBox()
        self.target_combo.addItem("所有客户端", "all")
        self.target_combo.currentIndexChanged.connect(self.on_target_changed)
        target_layout.addWidget(self.target_combo)
        target_layout.addStretch()
        send_layout.addLayout(target_layout)
        
        encoding_layout = QHBoxLayout()
        encoding_layout.addWidget(QLabel("编码方式:"))
        self.encoding_combo = QComboBox()
        self.encoding_combo.addItems(["UTF-8", "GBK", "ASCII", "十六进制"])
        encoding_layout.addWidget(self.encoding_combo)
        encoding_layout.addStretch()
        send_layout.addLayout(encoding_layout)
        
        self.send_input = QTextEdit()
        self.send_input.setPlaceholderText("输入要发送的消息...")
        self.send_input.setMaximumHeight(100)
        send_layout.addWidget(self.send_input)
        
        send_btn = QPushButton("发送")
        send_btn.clicked.connect(self.send_message)
        send_layout.addWidget(send_btn)
        
        send_group.setLayout(send_layout)
        layout.addWidget(send_group)
        
        # 日志区域
        log_group = QGroupBox("日志")
        log_layout = QVBoxLayout()
        
        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        self.log_text.setFontFamily("Consolas")
        log_layout.addWidget(self.log_text)
        
        clear_btn = QPushButton("清空日志")
        clear_btn.clicked.connect(self.clear_log)
        log_layout.addWidget(clear_btn)
        
        log_group.setLayout(log_layout)
        layout.addWidget(log_group, 1)
        
        self.setLayout(layout)
        self.setWindowTitle("Socket服务端测试工具")
        self.setMinimumSize(800, 600)
    
    def start_server(self):
        """启动服务"""
        port = self.port_spin.value()
        if self.server.is_running:
            QMessageBox.warning(self, "提示", "服务已在运行")
            return
        
        self.server.port = port
        success, error = self.server.start()
        
        if success:
            self.start_btn.setEnabled(False)
            self.stop_btn.setEnabled(True)
            self.port_spin.setEnabled(False)
            self.status_label.setText(f"状态: 运行中 (端口: {port})")
            self.status_label.setStyleSheet("padding: 5px; background-color: #d4edda;")
        else:
            QMessageBox.critical(self, "启动失败", error)
    
    def stop_server(self):
        """停止服务"""
        if not self.server.is_running:
            return
        
        self.server.stop()
        self.start_btn.setEnabled(True)
        self.stop_btn.setEnabled(False)
        self.port_spin.setEnabled(True)
        self.status_label.setText("状态: 已停止")
        self.status_label.setStyleSheet("padding: 5px; background-color: #f8d7da;")
        
        self.client_list.clear()
        self.target_combo.clear()
        self.target_combo.addItem("所有客户端", "all")
    
    def on_client_connected(self, client_id: str, addr: tuple):
        """客户端连接事件"""
        display_text = f"{client_id} ({addr[0]}:{addr[1]})"
        self.client_list.addItem(display_text, client_id)
        self.target_combo.addItem(display_text, client_id)
    
    def on_client_disconnected(self, client_id: str):
        """客户端断开事件"""
        for i in range(self.client_list.count()):
            if self.client_list.itemData(i) == client_id:
                self.client_list.removeItem(i)
                break
        
        for i in range(self.target_combo.count()):
            if self.target_combo.itemData(i) == client_id:
                self.target_combo.removeItem(i)
                break
    
    def on_message_received(self, client_id: str, data: bytes):
        """收到消息事件"""
        try:
            text = data.decode('utf-8', errors='replace')
            self.append_log(f"收到 {client_id} 消息 (UTF-8): {text}")
        except:
            hex_str = data.hex()
            self.append_log(f"收到 {client_id} 消息 (Hex): {hex_str}")
    
    def on_log_message(self, message: str):
        """日志消息事件"""
        self.append_log(message)
    
    def on_target_changed(self):
        """发送目标改变"""
        pass
    
    def send_message(self):
        """发送消息"""
        if not self.server.is_running:
            QMessageBox.warning(self, "提示", "服务未启动")
            return
        
        text = self.send_input.toPlainText()
        if not text:
            QMessageBox.warning(self, "提示", "请输入要发送的消息")
            return
        
        encoding = self.encoding_combo.currentText()
        try:
            if encoding == "十六进制":
                data = bytes.fromhex(text.replace(" ", "").replace("\n", ""))
            else:
                data = text.encode(encoding)
        except Exception as e:
            QMessageBox.critical(self, "编码错误", str(e))
            return
        
        target = self.target_combo.currentData()
        if target == "all":
            count = self.server.send_to_all(data)
            if count == 0:
                QMessageBox.warning(self, "提示", "没有已连接的客户端")
        else:
            success = self.server.send_to_client(target, data)
            if not success:
                QMessageBox.warning(self, "提示", "发送失败，客户端可能已断开")
    
    def disconnect_selected_client(self):
        """断开选中的客户端"""
        if self.client_list.currentIndex() < 0:
            QMessageBox.warning(self, "提示", "请先选择客户端")
            return
        
        client_id = self.client_list.currentData()
        if client_id:
            self.server.disconnect_client(client_id)
    
    def append_log(self, message: str):
        """追加日志"""
        self.log_text.append(message)
        cursor = self.log_text.textCursor()
        cursor.movePosition(QTextCursor.End)
        self.log_text.setTextCursor(cursor)
    
    def clear_log(self):
        """清空日志"""
        self.log_text.clear()
    
    def closeEvent(self, event):
        """窗口关闭事件"""
        if self.server.is_running:
            self.server.stop()
        event.accept()
