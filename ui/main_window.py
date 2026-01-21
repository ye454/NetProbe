"""
主窗口UI模块 - 重构版本
"""
from PySide6.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
                               QPushButton, QLineEdit, QLabel, QListWidget,
                               QListWidgetItem, QMessageBox, QDialog,
                               QDialogButtonBox, QFormLayout, QTabWidget,
                               QMenuBar, QMenu, QColorDialog, QGroupBox,
                               QGridLayout, QSpinBox, QSlider, QApplication,
                               QToolButton)
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QColor, QFont
from typing import Optional
from core.database import Database
from core.device_manager import DeviceManager, Device
from ui.tcp_window import TCPWindow
from ui.http_window import HTTPWindow
from ui.tcp_server_window import TCPServerWindow


class ChineseColorDialog(QDialog):
    """中文颜色选择对话框（类似QColorDialog布局）"""
    
    def __init__(self, initial_color: QColor = None, parent=None):
        super().__init__(parent)
        self.selected_color = initial_color if initial_color else QColor(255, 255, 0)
        self.setWindowTitle("选择标记颜色")
        self.setModal(True)
        self.init_ui()
        self.update_color()
    
    def init_ui(self):
        """初始化UI（类似QColorDialog的布局）"""
        layout = QVBoxLayout()
        
        # 主区域：左右布局
        main_layout = QHBoxLayout()
        
        # 左侧：颜色选择区域（类似QColorDialog的左侧）
        left_widget = QWidget()
        left_layout = QVBoxLayout()
        
        # 颜色预览
        preview_label = QLabel("颜色预览")
        left_layout.addWidget(preview_label)
        self.color_preview = QLabel()
        self.color_preview.setMinimumHeight(100)
        self.color_preview.setStyleSheet(f"background-color: {self.selected_color.name()}; border: 2px solid #000;")
        left_layout.addWidget(self.color_preview)
        
        # 基本颜色网格（类似QColorDialog的预设颜色）
        basic_colors_label = QLabel("基本颜色")
        left_layout.addWidget(basic_colors_label)
        basic_colors_layout = QGridLayout()
        basic_colors = [
            QColor(255, 255, 255), QColor(192, 192, 192), QColor(128, 128, 128), QColor(0, 0, 0),
            QColor(255, 0, 0), QColor(128, 0, 0), QColor(255, 255, 0), QColor(128, 128, 0),
            QColor(0, 255, 0), QColor(0, 128, 0), QColor(0, 255, 255), QColor(0, 128, 128),
            QColor(0, 0, 255), QColor(0, 0, 128), QColor(255, 0, 255), QColor(128, 0, 128),
        ]
        for i, color in enumerate(basic_colors):
            btn = QPushButton()
            btn.setFixedSize(30, 30)
            btn.setStyleSheet(f"background-color: {color.name()}; border: 1px solid #000;")
            btn.clicked.connect(lambda checked, c=color: self.set_color(c))
            basic_colors_layout.addWidget(btn, i // 4, i % 4)
        left_layout.addLayout(basic_colors_layout)
        
        left_widget.setLayout(left_layout)
        main_layout.addWidget(left_widget)
        
        # 右侧：RGB输入和自定义颜色（类似QColorDialog的右侧）
        right_widget = QWidget()
        right_layout = QVBoxLayout()
        
        # RGB值输入
        rgb_group = QGroupBox("RGB值")
        rgb_layout = QGridLayout()
        
        rgb_layout.addWidget(QLabel("红色(R):"), 0, 0)
        self.r_spin = QSpinBox()
        self.r_spin.setRange(0, 255)
        self.r_spin.setValue(self.selected_color.red())
        self.r_spin.valueChanged.connect(self.on_rgb_changed)
        rgb_layout.addWidget(self.r_spin, 0, 1)
        self.r_slider = QSlider(Qt.Horizontal)
        self.r_slider.setRange(0, 255)
        self.r_slider.setValue(self.selected_color.red())
        self.r_slider.valueChanged.connect(self.on_r_slider_changed)
        rgb_layout.addWidget(self.r_slider, 0, 2)
        
        rgb_layout.addWidget(QLabel("绿色(G):"), 1, 0)
        self.g_spin = QSpinBox()
        self.g_spin.setRange(0, 255)
        self.g_spin.setValue(self.selected_color.green())
        self.g_spin.valueChanged.connect(self.on_rgb_changed)
        rgb_layout.addWidget(self.g_spin, 1, 1)
        self.g_slider = QSlider(Qt.Horizontal)
        self.g_slider.setRange(0, 255)
        self.g_slider.setValue(self.selected_color.green())
        self.g_slider.valueChanged.connect(self.on_g_slider_changed)
        rgb_layout.addWidget(self.g_slider, 1, 2)
        
        rgb_layout.addWidget(QLabel("蓝色(B):"), 2, 0)
        self.b_spin = QSpinBox()
        self.b_spin.setRange(0, 255)
        self.b_spin.setValue(self.selected_color.blue())
        self.b_spin.valueChanged.connect(self.on_rgb_changed)
        rgb_layout.addWidget(self.b_spin, 2, 1)
        self.b_slider = QSlider(Qt.Horizontal)
        self.b_slider.setRange(0, 255)
        self.b_slider.setValue(self.selected_color.blue())
        self.b_slider.valueChanged.connect(self.on_b_slider_changed)
        rgb_layout.addWidget(self.b_slider, 2, 2)
        
        rgb_group.setLayout(rgb_layout)
        right_layout.addWidget(rgb_group)
        
        right_layout.addStretch()
        right_widget.setLayout(right_layout)
        main_layout.addWidget(right_widget)
        
        layout.addLayout(main_layout)
        
        # 按钮
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.button(QDialogButtonBox.Ok).setText("确定")
        buttons.button(QDialogButtonBox.Cancel).setText("取消")
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        
        self.setLayout(layout)
        self.resize(500, 400)
    
    def on_r_slider_changed(self, value):
        """红色滑块改变"""
        self.r_spin.blockSignals(True)
        self.r_spin.setValue(value)
        self.r_spin.blockSignals(False)
        self.on_rgb_changed()
    
    def on_g_slider_changed(self, value):
        """绿色滑块改变"""
        self.g_spin.blockSignals(True)
        self.g_spin.setValue(value)
        self.g_spin.blockSignals(False)
        self.on_rgb_changed()
    
    def on_b_slider_changed(self, value):
        """蓝色滑块改变"""
        self.b_spin.blockSignals(True)
        self.b_spin.setValue(value)
        self.b_spin.blockSignals(False)
        self.on_rgb_changed()
    
    def on_rgb_changed(self):
        """RGB值改变"""
        self.selected_color = QColor(
            self.r_spin.value(),
            self.g_spin.value(),
            self.b_spin.value()
        )
        self.update_color()
    
    def update_color(self):
        """更新颜色预览和滑块"""
        self.color_preview.setStyleSheet(f"background-color: {self.selected_color.name()}; border: 2px solid #000;")
        self.r_spin.blockSignals(True)
        self.g_spin.blockSignals(True)
        self.b_spin.blockSignals(True)
        self.r_slider.blockSignals(True)
        self.g_slider.blockSignals(True)
        self.b_slider.blockSignals(True)
        
        self.r_spin.setValue(self.selected_color.red())
        self.g_spin.setValue(self.selected_color.green())
        self.b_spin.setValue(self.selected_color.blue())
        self.r_slider.setValue(self.selected_color.red())
        self.g_slider.setValue(self.selected_color.green())
        self.b_slider.setValue(self.selected_color.blue())
        
        self.r_spin.blockSignals(False)
        self.g_spin.blockSignals(False)
        self.b_spin.blockSignals(False)
        self.r_slider.blockSignals(False)
        self.g_slider.blockSignals(False)
        self.b_slider.blockSignals(False)
    
    def set_color(self, color: QColor):
        """设置颜色"""
        self.selected_color = color
        self.update_color()
    
    def get_color(self) -> QColor:
        """获取选中的颜色"""
        return self.selected_color


class DeviceDialog(QDialog):
    """设备编辑对话框（仅TCP）"""
    
    def __init__(self, parent=None, device: Device = None):
        super().__init__(parent)
        self.device = device
        self.setWindowTitle("编辑设备" if device else "新建TCP设备")
        self.setModal(True)
        self.init_ui()
    
    def init_ui(self):
        layout = QFormLayout()
        
        self.name_edit = QLineEdit()
        self.host_edit = QLineEdit()
        self.port_edit = QLineEdit()
        self.port_edit.setPlaceholderText("必填，范围: 1-65535")
        
        layout.addRow("名称:", self.name_edit)
        layout.addRow("主机:", self.host_edit)
        layout.addRow("端口:", self.port_edit)
        
        if self.device:
            self.name_edit.setText(self.device.name)
            self.host_edit.setText(self.device.host)
            if self.device.port:
                self.port_edit.setText(str(self.device.port))
        
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addRow(buttons)
        
        self.setLayout(layout)
    
    def get_data(self):
        """获取输入数据"""
        port_text = self.port_edit.text().strip()
        if not port_text:
            return None
        
        try:
            port = int(port_text)
            if port < 1 or port > 65535:
                return None
        except ValueError:
            return None
        
        return {
            "name": self.name_edit.text(),
            "host": self.host_edit.text(),
            "port": port,
            "protocol": "TCP"
        }


class MainWindow(QMainWindow):
    """主窗口"""
    
    def __init__(self):
        super().__init__()
        self.database = Database()
        self.device_manager = DeviceManager(self.database)
        self.current_device: Optional[Device] = None
        self.current_tcp_window: Optional[TCPWindow] = None
        self.http_window: Optional[HTTPWindow] = None
        self.tcp_server_window: Optional[TCPServerWindow] = None
        self.mark_color = QColor(255, 255, 0)  # 默认黄色
        # 全局字体大小（默认9）
        self.global_font_size = self.load_global_font_size()
        # 标记接收功能（默认关闭）
        self.mark_receive_enabled = self.load_mark_receive_setting()
        
        self.setWindowTitle("NetProbe - TCP/HTTP 测试工具")
        self.setGeometry(100, 100, 1000, 600)
        
        # 设置全局字体大小
        self.apply_global_font()
        
        self.init_ui()
        self.refresh_device_list()
        
        # 定时检查连接状态
        self.status_timer = QTimer()
        self.status_timer.timeout.connect(self.update_connection_status)
        self.status_timer.start(1000)  # 每2秒检查一次
    
    def init_ui(self):
        """初始化UI"""
        # 创建菜单栏
        self.create_menu_bar()
        
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)  # 减少顶部间距
        main_layout.setSpacing(0)  # 减少间距
        
        # 功能区域（TCP/HTTP分离）
        right_panel = self.create_function_panel()
        main_layout.addWidget(right_panel)
    
    def create_menu_bar(self):
        """创建菜单栏"""
        menubar = self.menuBar()
        
        # 设置菜单
        settings_menu = menubar.addMenu("设置")
        
        # 标记颜色设置
        mark_color_action = settings_menu.addAction("标记颜色")
        mark_color_action.triggered.connect(self.set_mark_color)
        
        # 字体大小设置
        font_size_action = settings_menu.addAction("字体大小")
        font_size_action.triggered.connect(self.set_font_size)
        
        # 标记接收功能（复选框）
        from PySide6.QtGui import QAction
        self.mark_receive_action = QAction("标记接收", self)
        self.mark_receive_action.setCheckable(True)
        self.mark_receive_action.setChecked(self.mark_receive_enabled)
        self.mark_receive_action.triggered.connect(self.toggle_mark_receive)
        settings_menu.addAction(self.mark_receive_action)
    
    def create_device_panel(self) -> QWidget:
        """创建设备管理面板（简化版）"""
        panel = QWidget()
        layout = QVBoxLayout()
        
        # 标题栏：标题（折叠按钮已移到外部）
        title_label = QLabel("TCP设备")
        title_label.setStyleSheet("font-weight: bold; font-size: 14px;")
        layout.addWidget(title_label)
        
        # 设备列表（简化：名字+主机号）
        self.device_list = QListWidget()
        self.device_list.itemClicked.connect(self.on_device_clicked)
        self.device_list_visible = True  # 设备列表可见状态
        layout.addWidget(self.device_list)
        
        # 按钮组
        btn_layout = QHBoxLayout()
        self.add_device_btn = QPushButton("新建")
        self.add_device_btn.clicked.connect(self.add_device)
        self.edit_device_btn = QPushButton("编辑")
        self.edit_device_btn.clicked.connect(self.edit_device)
        self.delete_device_btn = QPushButton("删除")
        self.delete_device_btn.clicked.connect(self.delete_device)
        
        btn_layout.addWidget(self.add_device_btn)
        btn_layout.addWidget(self.edit_device_btn)
        btn_layout.addWidget(self.delete_device_btn)
        layout.addLayout(btn_layout)
        
        # 连接状态显示（底部）
        self.status_label = QLabel("未连接")
        self.status_label.setStyleSheet("padding: 5px; background-color: #f0f0f0;")
        self.status_label.setFont(QFont("Consolas", self.global_font_size))
        layout.addWidget(self.status_label)
        
        panel.setLayout(layout)
        return panel
    
    def create_function_panel(self) -> QWidget:
        """创建功能面板（TCP/HTTP分离）"""
        tabs = QTabWidget()
        
        # TCP测试标签页（包含设备列表）
        self.tcp_container = QWidget()
        tcp_layout = QHBoxLayout()
        
        # 左侧：设备列表容器（包含折叠按钮和设备列表面板）
        left_container = QWidget()
        left_container_layout = QVBoxLayout()
        left_container_layout.setContentsMargins(0, 0, 0, 0)
        left_container_layout.setSpacing(0)
        
        # 折叠按钮（始终可见，放在容器顶部右侧）
        toggle_btn_layout = QHBoxLayout()
        toggle_btn_layout.setContentsMargins(0, 5, 5, 5)  # 设置边距，确保按钮可见
        toggle_btn_layout.addStretch()
        self.toggle_device_list_btn = QToolButton()
        self.toggle_device_list_btn.setArrowType(Qt.LeftArrow)  # 默认左箭头（表示可以折叠）
        self.toggle_device_list_btn.setToolTip("收起设备列表")
        self.toggle_device_list_btn.setFixedSize(24, 24)  # 固定尺寸，确保箭头可见
        self.toggle_device_list_btn.setAutoRaise(False)  # 保持按钮边框，更明显
        self.toggle_device_list_btn.setStyleSheet("QToolButton { border: 1px solid #ccc; border-radius: 3px; background-color: #f0f0f0; }")
        self.toggle_device_list_btn.clicked.connect(self.toggle_device_list)
        toggle_btn_layout.addWidget(self.toggle_device_list_btn)
        left_container_layout.addLayout(toggle_btn_layout)
        
        # 设备列表面板（可隐藏）
        self.left_panel = self.create_device_panel()
        self.device_list_visible = True  # 设备列表可见状态
        left_container_layout.addWidget(self.left_panel, 1)
        
        left_container.setLayout(left_container_layout)
        # 设置最小宽度，隐藏时不占用空间
        self.left_panel.setMinimumWidth(200)  # 显示时的最小宽度
        tcp_layout.addWidget(left_container, 0)  # 使用0而不是1，让布局更灵活
        
        # 右侧：TCP窗口内容
        tcp_content = QWidget()
        tcp_content_layout = QVBoxLayout()
        self.tcp_placeholder = QWidget()
        tcp_placeholder_layout = QVBoxLayout()
        tcp_placeholder_layout.addWidget(QLabel("请从左侧选择一个TCP设备"))
        tcp_placeholder_layout.addStretch()
        self.tcp_placeholder.setLayout(tcp_placeholder_layout)
        tcp_content_layout.addWidget(self.tcp_placeholder)
        tcp_content.setLayout(tcp_content_layout)
        tcp_layout.addWidget(tcp_content, 4)
        
        self.tcp_container.setLayout(tcp_layout)
        tabs.addTab(self.tcp_container, "TCP Socket")
        
        # TCP服务端模拟标签页
        self.tcp_server_window = TCPServerWindow(self.database)
        tabs.addTab(self.tcp_server_window, "TCP服务端")
        
        return tabs
    
    def refresh_device_list(self):
        """刷新设备列表（仅显示TCP设备）"""
        self.device_list.clear()
        devices = self.device_manager.get_all_devices()
        tcp_devices = [d for d in devices if d.protocol == "TCP"]
        
        for device in tcp_devices:
            # 显示格式：名字 | 主机:端口
            host_port = f"{device.host}:{device.port}" if device.port else device.host
            item_text = f"{device.name} | {host_port}"
            item = QListWidgetItem(item_text)
            item.setData(Qt.UserRole, device.device_id)
            self.device_list.addItem(item)
    
    def on_device_clicked(self, item: QListWidgetItem):
        """设备点击事件"""
        device_id = item.data(Qt.UserRole)
        device = self.device_manager.get_device(device_id)
        if not device or device.protocol != "TCP":
            return
        
        # 如果切换设备，先断开之前的连接
        if self.current_tcp_window and self.current_device and self.current_device.device_id != device_id:
            if hasattr(self.current_tcp_window, 'connection') and self.current_tcp_window.connection:
                if self.current_tcp_window.connection.is_connected:
                    self.current_tcp_window.disconnect()
        
        self.current_device = device
        
        # 创建或切换到TCP窗口
        # 找到右侧的TCP内容容器
        tcp_layout = self.tcp_container.layout()
        tcp_content = tcp_layout.itemAt(1).widget()  # 右侧内容区域
        content_layout = tcp_content.layout()
        
        if self.current_tcp_window:
            content_layout.removeWidget(self.current_tcp_window)
            self.current_tcp_window.deleteLater()
        if self.tcp_placeholder:
            content_layout.removeWidget(self.tcp_placeholder)
            self.tcp_placeholder.deleteLater()
            self.tcp_placeholder = None
        
        self.current_tcp_window = TCPWindow(device, self.database, self.mark_color, self.global_font_size)
        content_layout.addWidget(self.current_tcp_window)
        
        # 自动连接
        if self.current_tcp_window and hasattr(self.current_tcp_window, 'connection'):
            if not self.current_tcp_window.connection.is_connected:
                self.current_tcp_window.connect()
        
        # 更新连接状态
        self.update_connection_status()
    
    def add_device(self):
        """添加TCP设备"""
        dialog = DeviceDialog(self)
        if dialog.exec() == QDialog.Accepted:
            data = dialog.get_data()
            if data is None:
                QMessageBox.warning(self, "错误", "端口格式错误，请输入1-65535之间的数字")
                return
            if not data["name"] or not data["host"]:
                QMessageBox.warning(self, "错误", "名称和主机不能为空")
                return
            self.device_manager.create_device(**data)
            self.refresh_device_list()
    
    def edit_device(self):
        """编辑设备"""
        selected = self.device_list.currentItem()
        if not selected:
            QMessageBox.warning(self, "提示", "请先选择设备")
            return
        
        device_id = selected.data(Qt.UserRole)
        device = self.device_manager.get_device(device_id)
        if not device:
            return
        
        dialog = DeviceDialog(self, device)
        if dialog.exec() == QDialog.Accepted:
            data = dialog.get_data()
            if data is None:
                QMessageBox.warning(self, "错误", "端口格式错误，请输入1-65535之间的数字")
                return
            self.device_manager.update_device(device_id, **data)
            self.refresh_device_list()
            # 如果正在使用该设备，重新加载
            if self.current_device and self.current_device.device_id == device_id:
                # 重新获取设备并触发点击事件
                updated_device = self.device_manager.get_device(device_id)
                if updated_device:
                    # 找到新的item并触发点击
                    for i in range(self.device_list.count()):
                        item = self.device_list.item(i)
                        if item and item.data(Qt.UserRole) == device_id:
                            self.on_device_clicked(item)
                            break
    
    def delete_device(self):
        """删除设备"""
        selected = self.device_list.currentItem()
        if not selected:
            QMessageBox.warning(self, "提示", "请先选择设备")
            return
        
        device_id = selected.data(Qt.UserRole)
        reply = QMessageBox.question(
            self, "确认", "确定要删除该设备吗？",
            QMessageBox.Yes | QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            self.device_manager.delete_device(device_id)
            self.refresh_device_list()
            if self.current_device and self.current_device.device_id == device_id:
                self.current_device = None
                tcp_layout = self.tcp_container.layout()
                tcp_content = tcp_layout.itemAt(1).widget()
                content_layout = tcp_content.layout()
                if self.current_tcp_window:
                    content_layout.removeWidget(self.current_tcp_window)
                    self.current_tcp_window.deleteLater()
                    self.current_tcp_window = None
                self.tcp_placeholder = QWidget()
                tcp_placeholder_layout = QVBoxLayout()
                tcp_placeholder_layout.addWidget(QLabel("请从左侧选择一个TCP设备"))
                tcp_placeholder_layout.addStretch()
                self.tcp_placeholder.setLayout(tcp_placeholder_layout)
                content_layout.addWidget(self.tcp_placeholder)
    
    def update_connection_status(self):
        """更新连接状态"""
        if not self.current_device:
            self.status_label.setText("未连接")
            self.status_label.setStyleSheet("padding: 5px; background-color: #f0f0f0;")
            return
        
        # 从TCP窗口获取实际连接状态
        if self.current_tcp_window and hasattr(self.current_tcp_window, 'connection'):
            if self.current_tcp_window.connection and self.current_tcp_window.connection.is_connected:
                self.status_label.setText(f"已连接: {self.current_device.name}")
                self.status_label.setStyleSheet("padding: 5px; background-color: #d4edda;")
            else:
                self.status_label.setText(f"未连接: {self.current_device.name}")
                self.status_label.setStyleSheet("padding: 5px; background-color: #f8d7da;")
        else:
            self.status_label.setText(f"设备: {self.current_device.name}")
            self.status_label.setStyleSheet("padding: 5px; background-color: #f0f0f0;")
    
    def set_mark_color(self):
        """设置标记颜色"""
        dialog = ChineseColorDialog(self.mark_color, self)
        if dialog.exec() == QDialog.Accepted:
            color = dialog.get_color()
            if color.isValid():
                self.mark_color = color
                # 更新当前TCP窗口的标记颜色
                if self.current_tcp_window:
                    self.current_tcp_window.set_mark_color(color)
    
    def set_font_size(self):
        """设置全局字体大小（支持实时预览）"""
        dialog = QDialog(self)
        dialog.setWindowTitle("设置字体大小")
        dialog.setModal(True)
        layout = QVBoxLayout()
        
        layout.addWidget(QLabel("字体大小 (6-24 pt):"))
        font_spin = QSpinBox()
        font_spin.setMinimum(6)
        font_spin.setMaximum(24)
        font_spin.setValue(self.global_font_size)
        font_spin.setSuffix(" pt")
        
        # 保存原始值，用于取消时恢复
        original_size = self.global_font_size
        
        # 实时预览：值改变时立即更新应用程序全局字体
        def on_value_changed(value):
            self.global_font_size = value
            self.apply_global_font()
        
        font_spin.valueChanged.connect(on_value_changed)
        layout.addWidget(font_spin)
        
        # 预览标签
        preview_label = QLabel("预览文本: ABC abc 123 中文")
        preview_label.setStyleSheet("padding: 10px; border: 1px solid #ccc; background-color: #f5f5f5;")
        layout.addWidget(preview_label)
        
        def update_preview(value):
            font = QFont("Consolas", value)
            preview_label.setFont(font)
            preview_label.setText(f"预览文本 (字体大小: {value} pt): ABC abc 123 中文")
        
        font_spin.valueChanged.connect(update_preview)
        update_preview(self.global_font_size)  # 初始化预览
        
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)
        
        dialog.setLayout(layout)
        
        if dialog.exec() == QDialog.Accepted:
            # 确认保存
            self.save_global_font_size()
        else:
            # 取消时恢复原始值
            if self.global_font_size != original_size:
                self.global_font_size = original_size
                self.apply_global_font()
    
    def load_global_font_size(self) -> int:
        """从数据库加载全局字体大小"""
        try:
            size = self.database.get_setting('global_font_size')
            if size is not None:
                return int(size)
        except:
            pass
        return 9  # 默认值
    
    def save_global_font_size(self):
        """保存全局字体大小到数据库"""
        try:
            self.database.set_setting('global_font_size', str(self.global_font_size))
        except Exception as e:
            print(f"保存字体大小失败: {e}")
    
    def load_mark_receive_setting(self) -> bool:
        """从数据库加载标记接收设置"""
        try:
            value = self.database.get_setting('mark_receive_enabled')
            if value is not None:
                return value.lower() == 'true'
        except:
            pass
        return False  # 默认关闭
    
    def save_mark_receive_setting(self):
        """保存标记接收设置到数据库"""
        try:
            self.database.set_setting('mark_receive_enabled', str(self.mark_receive_enabled).lower())
        except Exception as e:
            print(f"保存标记接收设置失败: {e}")
    
    def toggle_mark_receive(self, checked: bool):
        """切换标记接收功能"""
        self.mark_receive_enabled = checked
        self.save_mark_receive_setting()
        # 通知TCP窗口更新
        if self.current_tcp_window:
            self.current_tcp_window.mark_receive_enabled = checked
            if hasattr(self.current_tcp_window, 'message_delegate'):
                self.current_tcp_window.message_delegate.mark_receive_enabled = checked
            self.current_tcp_window.response_list.viewport().update()  # 刷新显示
    
    def apply_global_font(self):
        """应用全局字体到整个应用程序"""
        # 创建全局字体
        global_font = QFont("Consolas", self.global_font_size)
        # 设置应用程序级字体，影响所有未单独设置字体的组件
        QApplication.setFont(global_font)
        
        # 对于已经明确设置字体的特定组件，也需要更新
        # 更新TCP窗口的特定组件（如果存在）
        if self.current_tcp_window:
            self.current_tcp_window.font_size = self.global_font_size
            if hasattr(self.current_tcp_window, 'response_list'):
                self.current_tcp_window.response_list.setFont(global_font)
            if hasattr(self.current_tcp_window, 'command_notebook'):
                self.current_tcp_window.command_notebook.set_font_size(self.global_font_size)
            # 更新消息委托的字体大小和标记接收设置
            if hasattr(self.current_tcp_window, 'message_delegate'):
                self.current_tcp_window.message_delegate.font_size = self.global_font_size
                self.current_tcp_window.message_delegate.mark_receive_enabled = self.mark_receive_enabled
                self.current_tcp_window.response_list.viewport().update()  # 刷新显示
        
        # 对于设置了固定字体大小的组件，也更新它们
        # TCP服务端窗口的日志（可能使用了setFontFamily）
        if self.tcp_server_window:
            if hasattr(self.tcp_server_window, 'log_text'):
                self.tcp_server_window.log_text.setFont(global_font)
    
    def toggle_device_list(self):
        """切换设备列表的显示/隐藏（折叠/展开）"""
        self.device_list_visible = not self.device_list_visible
        self.left_panel.setVisible(self.device_list_visible)
        
        # 隐藏时不占用空间：设置最大宽度为0
        if self.device_list_visible:
            self.left_panel.setMaximumWidth(16777215)  # Qt默认最大值
            self.left_panel.setMinimumWidth(200)  # 恢复最小宽度
        else:
            self.left_panel.setMaximumWidth(0)  # 隐藏时宽度为0，不占用空间
            self.left_panel.setMinimumWidth(0)
        
        # 更新箭头方向：可见时显示左箭头（可折叠），隐藏时显示右箭头（可展开）
        if self.device_list_visible:
            self.toggle_device_list_btn.setArrowType(Qt.LeftArrow)
            self.toggle_device_list_btn.setToolTip("收起设备列表")
        else:
            self.toggle_device_list_btn.setArrowType(Qt.RightArrow)
            self.toggle_device_list_btn.setToolTip("展开设备列表")
