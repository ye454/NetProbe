"""
TCP Socket测试窗口 - 支持长连接
"""
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout,
                               QPushButton, QLabel, QComboBox, QGroupBox,
                               QListWidget, QListWidgetItem, QLineEdit,
                               QApplication, QMenu, QDialog, QTextEdit,
                               QDialogButtonBox, QColorDialog, QSplitter, QSpinBox,
                               QStyledItemDelegate, QStyleOptionViewItem, QStyle)
from PySide6.QtCore import Qt, QThread, Signal, QTimer, QObject, QSize, QEvent
from PySide6.QtGui import QFont, QColor, QPainter, QFontMetrics
import json
from core.device_manager import Device
from core.tcp_connection import TCPConnectionManager, TCPConnection
from core.database import Database
from ui.command_notebook import CommandNotebook
import time


class ConnectWorker(QThread):
    """连接工作线程"""
    finished = Signal(bool, str)  # 成功, 错误信息
    
    def __init__(self, connection: TCPConnection):
        super().__init__()
        self.connection = connection
    
    def run(self):
        """执行连接"""
        success, error = self.connection.connect()
        self.finished.emit(success, error)


class DataReceiver(QObject):
    """数据接收信号类"""
    data_received = Signal(bytes)
    error_occurred = Signal(str)
    
    def __init__(self, parent=None):
        super().__init__(parent)


class MessageItemDelegate(QStyledItemDelegate):
    """消息列表项委托，支持两行显示（IP+时间和消息内容）"""
    
    def __init__(self, parent=None, font_size=9, mark_receive_enabled=False):
        super().__init__(parent)
        self.font_size = font_size
        self.mark_receive_enabled = mark_receive_enabled
    
    def paint(self, painter: QPainter, option: QStyleOptionViewItem, index):
        """绘制项"""
        # 获取QListWidget
        list_widget = self.parent()
        if not list_widget:
            super().paint(painter, option, index)
            return
        
        # 获取项
        item = list_widget.itemFromIndex(index)
        if not item:
            super().paint(painter, option, index)
            return
        
        # 获取存储的数据
        item_type = item.data(Qt.UserRole + 4)  # 类型：发送/接收
        timestamp = item.data(Qt.UserRole + 3)  # 时间戳
        message_text = item.data(Qt.UserRole)  # 消息文本
        
        if not message_text:
            super().paint(painter, option, index)
            return
        
        # 绘制背景和选中状态
        if option.state & QStyle.State_Selected:
            painter.fillRect(option.rect, option.palette.highlight())
            painter.setPen(option.palette.highlightedText().color())
        else:
            painter.fillRect(option.rect, option.palette.base())
            painter.setPen(option.palette.text().color())
        
        # 获取绘制区域
        rect = option.rect
        padding = 4
        
        # 根据消息类型决定显示顺序（默认处理为发送消息）
        if item_type == "接收":
            # 接收消息：第一行显示时间，第二行显示消息内容（不显示IP）
            time_font = QFont("Consolas", self.font_size)
            painter.setFont(time_font)
            time_y = rect.top() + padding
            time_rect = rect.adjusted(padding, padding, -padding, 0)
            
            # 第一行：时间（如果是接收消息且启用了标记接收，使用红色字体，否则正常颜色）
            if timestamp:
                if self.mark_receive_enabled:
                    painter.setPen(QColor(255, 0, 0))  # 红色
                else:
                    painter.setPen(option.palette.text().color())
                painter.drawText(time_rect, Qt.AlignLeft | Qt.AlignTop, timestamp)
            
            # 第二行：消息内容（正常颜色，字体正常大小，支持自动换行）
            if message_text:
                content_font = QFont("Consolas", self.font_size)
                painter.setFont(content_font)
                
                # 计算第一行的实际高度
                time_metrics = QFontMetrics(time_font)
                time_height = time_metrics.height()
                # rect.adjusted uses relative offset
                content_rect = rect.adjusted(padding, padding + time_height + 3, -padding, -padding)
                
                # 使用正常颜色显示消息内容，支持自动换行
                painter.setPen(option.palette.text().color())
                # 使用Qt.TextWordWrap标志实现自动换行
                painter.drawText(content_rect, Qt.AlignLeft | Qt.AlignTop | Qt.TextWordWrap, message_text)
        else:
            # 发送消息：第一行显示时间，第二行显示消息内容
            time_font = QFont("Consolas", self.font_size)
            painter.setFont(time_font)
            time_rect = rect.adjusted(padding, padding, -padding, 0)
            
            # 第一行：时间
            if timestamp:
                painter.setPen(option.palette.text().color())
                painter.drawText(time_rect, Qt.AlignLeft | Qt.AlignTop, timestamp)
            
            # 第二行：消息内容（正常颜色，字体正常大小，支持自动换行）
            if message_text:
                content_font = QFont("Consolas", self.font_size)
                painter.setFont(content_font)
                
                # 计算第一行的实际高度
                time_metrics = QFontMetrics(time_font)
                time_height = time_metrics.height()
                # rect.adjusted uses relative offset
                content_rect = rect.adjusted(padding, padding + time_height + 3, -padding, -padding)
                
                # 使用正常颜色显示消息内容，支持自动换行
                painter.setPen(option.palette.text().color())
                # 使用Qt.TextWordWrap标志实现自动换行
                painter.drawText(content_rect, Qt.AlignLeft | Qt.AlignTop | Qt.TextWordWrap, message_text)
    
    def sizeHint(self, option: QStyleOptionViewItem, index):
        """返回项的大小"""
        base_size = super().sizeHint(option, index)
        
        # 获取消息文本，计算实际需要的尺寸
        list_widget = self.parent()
        if not list_widget:
            return base_size
        
        item = list_widget.itemFromIndex(index)
        if not item:
            return base_size
        
        message_text = item.data(Qt.UserRole)
        if not message_text:
            return base_size
        
        # 保持与paint方法一致的字体设置
        header_font = QFont("Consolas", self.font_size)
        content_font = QFont("Consolas", self.font_size)
        
        header_metrics = QFontMetrics(header_font)
        content_metrics = QFontMetrics(content_font)
        
        # 计算内容文本需要的实际高度（考虑自动换行）
        # 可用宽度 = 列表宽度 - 左右padding(各4) - 滚动条宽度(约20)
        available_width = base_size.width() - 8 - 20
        if available_width > 0:
            # 使用boundingRect计算换行后的实际高度
            text_rect = content_metrics.boundingRect(
                0, 0, available_width, 0,
                Qt.AlignLeft | Qt.AlignTop | Qt.TextWordWrap,
                message_text
            )
            content_height = text_rect.height()
        else:
            content_height = content_metrics.height()
        
        # padding(4) + header_height + spacing(3) + content_height + padding(4)
        height = 4 + header_metrics.height() + 3 + content_height + 4
        
        return QSize(base_size.width(), max(base_size.height(), height))


class TCPWindow(QWidget):
    """TCP Socket测试窗口"""
    
    def __init__(self, device: Device, database: Database, mark_color: QColor = None, font_size: int = 9):
        super().__init__()
        self.device = device
        self.database = database
        self.connection_manager = TCPConnectionManager()
        self.connection: TCPConnection = None
        self.connect_worker: ConnectWorker = None
        self.data_receiver = DataReceiver(self)
        self.data_receiver.data_received.connect(self._append_received_data)
        self.data_receiver.error_occurred.connect(self._handle_connection_error)
        # 标记颜色，默认为黄色
        self.mark_color = mark_color if mark_color else QColor(255, 255, 0)
        # 字体大小
        self.font_size = font_size
        # 标记接收功能（默认关闭）
        self.mark_receive_enabled = False
        # 压测相关
        self.stress_test_timer = None
        self.stress_test_count = 0
        self.stress_test_total = 0
        self.stress_test_data = None
        # 数据流缓冲相关
        self.receive_buffer = bytearray()  # 接收缓冲区
        self.receive_timeout_timer = QTimer()  # 超时定时器
        self.receive_timeout_timer.setSingleShot(True)
        self.receive_timeout_timer.timeout.connect(self._flush_receive_buffer)
        self.receive_timeout_ms = 100  # 100毫秒超时（如果100ms内没有新数据，认为数据完整）
        self.init_ui()
        self.setup_connection()
        # 安装事件过滤器以便点击外部区域时清除选中
        QApplication.instance().installEventFilter(self)
    
    def init_ui(self):
        """初始化UI"""
        layout = QVBoxLayout()
        
        # 发送数据区域（顶部）
        send_group = QGroupBox("发送数据")
        send_layout = QVBoxLayout()
        
        # 第一行：输入模式选择
        mode_layout = QHBoxLayout()
        self.hex_mode_check = QComboBox()
        self.hex_mode_check.addItems(["文本模式", "十六进制模式"])
        mode_layout.addWidget(QLabel("输入模式:"))
        mode_layout.addWidget(self.hex_mode_check)
        mode_layout.addStretch()
        send_layout.addLayout(mode_layout)
        
        # 第二行：输入框和发送按钮
        input_layout = QHBoxLayout()
        self.data_edit = QLineEdit()
        self.data_edit.setPlaceholderText("输入要发送的数据（十六进制或文本）")
        input_layout.addWidget(self.data_edit, 1)
        
        # 发送按钮（在输入框右侧）
        self.send_btn = QPushButton("发送")
        self.send_btn.clicked.connect(lambda: self.send_data())
        self.send_btn.setEnabled(False)
        input_layout.addWidget(self.send_btn)
        
        # 压测按钮
        self.stress_test_btn = QPushButton("压测")
        self.stress_test_btn.clicked.connect(self.start_stress_test)
        self.stress_test_btn.setEnabled(False)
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
        
                # 接收数据区域（中间，左右布局：左侧接收列表，右侧命令库）
        response_group = QGroupBox("接收数据")
        response_layout = QHBoxLayout()
        
        splitter = QSplitter(Qt.Horizontal)
        
        # 左侧：接收列表
        list_container = QWidget()
        list_layout = QVBoxLayout()
        
        # 显示模式选择
        display_layout = QHBoxLayout()
        self.display_mode = QComboBox()
        self.display_mode.addItems(["文本显示", "十六进制显示", "混合显示"])
        display_layout.addWidget(QLabel("显示模式:"))
        display_layout.addWidget(self.display_mode)
        display_layout.addStretch()
        self.clear_btn = QPushButton("清空")
        self.clear_btn.clicked.connect(self.clear_response)
        display_layout.addWidget(self.clear_btn)
        list_layout.addLayout(display_layout)
        
        # 接收列表
        self.response_list = QListWidget()
        font = QFont("Consolas", self.font_size)
        self.response_list.setFont(font)
        self.response_list.itemDoubleClicked.connect(self.expand_item)
        self.response_list.setContextMenuPolicy(Qt.CustomContextMenu)
        self.response_list.customContextMenuRequested.connect(self.show_context_menu)
        
        # 设置自定义委托（用于两行显示）
        self.message_delegate = MessageItemDelegate(self.response_list, self.font_size, self.mark_receive_enabled)
        self.response_list.setItemDelegate(self.message_delegate)
        
        list_layout.addWidget(self.response_list)
        
        list_container.setLayout(list_layout)
        splitter.addWidget(list_container)
        
                # 右侧：命令库
        self.command_notebook = CommandNotebook(self.device.device_id, self, self.font_size)
        self.command_notebook.command_selected.connect(self.on_command_selected)
        splitter.addWidget(self.command_notebook)
        
        splitter.setStretchFactor(0, 2)
        splitter.setStretchFactor(1, 1)
        
        response_layout.addWidget(splitter)
        response_group.setLayout(response_layout)
        layout.addWidget(response_group, 1)
        
        # 连接控制区域（底部）
        info_group = QGroupBox("连接控制")
        info_layout = QVBoxLayout()
        
        self.device_info = QLabel(f"设备: {self.device.name} | {self.device.host}:{self.device.port}")
        self.device_info.setFont(QFont("Consolas", self.font_size))
        info_layout.addWidget(self.device_info)
        
        # 连接按钮
        btn_layout = QHBoxLayout()
        self.connect_btn = QPushButton("连接")
        self.connect_btn.clicked.connect(self.toggle_connection)
        self.disconnect_btn = QPushButton("断开")
        self.disconnect_btn.clicked.connect(self.disconnect)
        self.disconnect_btn.setEnabled(False)
        btn_layout.addWidget(self.connect_btn)
        btn_layout.addWidget(self.disconnect_btn)
        btn_layout.addStretch()
        info_layout.addLayout(btn_layout)
        
        # 连接状态
        self.connection_status = QLabel("未连接")
        self.connection_status.setStyleSheet("padding: 5px; background-color: #f8d7da;")
        info_layout.addWidget(self.connection_status)
        
        # 状态信息（保留但不在UI中显示，用于内部状态跟踪）
        self.status_label = QLabel("等待连接...")
        # 不添加到布局中，但保留对象引用用于状态更新
        
        info_group.setLayout(info_layout)
        layout.addWidget(info_group)
        
        self.setLayout(layout)
    
    def setup_connection(self):
        """设置连接"""
        self.connection = self.connection_manager.get_connection(self.device)
        
        # 设置接收回调 - 使用信号机制确保在主线程执行
        print(f"[DEBUG] setup_connection: setting callbacks")
        self.connection.set_receive_callback(self.on_data_received)
        self.connection.set_error_callback(self.on_connection_error)
        print(f"[DEBUG] setup_connection: callbacks set, receive_callback={self.connection.receive_callback is not None}")
    
    def toggle_connection(self):
        """切换连接状态"""
        if self.connection.is_connected:
            self.disconnect()
        else:
            self.connect()
    
    def connect(self):
        """建立连接"""
        if self.connection.is_connected:
            return
        
        self.connect_btn.setEnabled(False)
        self.status_label.setText("正在连接...")
        self.connection_status.setText("连接中...")
        self.connection_status.setStyleSheet("padding: 5px; background-color: #fff3cd;")
        
        self.connect_worker = ConnectWorker(self.connection)
        self.connect_worker.finished.connect(self.on_connected)
        self.connect_worker.start()
    
    def on_connected(self, success: bool, error: str):
        """连接完成回调"""
        # 连接完成后，等待线程结束并清理
        if self.connect_worker:
            if self.connect_worker.isRunning():
                self.connect_worker.wait(1000)  # 等待线程完成
            # 线程完成后可以安全清理
            self.connect_worker.deleteLater()
            self.connect_worker = None
        
        if success:
            # 连接成功后，确保回调已设置
            print(f"[DEBUG] Connection successful, setting callbacks again")
            self.connection.set_receive_callback(self.on_data_received)
            self.connection.set_error_callback(self.on_connection_error)
            print(f"[DEBUG] Callbacks set after connection, receive_callback={self.connection.receive_callback is not None}, data_receiver={self.data_receiver is not None}")
            
            self.connection_status.setText("已连接")
            self.connection_status.setStyleSheet("padding: 5px; background-color: #d4edda;")
            self.status_label.setText("连接成功")
            self.connect_btn.setText("已连接")
            self.connect_btn.setEnabled(True)
            self.disconnect_btn.setEnabled(True)
            self.send_btn.setEnabled(True)
            self.stress_test_btn.setEnabled(True)
            self.device.is_connected = True
            
            # 记录连接历史
            self.database.add_history(
                self.device.device_id, "TCP",
                "[连接]", "连接成功", None, None, 0
            )
        else:
            self.connection_status.setText(f"连接失败: {error}")
            self.connection_status.setStyleSheet("padding: 5px; background-color: #f8d7da;")
            self.status_label.setText("连接失败")
            self.connect_btn.setEnabled(True)
            self.device.is_connected = False
            
            # 记录连接失败
            self.database.add_history(
                self.device.device_id, "TCP",
                "[连接]", "", None, error, 0
            )
    
    def disconnect(self):
        """断开连接"""
        if not self.connection.is_connected:
            return
        
        # 先断开连接
        self.connection.disconnect()
        
        # 等待连接线程完成
        if self.connect_worker and self.connect_worker.isRunning():
            self.connect_worker.quit()
            if not self.connect_worker.wait(2000):  # 等待最多2秒
                self.connect_worker.terminate()  # 如果等待超时，强制终止
                self.connect_worker.wait(1000)
        self.connection_status.setText("未连接")
        self.connection_status.setStyleSheet("padding: 5px; background-color: #f8d7da;")
        self.status_label.setText("已断开连接")
        self.connect_btn.setText("连接")
        self.connect_btn.setEnabled(True)
        self.disconnect_btn.setEnabled(False)
        self.send_btn.setEnabled(False)
        self.stress_test_btn.setEnabled(False)
        self.device.is_connected = False
        
        # 记录断开历史
        self.database.add_history(
            self.device.device_id, "TCP",
            "[断开]", "已断开连接", None, None, 0
        )
    
    def send_data(self, data_text: str = None):
        """发送TCP数据"""
        if not self.connection.is_connected:
            self.status_label.setText("错误: 未连接")
            return
        
        # 判断是否从输入框发送
        from_input_box = False
        
        # 获取输入内容
        # 确保 data_text 是字符串类型或 None
        if data_text is None or not isinstance(data_text, str):
            # 从输入框获取原始内容（或处理非字符串参数）
            if data_text is not None and not isinstance(data_text, str):
                print(f"[DEBUG] send_data: 警告 - data_text不是字符串类型: {type(data_text)}={repr(data_text)}, 将从输入框获取")
            raw_text = self.data_edit.text()
            from_input_box = True  # 标记为从输入框发送
            print(f"[DEBUG] send_data: 输入框原始内容={repr(raw_text)}, 长度={len(raw_text)}, 类型={type(raw_text)}")
        else:
            # 从参数获取（来自命令库）
            raw_text = data_text
            from_input_box = False  # 标记为从命令库发送
            print(f"[DEBUG] send_data: 参数传入内容={repr(raw_text)}, 长度={len(raw_text)}, 类型={type(raw_text)}")
        
        # 根据模式解析数据
        is_hex = self.hex_mode_check.currentIndex() == 1
        print(f"[DEBUG] send_data: 当前模式={'十六进制' if is_hex else '文本'}")
        
        try:
            if is_hex:
                # 十六进制模式：移除所有空白字符后检查
                hex_clean = raw_text.replace(" ", "").replace("\n", "").replace("\r", "").replace("\t", "")
                print(f"[DEBUG] send_data: 十六进制清理后={repr(hex_clean)}, 长度={len(hex_clean)}")
                
                if not hex_clean:
                    self.status_label.setText("错误: 十六进制数据不能为空")
                    print(f"[DEBUG] send_data: 十六进制数据为空，原始输入={repr(raw_text)}")
                    return
                
                # 转换十六进制字符串为字节
                data = bytes.fromhex(hex_clean)
                # 保存原始文本用于历史记录
                data_text = raw_text
            else:
                # 文本模式：去除首尾空白后检查
                data_text = raw_text.strip()
                print(f"[DEBUG] send_data: 文本模式strip后={repr(data_text)}, 长度={len(data_text)}")
                
                if not data_text:
                    self.status_label.setText("错误: 数据不能为空")
                    print(f"[DEBUG] send_data: 文本数据为空，原始输入={repr(raw_text)}")
                    return
                
                # 文本编码为字节
                data = data_text.encode("utf-8")
            
            print(f"[DEBUG] send_data: 解析成功，字节长度={len(data)}, 字节内容={data[:20]}...")
        except ValueError as e:
            self.status_label.setText(f"错误: 数据格式错误 - {str(e)}")
            print(f"[DEBUG] send_data: ValueError - {str(e)}, 原始输入={repr(raw_text)}, 模式={'十六进制' if is_hex else '文本'}")
            return
        except Exception as e:
            self.status_label.setText(f"错误: 数据格式错误 - {str(e)}")
            print(f"[DEBUG] send_data: Exception - {type(e).__name__}: {str(e)}, 原始输入={repr(raw_text)}")
            return
        
        # 发送数据
        success, error = self.connection.send(data)
        
        if success:
            self.status_label.setText(f"发送成功 ({len(data)} 字节)")
            # 在响应列表中显示发送的日志
            self._append_sent_data(data, data_text)
            # 记录发送历史
            self.database.add_history(
                self.device.device_id, "TCP",
                data_text, "[已发送]", None, None, 0
            )
            # 发送成功后清空输入框（仅当从输入框发送时）
            if from_input_box:
                self.data_edit.clear()
        else:
            self.status_label.setText(f"发送失败: {error}")
            self.database.add_history(
                self.device.device_id, "TCP",
                data_text, "", None, error, 0
            )
    
    def on_command_selected(self, content: str):
        """命令被选中时自动发送"""
        if content:
            self.send_data(content)
    
    def on_data_received(self, data: bytes):
        """接收数据回调（在后台线程中调用，需要切换到主线程）"""
        # 添加调试日志
        print(f"[DEBUG] on_data_received called, data length: {len(data) if data else 0}")
        if data:
            print(f"[DEBUG] First 20 bytes: {data[:20]}")
        
        # 使用信号机制确保在主线程中执行
        print(f"[DEBUG] Emitting data_received signal")
        self.data_receiver.data_received.emit(data)
        print(f"[DEBUG] Signal emitted")
    
    def _append_sent_data(self, data: bytes, data_text: str = None):
        """在主线程中追加发送的数据到响应列表"""
        if not data or len(data) == 0:
            return
        
        display_mode = self.display_mode.currentIndex()
        timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
        
        # 根据显示模式生成显示文本（不包含时间戳）
        if display_mode == 0:  # 文本显示
            try:
                text = data.decode("utf-8", errors="replace")
                display_text = f"[发送] {text}"
            except:
                display_text = "[发送] [无法解码为文本]"
        elif display_mode == 1:  # 十六进制显示
            hex_str = data.hex().upper()
            hex_formatted = " ".join([hex_str[i:i+2] for i in range(0, len(hex_str), 2)])
            display_text = f"[发送] {hex_formatted}"
        else:  # 混合显示
            try:
                text = data.decode("utf-8", errors="replace")
                hex_str = data.hex().upper()
                hex_formatted = " ".join([hex_str[i:i+2] for i in range(0, len(hex_str), 2)])
                display_text = f"[发送] 文本: {text} | 十六进制: {hex_formatted}"
            except:
                hex_str = data.hex().upper()
                hex_formatted = " ".join([hex_str[i:i+2] for i in range(0, len(hex_str), 2)])
                display_text = f"[发送] {hex_formatted}"
        
        # 生成详细文本（包含时间戳）
        detail_text = f"[{timestamp}] {display_text}"
        
        # 获取IP地址（发送端使用本地IP或设备IP）
        import socket
        try:
            # 尝试获取本地IP
            local_ip = socket.gethostbyname(socket.gethostname())
            if local_ip == "127.0.0.1":
                local_ip = "127.0.0.1"
        except:
            local_ip = "127.0.0.1"
        
        # 追加到响应列表
        item = QListWidgetItem()  # 不设置文本，由委托绘制
        # 设置工具提示，鼠标移上去显示完整内容（含时间戳）
        item.setToolTip(detail_text)
        # 存储详细信息用于详情显示（包含时间戳）
        item.setData(Qt.UserRole + 1, detail_text)  # 详细信息
        item.setData(Qt.UserRole + 2, data)  # 原始字节数据
        item.setData(Qt.UserRole + 3, timestamp)  # 时间戳
        item.setData(Qt.UserRole + 4, "发送")  # 类型
        item.setData(Qt.UserRole + 5, local_ip)  # IP地址
        # 存储显示文本用于复制
        item.setData(Qt.UserRole, display_text)
        self.response_list.addItem(item)
        self.response_list.scrollToItem(item)
    
    def _append_received_data(self, data: bytes):
        """在主线程中追加接收到的数据（数据流缓冲处理）"""
        print(f"[DEBUG] _append_received_data called, data length: {len(data) if data else 0}")
        if not data or len(data) == 0:
            print("[DEBUG] Data is empty, returning")
            return
        
        # 将新数据添加到缓冲区
        self.receive_buffer.extend(data)
        
        # 检查是否有换行符（常见的数据包分隔符）
        if b'\n' in self.receive_buffer:
            # 按换行符分割，处理完整的数据包
            parts = self.receive_buffer.split(b'\n')
            # 最后一个部分可能不完整，保留在缓冲区
            self.receive_buffer = parts[-1]
            
            # 处理所有完整的数据包（除了最后一个）
            for part in parts[:-1]:
                if part:  # 忽略空数据包
                    self._display_received_data(part)
        else:
            # 没有换行符，使用超时机制
            # 重置超时定时器
            self.receive_timeout_timer.stop()
            self.receive_timeout_timer.start(self.receive_timeout_ms)
    
    def _flush_receive_buffer(self):
        """超时后刷新缓冲区（认为数据完整）"""
        if self.receive_buffer:
            data = bytes(self.receive_buffer)
            self.receive_buffer.clear()
            self._display_received_data(data)
    
    def _display_received_data(self, data: bytes):
        """显示接收到的完整数据"""
        if not data or len(data) == 0:
            return
        
        display_mode = self.display_mode.currentIndex()
        timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
        
        # 根据显示模式生成显示文本（不包含时间戳）
        if display_mode == 0:  # 文本显示
            try:
                text = data.decode("utf-8", errors="replace")
                # 列表显示使用原始文本，不进行JSON格式化
                display_text = f"[接收] {text}"
            except:
                display_text = "[接收] [无法解码为文本]"
        elif display_mode == 1:  # 十六进制显示
            hex_str = data.hex().upper()
            hex_formatted = " ".join([hex_str[i:i+2] for i in range(0, len(hex_str), 2)])
            display_text = f"[接收] {hex_formatted}"
        else:  # 混合显示
            try:
                text = data.decode("utf-8", errors="replace")
                # 列表显示使用原始文本，不进行JSON格式化
                hex_str = data.hex().upper()
                hex_formatted = " ".join([hex_str[i:i+2] for i in range(0, len(hex_str), 2)])
                display_text = f"[接收] 文本: {text} | 十六进制: {hex_formatted}"
            except:
                hex_str = data.hex().upper()
                hex_formatted = " ".join([hex_str[i:i+2] for i in range(0, len(hex_str), 2)])
                display_text = f"[接收] {hex_formatted}"
        
        # 生成详细文本（包含时间戳）
        detail_text = f"[{timestamp}] {display_text}"
        
        # 获取IP地址（接收端使用服务端IP，即device.host）
        ip_address = self.device.host if hasattr(self, 'device') else "N/A"
        
        # 追加到响应列表
        item = QListWidgetItem()  # 不设置文本，由委托绘制
        # 设置工具提示，鼠标移上去显示完整内容（含时间戳）
        item.setToolTip(detail_text)
        # 存储详细信息用于详情显示（包含时间戳）
        item.setData(Qt.UserRole + 1, detail_text)  # 详细信息
        item.setData(Qt.UserRole + 2, data)  # 原始字节数据
        item.setData(Qt.UserRole + 3, timestamp)  # 时间戳
        item.setData(Qt.UserRole + 4, "接收")  # 类型
        item.setData(Qt.UserRole + 5, ip_address)  # IP地址
        # 存储显示文本用于复制
        item.setData(Qt.UserRole, display_text)
        self.response_list.addItem(item)
        self.response_list.scrollToItem(item)
        
        # 更新状态
        self.status_label.setText(f"收到数据: {len(data)} 字节")
        
        # 记录接收历史
        try:
            text_repr = data.decode("utf-8", errors="replace")
        except:
            text_repr = data.hex()
        self.database.add_history(
            self.device.device_id, "TCP",
            "[接收]", text_repr, None, None, 0
        )
    
    def on_connection_error(self, error: str):
        """连接错误回调"""
        # 使用信号机制确保在主线程中执行
        self.data_receiver.error_occurred.emit(error)
    
    def _handle_connection_error(self, error: str):
        """在主线程中处理连接错误"""
        self.connection_status.setText(f"连接错误: {error}")
        self.connection_status.setStyleSheet("padding: 5px; background-color: #f8d7da;")
        self.status_label.setText("连接错误")
        self.connect_btn.setText("连接")
        self.connect_btn.setEnabled(True)
        self.disconnect_btn.setEnabled(False)
        self.send_btn.setEnabled(False)
        self.stress_test_btn.setEnabled(False)
        self.device.is_connected = False
    
    def clear_response(self):
        """清空接收数据"""
        self.response_list.clear()
        self.status_label.setText("已清空接收数据")
    
    def copy_selected_item(self):
        """复制选中的单一条项目"""
        current_item = self.response_list.currentItem()
        if current_item:
            # 获取存储的原始数据
            text = current_item.data(Qt.UserRole)
            if not text:
                # 如果没有存储数据，使用文本内容
                text = current_item.text()
            clipboard = QApplication.clipboard()
            clipboard.setText(text)
            self.status_label.setText("已复制到剪贴板")
        else:
            self.status_label.setText("请先选择要复制的项目")
    
    def show_context_menu(self, position):
        """显示右键菜单"""
        item = self.response_list.itemAt(position)
        if not item:
            return
        
        menu = QMenu(self)
        
        expand_action = menu.addAction("展开")
        expand_action.triggered.connect(lambda: self.expand_item(item))
        
        copy_action = menu.addAction("复制")
        copy_action.triggered.connect(lambda: self.copy_item(item))
        
        add_to_notebook_action = menu.addAction("添加到命令库")
        add_to_notebook_action.triggered.connect(lambda: self.add_to_notebook(item))
        
        mark_action = menu.addAction("标记")
        mark_action.triggered.connect(lambda: self.mark_item(item))
        
        unmark_action = menu.addAction("取消标记")
        unmark_action.triggered.connect(lambda: self.unmark_item(item))
        
        menu.addSeparator()
        
        delete_action = menu.addAction("删除")
        delete_action.triggered.connect(lambda: self.delete_item(item))
        
        menu.exec_(self.response_list.mapToGlobal(position))
    
    def expand_item(self, item: QListWidgetItem):
        """展开项目，在新窗口中显示详情（包含时间戳）"""
        # 获取详细信息（包含时间戳）
        detail_text = item.data(Qt.UserRole + 1)
        if not detail_text:
            # 兼容旧数据
            detail_text = item.data(Qt.UserRole) or item.text()
        
        # 获取其他详细信息
        timestamp = item.data(Qt.UserRole + 3) or ""
        item_type = item.data(Qt.UserRole + 4) or ""
        data_bytes = item.data(Qt.UserRole + 2)
        
        dialog = QDialog(self)
        dialog.setWindowTitle("查看详情")
        dialog.setModal(True)
        layout = QVBoxLayout()
        
        # 创建详细信息文本（格式化显示）
        info_text = QTextEdit()
        info_text.setReadOnly(True)
        info_text.setLineWrapMode(QTextEdit.WidgetWidth)  # 自动换行
        info_lines = []
        if timestamp:
            info_lines.append(f"时间: {timestamp}")
        if item_type:
            info_lines.append(f"类型: {item_type}")
        if data_bytes:
            info_lines.append(f"字节长度: {len(data_bytes)} 字节")
            # 显示十六进制表示
            hex_str = data_bytes.hex().upper()
            hex_formatted = " ".join([hex_str[i:i+2] for i in range(0, len(hex_str), 2)])
            info_lines.append(f"十六进制: {hex_formatted}")
            # 尝试解码为文本，如果是JSON则格式化美化
            try:
                text_repr = data_bytes.decode("utf-8", errors="replace")
                # 在详情窗口中，如果是JSON则格式化美化
                formatted_text = self._try_format_json(text_repr)
                info_lines.append(f"文本: {formatted_text}")
            except:
                pass
        
        if info_lines:
            info_text.setPlainText("\n".join(info_lines))
            info_text.setStyleSheet("padding: 10px; background-color: #f5f5f5; border: 1px solid #ccc;")
            info_text.setFont(QFont("Consolas", 9))
            info_text.setMaximumHeight(150)  # 限制高度，自动滚动
            layout.addWidget(info_text)
        
        # 显示完整内容（如果是JSON则格式化美化）
        text_edit = QTextEdit()
        text_edit.setReadOnly(True)
        text_edit.setLineWrapMode(QTextEdit.WidgetWidth)  # 自动换行
        
        # 尝试从原始数据中提取文本，如果是JSON则格式化美化
        display_detail_text = detail_text
        if data_bytes:
            try:
                text_repr = data_bytes.decode("utf-8", errors="replace")
                # 检查是否为JSON格式，如果是则格式化美化
                formatted_json = self._try_format_json(text_repr)
                if formatted_json != text_repr:
                    # 如果是JSON且已格式化，重新构建显示文本
                    # 直接使用时间戳和类型信息重新构建，更可靠
                    type_prefix = "[接收]" if item_type == "接收" else "[发送]"
                    if timestamp:
                        display_detail_text = f"[{timestamp}] {type_prefix} {formatted_json}"
                    else:
                        display_detail_text = f"{type_prefix} {formatted_json}"
            except Exception as e:
                # 如果出错，使用原始detail_text
                pass
        
        text_edit.setPlainText(display_detail_text)
        text_edit.setFont(QFont("Consolas", 10))
        layout.addWidget(text_edit)
        
        buttons = QDialogButtonBox(QDialogButtonBox.Ok)
        buttons.accepted.connect(dialog.accept)
        layout.addWidget(buttons)
        
        dialog.setLayout(layout)
        dialog.resize(600, 500)
        dialog.exec()
    
    def copy_item(self, item: QListWidgetItem):
        """复制项目"""
        text = item.data(Qt.UserRole)
        if not text:
            text = item.text()
        clipboard = QApplication.clipboard()
        clipboard.setText(text)
        self.status_label.setText("已复制到剪贴板")
    
    def mark_item(self, item: QListWidgetItem):
        """标记项目"""
        item.setBackground(self.mark_color)
        self.status_label.setText("已标记")
    
    def unmark_item(self, item: QListWidgetItem):
        """取消标记项目"""
        # 恢复白色背景
        item.setBackground(QColor(255, 255, 255))
        self.status_label.setText("已取消标记")
    
    def delete_item(self, item: QListWidgetItem):
        """删除项目"""
        row = self.response_list.row(item)
        self.response_list.takeItem(row)
        self.status_label.setText("已删除")
    
    def set_mark_color(self, color: QColor):
        """设置标记颜色"""
        self.mark_color = color
    
    def add_to_notebook(self, item: QListWidgetItem):
        """添加到命令库"""
        text = item.data(Qt.UserRole)
        if not text:
            text = item.text()
        
        if not text:
            self.status_label.setText("错误: 内容为空")
            return
        
        # 提取时间戳和内容
        import re
        match = re.match(r'\[(\d{2}:\d{2}:\d{2})\]\s*(.*)', text)
        if match:
            timestamp, content = match.groups()
            name = f"消息_{timestamp}"
        else:
            # 如果没有时间戳，使用前30个字符作为名称
            name = text[:30].replace('\n', ' ').replace('\r', '')
            if len(text) > 30:
                name += "..."
            content = text
        
        # 调用命令库添加命令
        if hasattr(self, 'command_notebook') and self.command_notebook:
            # 获取选中的文件夹
            selected = self.command_notebook.tree.currentItem()
            parent_id = None
            if selected:
                selected_id = selected.data(0, Qt.UserRole)
                if selected_id and selected_id in self.command_notebook.commands:
                    selected_cmd = self.command_notebook.commands[selected_id]
                    if selected_cmd.is_folder:
                        parent_id = selected_cmd.item_id
            
            # 使用命令库的add_command方法
            cmd = self.command_notebook.add_command(name, content, parent_id)
            if cmd:
                self.status_label.setText(f"已添加到命令库: {name}")
            else:
                self.status_label.setText("添加失败")
        else:
            self.status_label.setText("错误: 命令库未初始化")
    
    def start_stress_test(self):
        """开始压测"""
        if not self.connection.is_connected:
            self.status_label.setText("错误: 未连接")
            return
        
        # 获取要发送的数据
        raw_text = self.data_edit.text()
        if not raw_text:
            self.status_label.setText("错误: 请输入要发送的数据")
            return
        
        # 根据模式解析数据
        is_hex = self.hex_mode_check.currentIndex() == 1
        try:
            if is_hex:
                hex_clean = raw_text.replace(" ", "").replace("\n", "").replace("\r", "").replace("\t", "")
                if not hex_clean:
                    self.status_label.setText("错误: 十六进制数据不能为空")
                    return
                data = bytes.fromhex(hex_clean)
                data_text = raw_text
            else:
                data_text = raw_text.strip()
                if not data_text:
                    self.status_label.setText("错误: 数据不能为空")
                    return
                data = data_text.encode("utf-8")
        except Exception as e:
            self.status_label.setText(f"错误: 数据格式错误 - {str(e)}")
            return
        
        # 获取压测配置
        total_count = self.stress_count_spin.value()
        interval_ms = self.stress_interval_spin.value()
        
        # 初始化压测状态
        self.stress_test_count = 0
        self.stress_test_total = total_count
        self.stress_test_data = data
        
        # 禁用相关控件
        self.send_btn.setEnabled(False)
        self.stress_test_btn.setEnabled(False)
        self.data_edit.setEnabled(False)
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
        
        # 更新状态
        self.status_label.setText(f"压测进行中: 0/{total_count}")
        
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
        success, error = self.connection.send(self.stress_test_data)
        self.stress_test_count += 1
        
        if success:
            # 显示发送日志
            self._append_sent_data(self.stress_test_data)
            
            # 更新状态
            self.status_label.setText(f"压测进行中: {self.stress_test_count}/{self.stress_test_total}")
        else:
            # 发送失败，停止压测
            self.status_label.setText(f"压测失败: {error} (已发送: {self.stress_test_count}/{self.stress_test_total})")
            self.stop_stress_test()
    
    def stop_stress_test(self):
        """停止压测"""
        if self.stress_test_timer:
            self.stress_test_timer.stop()
            self.stress_test_timer.deleteLater()
            self.stress_test_timer = None
        
        # 恢复控件状态
        if self.connection and self.connection.is_connected:
            self.send_btn.setEnabled(True)
        self.stress_test_btn.setEnabled(True)
        self.data_edit.setEnabled(True)
        self.stress_count_spin.setEnabled(True)
        self.stress_interval_spin.setEnabled(True)
        self.stress_stop_btn.setEnabled(False)
        
        # 更新状态
        if self.stress_test_count >= self.stress_test_total:
            self.status_label.setText(f"压测完成: 已发送 {self.stress_test_count} 条")
        else:
            self.status_label.setText(f"压测已停止: 已发送 {self.stress_test_count}/{self.stress_test_total} 条")
        
        # 清除状态
        self.stress_test_count = 0
        self.stress_test_total = 0
        self.stress_test_data = None
    
    def eventFilter(self, obj, event):
        """事件过滤器：点击外部区域时清除列表选中"""
        if event.type() == QEvent.MouseButtonPress:
            # 检查点击是否在响应列表内
            if hasattr(self, 'response_list') and self.response_list:
                global_pos = event.globalPos()
                list_widget_pos = self.response_list.mapFromGlobal(global_pos)
                if not self.response_list.rect().contains(list_widget_pos):
                    # 点击在列表外，清除选中
                    self.response_list.clearSelection()
                else:
                    # 点击在列表内部的空白区域时，同样清除选中
                    if self.response_list.itemAt(list_widget_pos) is None:
                        self.response_list.clearSelection()
        return super().eventFilter(obj, event)
    
    def _try_format_json(self, text: str) -> str:
        """尝试格式化JSON文本，如果是有效的JSON则美化输出"""
        if not text or not text.strip():
            return text
        
        # 去除首尾空白字符
        text_stripped = text.strip()
        
        # 检查是否看起来像JSON（以{或[开头）
        if not (text_stripped.startswith('{') or text_stripped.startswith('[')):
            return text
        
        try:
            # 尝试解析JSON
            json_obj = json.loads(text_stripped)
            # 格式化JSON（缩进2个空格，确保ASCII字符，中文等保持不变）
            formatted = json.dumps(json_obj, ensure_ascii=False, indent=2)
            return formatted
        except (json.JSONDecodeError, ValueError):
            # 如果不是有效的JSON，返回原始文本
            return text
    
    def closeEvent(self, event):
        """窗口关闭事件"""
        # 停止压测
        self.stop_stress_test()
        # 停止接收超时定时器
        if hasattr(self, 'receive_timeout_timer'):
            self.receive_timeout_timer.stop()
        # 刷新缓冲区（显示剩余数据）
        if hasattr(self, 'receive_buffer') and self.receive_buffer:
            self._flush_receive_buffer()
        
        # 断开连接（这会清理连接线程）
        if self.connection and self.connection.is_connected:
            self.disconnect()
        
        # 确保连接线程完全终止
        if self.connect_worker:
            if self.connect_worker.isRunning():
                self.connect_worker.quit()
                if not self.connect_worker.wait(2000):  # 等待最多2秒
                    self.connect_worker.terminate()  # 如果等待超时，强制终止
                    self.connect_worker.wait(1000)
            # 清理线程对象
            self.connect_worker.deleteLater()
            self.connect_worker = None
        
        event.accept()
