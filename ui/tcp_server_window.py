"""
TCP服务端模拟窗口
"""
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QTextEdit,
                               QPushButton, QLabel, QComboBox, QGroupBox,
                               QMessageBox, QSpinBox, QLineEdit)
from PySide6.QtCore import Qt, Signal, QObject, QTimer
from PySide6.QtGui import QTextCursor
from server.server_core import SocketServer


class ServerSignals(QObject):
    """服务端信号类"""
    client_connected = Signal(str, tuple)
    client_disconnected = Signal(str)
    message_received = Signal(str, bytes)
    log_message = Signal(str)


class TCPServerWindow(QWidget):
    """TCP服务端模拟窗口"""
    
    def __init__(self, database=None):
        super().__init__()
        self.database = database
        self.server = SocketServer()
        self.signals = ServerSignals()
        # 压测相关
        self.stress_test_timer = None
        self.stress_test_count = 0
        self.stress_test_total = 0
        self.stress_test_data = None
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
        
        # 服务控制和客户端列表区域（一行，两个框）
        top_layout = QHBoxLayout()
        
        # 左侧：服务控制区域
        control_group = QGroupBox("服务控制")
        control_layout = QVBoxLayout()
        
        port_layout = QHBoxLayout()
        port_layout.addWidget(QLabel("监听端口:"))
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
        top_layout.addWidget(control_group, 1)
        
        # 右侧：客户端列表区域
        client_group = QGroupBox("已连接客户端")
        client_layout = QVBoxLayout()
        
        self.client_list = QComboBox()
        self.client_list.setEditable(False)
        client_layout.addWidget(self.client_list)
        
        disconnect_btn = QPushButton("断开选中客户端")
        disconnect_btn.clicked.connect(self.disconnect_selected_client)
        client_layout.addWidget(disconnect_btn)
        
        client_group.setLayout(client_layout)
        top_layout.addWidget(client_group, 1)
        
        layout.addLayout(top_layout)
        
        # 消息发送区域（参考客户端布局）
        send_group = QGroupBox("发送消息（群发）")
        send_layout = QVBoxLayout()
        
        # 第一行：输入模式选择
        mode_layout = QHBoxLayout()
        self.encoding_combo = QComboBox()
        self.encoding_combo.addItems(["文本模式", "十六进制模式"])
        mode_layout.addWidget(QLabel("输入模式:"))
        mode_layout.addWidget(self.encoding_combo)
        mode_layout.addStretch()
        send_layout.addLayout(mode_layout)
        
        # 第二行：输入框和发送按钮
        input_layout = QHBoxLayout()
        self.send_input = QLineEdit()
        self.send_input.setPlaceholderText("输入要发送的消息（十六进制或文本）")
        input_layout.addWidget(self.send_input, 1)
        
        # 发送按钮（在输入框右侧）
        send_btn = QPushButton("发送")
        send_btn.clicked.connect(self.send_message)
        input_layout.addWidget(send_btn)
        
        # 压测按钮
        self.stress_test_btn = QPushButton("压测")
        self.stress_test_btn.clicked.connect(self.start_stress_test)
        input_layout.addWidget(self.stress_test_btn)
        
        send_layout.addLayout(input_layout)
        
        # 压测配置区域
        stress_layout = QHBoxLayout()
        stress_layout.addWidget(QLabel("压测次数:"))
        self.stress_count_spin = QSpinBox()
        self.stress_count_spin.setRange(1, 100000)
        self.stress_count_spin.setValue(10)
        stress_layout.addWidget(self.stress_count_spin)
        
        stress_layout.addWidget(QLabel("间隔(毫秒):"))
        self.stress_interval_spin = QSpinBox()
        self.stress_interval_spin.setRange(1, 60000)
        self.stress_interval_spin.setValue(100)
        stress_layout.addWidget(self.stress_interval_spin)
        
        stress_layout.addStretch()
        self.stress_stop_btn = QPushButton("停止压测")
        self.stress_stop_btn.clicked.connect(self.stop_stress_test)
        self.stress_stop_btn.setEnabled(False)
        stress_layout.addWidget(self.stress_stop_btn)
        
        send_layout.addLayout(stress_layout)
        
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
    
    def on_client_connected(self, client_id: str, addr: tuple):
        """客户端连接事件"""
        display_text = f"{client_id} ({addr[0]}:{addr[1]})"
        self.client_list.addItem(display_text, client_id)
    
    def on_client_disconnected(self, client_id: str):
        """客户端断开事件"""
        for i in range(self.client_list.count()):
            if self.client_list.itemData(i) == client_id:
                self.client_list.removeItem(i)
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
    
    def send_message(self):
        """发送消息（群发）"""
        if not self.server.is_running:
            QMessageBox.warning(self, "提示", "服务未启动")
            return
        
        text = self.send_input.text()
        if not text:
            QMessageBox.warning(self, "提示", "请输入要发送的消息")
            return
        
        # 根据模式解析数据（参考客户端）
        is_hex = self.encoding_combo.currentIndex() == 1
        try:
            if is_hex:
                # 十六进制模式：移除所有空白字符后检查
                hex_clean = text.replace(" ", "").replace("\n", "").replace("\r", "").replace("\t", "")
                if not hex_clean:
                    QMessageBox.warning(self, "提示", "十六进制数据不能为空")
                    return
                data = bytes.fromhex(hex_clean)
            else:
                # 文本模式：去除首尾空白后检查
                text_clean = text.strip()
                if not text_clean:
                    QMessageBox.warning(self, "提示", "数据不能为空")
                    return
                data = text_clean.encode("utf-8")
        except Exception as e:
            QMessageBox.critical(self, "编码错误", str(e))
            return
        
        count = self.server.send_to_all(data)
        if count == 0:
            QMessageBox.warning(self, "提示", "没有已连接的客户端")
    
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
    
    def start_stress_test(self):
        """开始压测"""
        if not self.server.is_running:
            QMessageBox.warning(self, "提示", "服务未启动")
            return
        
        text = self.send_input.text()
        if not text:
            QMessageBox.warning(self, "提示", "请输入要发送的消息")
            return
        
        # 根据模式解析数据（参考客户端）
        is_hex = self.encoding_combo.currentIndex() == 1
        try:
            if is_hex:
                # 十六进制模式：移除所有空白字符后检查
                hex_clean = text.replace(" ", "").replace("\n", "").replace("\r", "").replace("\t", "")
                if not hex_clean:
                    QMessageBox.warning(self, "提示", "十六进制数据不能为空")
                    return
                data = bytes.fromhex(hex_clean)
            else:
                # 文本模式：去除首尾空白后检查
                text_clean = text.strip()
                if not text_clean:
                    QMessageBox.warning(self, "提示", "数据不能为空")
                    return
                data = text_clean.encode("utf-8")
        except Exception as e:
            QMessageBox.critical(self, "编码错误", str(e))
            return
        
        # 获取压测配置
        total_count = self.stress_count_spin.value()
        interval_ms = self.stress_interval_spin.value()
        
        # 初始化压测状态
        self.stress_test_count = 0
        self.stress_test_total = total_count
        self.stress_test_data = data
        
        # 禁用相关控件
        self.stress_test_btn.setEnabled(False)
        self.send_input.setEnabled(False)
        self.stress_count_spin.setEnabled(False)
        self.stress_interval_spin.setEnabled(False)
        self.stress_stop_btn.setEnabled(True)
        
        # 创建定时器
        if self.stress_test_timer:
            self.stress_test_timer.stop()
            self.stress_test_timer.deleteLater()
        
        self.stress_test_timer = QTimer()
        self.stress_test_timer.timeout.connect(self._stress_test_send)
        self.stress_test_timer.setSingleShot(False)
        
        # 更新日志
        self.append_log(f"开始压测: 总数 {total_count}, 间隔 {interval_ms}ms")
        
        # 立即发送第一条
        self._stress_test_send()
        
        # 启动定时器
        self.stress_test_timer.start(interval_ms)
    
    def _stress_test_send(self):
        """压测发送（定时器回调）"""
        if self.stress_test_count >= self.stress_test_total:
            self.stop_stress_test()
            return
        
        # 发送数据
        count = self.server.send_to_all(self.stress_test_data)
        self.stress_test_count += 1
        
        if count > 0:
            self.append_log(f"压测进度: {self.stress_test_count}/{self.stress_test_total} (发送给 {count} 个客户端)")
        else:
            # 没有客户端，停止压测
            self.append_log(f"压测停止: 没有已连接的客户端 (已发送: {self.stress_test_count}/{self.stress_test_total})")
            self.stop_stress_test()
    
    def stop_stress_test(self):
        """停止压测"""
        if self.stress_test_timer:
            self.stress_test_timer.stop()
            self.stress_test_timer.deleteLater()
            self.stress_test_timer = None
        
        # 恢复控件状态
        self.stress_test_btn.setEnabled(True)
        self.send_input.setEnabled(True)
        self.stress_count_spin.setEnabled(True)
        self.stress_interval_spin.setEnabled(True)
        self.stress_stop_btn.setEnabled(False)
        
        # 更新日志
        if self.stress_test_count >= self.stress_test_total:
            self.append_log(f"压测完成: 已发送 {self.stress_test_count} 条")
        else:
            self.append_log(f"压测已停止: 已发送 {self.stress_test_count}/{self.stress_test_total} 条")
        
        # 清除状态
        self.stress_test_count = 0
        self.stress_test_total = 0
        self.stress_test_data = None
    
    def closeEvent(self, event):
        """窗口关闭事件"""
        # 停止压测
        self.stop_stress_test()
        if self.server.is_running:
            self.server.stop()
        event.accept()
