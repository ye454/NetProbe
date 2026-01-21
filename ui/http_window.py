"""
HTTP测试窗口 - 类似Apifox的接口管理
"""
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QTextEdit,
                               QPushButton, QLabel, QComboBox, QGroupBox,
                               QTableWidget, QTableWidgetItem, QLineEdit,
                               QSplitter, QListWidget, QListWidgetItem)
from PySide6.QtCore import Qt, QThread, Signal
import json
from core.http_tester import HTTPTester
from core.http_api_manager import HTTPApiManager, HTTPApi
from core.environment_manager import EnvironmentManager, Environment
from core.database import Database


class HTTPTestWorker(QThread):
    """HTTP测试工作线程"""
    finished = Signal(bool, str, str, int, int)  # 成功, 错误信息, 响应, 状态码, 耗时
    
    def __init__(self, base_url: str, method: str, path: str,
                 headers: dict, data: str, json_data: dict):
        super().__init__()
        self.base_url = base_url
        self.method = method
        self.path = path
        self.headers = headers
        self.data = data
        self.json_data = json_data
    
    def run(self):
        """执行测试"""
        import requests
        import time
        
        url = self.base_url.rstrip("/") + self.path
        
        start_time = time.time()
        try:
            method = self.method.upper()
            request_kwargs = {
                "timeout": 10,
                "headers": self.headers or {}
            }
            
            if self.json_data:
                request_kwargs["json"] = self.json_data
            elif self.data:
                request_kwargs["data"] = self.data
            
            response = requests.request(method, url, **request_kwargs)
            duration_ms = int((time.time() - start_time) * 1000)
            
            self.finished.emit(True, "", response.text, response.status_code, duration_ms)
            
        except requests.exceptions.Timeout:
            duration_ms = int((time.time() - start_time) * 1000)
            self.finished.emit(False, "请求超时", "", 0, duration_ms)
        except requests.exceptions.ConnectionError as e:
            duration_ms = int((time.time() - start_time) * 1000)
            self.finished.emit(False, f"连接错误: {str(e)}", "", 0, duration_ms)
        except Exception as e:
            duration_ms = int((time.time() - start_time) * 1000)
            self.finished.emit(False, str(e), "", 0, duration_ms)


class HTTPWindow(QWidget):
    """HTTP测试窗口"""
    
    def __init__(self, database: Database):
        super().__init__()
        self.database = database
        self.http_tester = HTTPTester()
        self.api_manager = HTTPApiManager(database)
        self.env_manager = EnvironmentManager(database)
        self.current_api: HTTPApi = None
        self.current_env: Environment = None
        self.test_worker: HTTPTestWorker = None
        self.init_ui()
        self.refresh_api_list()
        self.refresh_env_list()
    
    def init_ui(self):
        """初始化UI"""
        main_layout = QHBoxLayout()
        
        # 左侧：接口列表和环境管理
        left_panel = QWidget()
        left_layout = QVBoxLayout()
        
        # 接口列表
        api_group = QGroupBox("接口列表")
        api_layout = QVBoxLayout()
        self.api_list = QListWidget()
        self.api_list.itemClicked.connect(self.on_api_selected)
        api_layout.addWidget(self.api_list)
        
        api_btn_layout = QHBoxLayout()
        self.add_api_btn = QPushButton("新建接口")
        self.add_api_btn.clicked.connect(self.add_api)
        self.delete_api_btn = QPushButton("删除")
        self.delete_api_btn.clicked.connect(self.delete_api)
        api_btn_layout.addWidget(self.add_api_btn)
        api_btn_layout.addWidget(self.delete_api_btn)
        api_layout.addLayout(api_btn_layout)
        api_group.setLayout(api_layout)
        left_layout.addWidget(api_group)
        
        # 环境管理
        env_group = QGroupBox("环境管理")
        env_layout = QVBoxLayout()
        self.env_combo = QComboBox()
        self.env_combo.currentTextChanged.connect(self.on_env_changed)
        env_layout.addWidget(self.env_combo)
        
        env_btn_layout = QHBoxLayout()
        self.add_env_btn = QPushButton("新建环境")
        self.add_env_btn.clicked.connect(self.add_environment)
        env_btn_layout.addWidget(self.add_env_btn)
        env_layout.addLayout(env_btn_layout)
        env_group.setLayout(env_layout)
        left_layout.addWidget(env_group)
        
        left_panel.setLayout(left_layout)
        main_layout.addWidget(left_panel, 1)
        
        # 右侧：接口编辑和测试
        right_panel = self.create_api_editor()
        main_layout.addWidget(right_panel, 3)
        
        self.setLayout(main_layout)
    
    def create_api_editor(self) -> QWidget:
        """创建接口编辑器"""
        widget = QWidget()
        layout = QVBoxLayout()
        
        # 接口基本信息
        info_group = QGroupBox("接口信息")
        info_layout = QVBoxLayout()
        
        name_layout = QHBoxLayout()
        name_layout.addWidget(QLabel("名称:"))
        self.api_name_edit = QLineEdit()
        name_layout.addWidget(self.api_name_edit)
        info_layout.addLayout(name_layout)
        
        method_layout = QHBoxLayout()
        method_layout.addWidget(QLabel("方法:"))
        self.method_combo = QComboBox()
        self.method_combo.addItems(["GET", "POST", "PUT", "DELETE", "PATCH"])
        method_layout.addWidget(self.method_combo)
        method_layout.addWidget(QLabel("基础URL:"))
        self.base_url_edit = QLineEdit()
        self.base_url_edit.setPlaceholderText("http://example.com")
        method_layout.addWidget(self.base_url_edit)
        info_layout.addLayout(method_layout)
        
        path_layout = QHBoxLayout()
        path_layout.addWidget(QLabel("路径:"))
        self.path_edit = QLineEdit()
        self.path_edit.setText("/")
        path_layout.addWidget(self.path_edit)
        info_layout.addLayout(path_layout)
        
        info_group.setLayout(info_layout)
        layout.addWidget(info_group)
        
        # 请求配置
        request_group = QGroupBox("请求配置")
        request_layout = QVBoxLayout()
        
        self.headers_edit = QTextEdit()
        self.headers_edit.setPlaceholderText('{"Content-Type": "application/json"}')
        self.headers_edit.setMaximumHeight(80)
        request_layout.addWidget(QLabel("请求头:"))
        request_layout.addWidget(self.headers_edit)
        
        self.params_edit = QTextEdit()
        self.params_edit.setPlaceholderText('{"key": "value"}')
        self.params_edit.setMaximumHeight(80)
        request_layout.addWidget(QLabel("查询参数:"))
        request_layout.addWidget(self.params_edit)
        
        self.body_edit = QTextEdit()
        self.body_edit.setPlaceholderText("请求体（JSON或文本）")
        request_layout.addWidget(QLabel("请求体:"))
        request_layout.addWidget(self.body_edit)
        
        request_group.setLayout(request_layout)
        layout.addWidget(request_group)
        
        # 发送按钮
        self.send_btn = QPushButton("发送请求")
        self.send_btn.clicked.connect(self.send_request)
        layout.addWidget(self.send_btn)
        
        # 响应区域
        response_group = QGroupBox("响应")
        response_layout = QVBoxLayout()
        self.response_edit = QTextEdit()
        self.response_edit.setReadOnly(True)
        response_layout.addWidget(self.response_edit)
        response_group.setLayout(response_layout)
        layout.addWidget(response_group)
        
        # 状态信息
        self.status_label = QLabel("等待请求...")
        layout.addWidget(self.status_label)
        
        # 保存按钮
        btn_layout = QHBoxLayout()
        self.save_btn = QPushButton("保存接口")
        self.save_btn.clicked.connect(self.save_api)
        btn_layout.addWidget(self.save_btn)
        btn_layout.addStretch()
        layout.addLayout(btn_layout)
        
        layout.addStretch()
        widget.setLayout(layout)
        return widget
    
    def refresh_api_list(self):
        """刷新接口列表"""
        self.api_list.clear()
        apis = self.api_manager.get_all_apis()
        for api in apis:
            item = QListWidgetItem(f"{api.method} {api.name}")
            item.setData(Qt.UserRole, api.api_id)
            self.api_list.addItem(item)
    
    def refresh_env_list(self):
        """刷新环境列表"""
        self.env_combo.clear()
        envs = self.env_manager.get_all_environments()
        for env in envs:
            self.env_combo.addItem(env.name, env.env_id)
            if env.is_default:
                self.env_combo.setCurrentText(env.name)
                self.current_env = env
    
    def on_api_selected(self, item: QListWidgetItem):
        """选择接口"""
        api_id = item.data(Qt.UserRole)
        api = self.api_manager.get_api(api_id)
        if api:
            self.current_api = api
            self.load_api(api)
    
    def load_api(self, api: HTTPApi):
        """加载接口到编辑器"""
        self.api_name_edit.setText(api.name)
        self.method_combo.setCurrentText(api.method)
        self.base_url_edit.setText(api.base_url)
        self.path_edit.setText(api.path)
        self.headers_edit.setText(json.dumps(api.headers, indent=2, ensure_ascii=False))
        self.params_edit.setText(json.dumps(api.params, indent=2, ensure_ascii=False))
        self.body_edit.setText(api.body)
    
    def on_env_changed(self, env_name: str):
        """环境切换"""
        env_id = self.env_combo.currentData()
        if env_id:
            self.current_env = self.env_manager.get_environment(env_id)
    
    def add_api(self):
        """新建接口"""
        api = self.api_manager.create_api("新接口", "GET", "/")
        self.current_api = api
        self.load_api(api)
        self.refresh_api_list()
    
    def delete_api(self):
        """删除接口"""
        selected = self.api_list.currentItem()
        if not selected:
            return
        api_id = selected.data(Qt.UserRole)
        self.api_manager.delete_api(api_id)
        self.refresh_api_list()
        self.current_api = None
    
    def save_api(self):
        """保存接口"""
        name = self.api_name_edit.text()
        if not name:
            return
        
        base_url = self.base_url_edit.text()
        path = self.path_edit.text()
        method = self.method_combo.currentText()
        
        headers = {}
        try:
            if self.headers_edit.toPlainText().strip():
                headers = json.loads(self.headers_edit.toPlainText())
        except:
            pass
        
        params = {}
        try:
            if self.params_edit.toPlainText().strip():
                params = json.loads(self.params_edit.toPlainText())
        except:
            pass
        
        body = self.body_edit.toPlainText()
        
        if self.current_api:
            api = HTTPApi(self.current_api.api_id, name, method, path,
                         base_url, headers, params, body)
        else:
            api = self.api_manager.create_api(name, method, path, base_url,
                                             headers, params, body)
        
        self.api_manager.save_api(api)
        self.current_api = api
        self.refresh_api_list()
    
    def send_request(self):
        """发送HTTP请求"""
        base_url = self.base_url_edit.text()
        if not base_url:
            self.status_label.setText("错误: 基础URL不能为空")
            return
        
        method = self.method_combo.currentText()
        path = self.path_edit.text()
        
        headers = {}
        try:
            if self.headers_edit.toPlainText().strip():
                headers = json.loads(self.headers_edit.toPlainText())
        except:
            self.status_label.setText("错误: 请求头格式错误")
            return
        
        params = {}
        try:
            if self.params_edit.toPlainText().strip():
                params = json.loads(self.params_edit.toPlainText())
        except:
            pass
        
        body_text = self.body_edit.toPlainText().strip()
        data = None
        json_data = None
        if body_text:
            try:
                json_data = json.loads(body_text)
            except:
                data = body_text
        
        # 替换环境变量
        if self.current_env:
            base_url = self.current_env.replace_variables(base_url)
            path = self.current_env.replace_variables(path)
            for key in headers:
                headers[key] = self.current_env.replace_variables(str(headers[key]))
            if data:
                data = self.current_env.replace_variables(data)
        
        # 处理查询参数
        if params:
            param_str = "&".join([f"{k}={v}" for k, v in params.items()])
            if "?" in path:
                path += f"&{param_str}"
            else:
                path += f"?{param_str}"
        
        self.send_btn.setEnabled(False)
        self.status_label.setText("请求中...")
        
        self.test_worker = HTTPTestWorker(
            base_url, method, path, headers, data, json_data
        )
        self.test_worker.finished.connect(self.on_test_finished)
        self.test_worker.start()
    
    def on_test_finished(self, success: bool, error: str, response: str,
                        status_code: int, duration: int):
        """测试完成回调"""
        self.send_btn.setEnabled(True)
        
        if success:
            self.response_edit.setText(response)
            self.status_label.setText(
                f"成功 | 状态码: {status_code} | 耗时: {duration}ms"
            )
        else:
            self.response_edit.setText("")
            self.status_label.setText(f"失败: {error} | 耗时: {duration}ms")
        
        self.test_worker = None
    
    def add_environment(self):
        """新建环境"""
        from PySide6.QtWidgets import QDialog, QFormLayout, QDialogButtonBox
        dialog = QDialog(self)
        dialog.setWindowTitle("新建环境")
        layout = QFormLayout()
        
        name_edit = QLineEdit()
        layout.addRow("环境名称:", name_edit)
        
        vars_edit = QTextEdit()
        vars_edit.setPlaceholderText('{"base_url": "http://api.example.com", "token": "xxx"}')
        vars_edit.setMaximumHeight(100)
        layout.addRow("环境变量(JSON):", vars_edit)
        
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        layout.addRow(buttons)
        
        dialog.setLayout(layout)
        
        if dialog.exec() == QDialog.Accepted:
            name = name_edit.text()
            if not name:
                return
            try:
                variables = json.loads(vars_edit.toPlainText()) if vars_edit.toPlainText() else {}
            except:
                return
            self.env_manager.create_environment(name, variables)
            self.refresh_env_list()
