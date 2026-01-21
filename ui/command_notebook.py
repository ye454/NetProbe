"""
命令库组件 - 支持文件夹模式和命令管理
"""
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QTreeWidget,
                               QTreeWidgetItem, QPushButton, QLabel, QMenu,
                               QInputDialog, QMessageBox, QLineEdit, QTextEdit,
                               QDialog, QDialogButtonBox, QFormLayout,
                               QAbstractItemView, QSpinBox, QSlider, QFileDialog,
                               QStyledItemDelegate, QStyleOptionViewItem, QStyle)
from PySide6.QtCore import Qt, Signal, QSize
from PySide6.QtGui import QFont, QDropEvent, QPainter, QColor, QFontMetrics
from typing import Optional, Dict
import json
import os


class CommandTreeDelegate(QStyledItemDelegate):
    """命令树形项委托，支持两行显示（名称和内容）"""
    
    def __init__(self, parent=None, commands=None, font_size=9):
        super().__init__(parent)
        self.commands = commands or {}
        self.font_size = font_size
    
    def paint(self, painter: QPainter, option: QStyleOptionViewItem, index):
        """绘制项"""
        # 获取QTreeWidget
        tree_widget = self.parent()
        if not tree_widget:
            super().paint(painter, option, index)
            return
        
        # 获取项
        item = tree_widget.itemFromIndex(index)
        if not item:
            super().paint(painter, option, index)
            return
        
        item_id = item.data(0, Qt.UserRole)
        if not item_id:
            super().paint(painter, option, index)
            return
        
        # 从commands字典获取命令
        cmd = None
        if self.commands and item_id:
            cmd = self.commands.get(item_id)
        
        # 如果是文件夹或未找到命令，使用默认绘制
        if not cmd:
            super().paint(painter, option, index)
            return
        
        if cmd.is_folder:
            super().paint(painter, option, index)
            return
        
        # 获取绘制区域
        rect = option.rect
        padding = 4
        
        # 绘制背景和选中状态
        if option.state & QStyle.State_Selected:
            painter.fillRect(rect, option.palette.highlight())
            painter.setPen(option.palette.highlightedText().color())
        else:
            painter.fillRect(rect, option.palette.base())
            painter.setPen(option.palette.text().color())
        
        # 第一行：命令名称
        name_font = QFont("Consolas", self.font_size)
        painter.setFont(name_font)
        name_y = rect.top() + padding
        name_rect = rect.adjusted(padding, padding, -padding, 0)
        
        prefix = "[置顶] " if cmd.is_pinned else ""
        name_text = f"{prefix}[命令] {cmd.name}"
        painter.drawText(name_rect, Qt.AlignLeft | Qt.AlignTop, name_text)
        
        # 第二行：命令内容（灰色小两号字）
        # 检查内容是否存在
        content_text = ""
        if hasattr(cmd, 'content'):
            content_text = cmd.content if cmd.content else ""
        else:
            # 如果没有content属性，尝试直接访问
            try:
                content_text = getattr(cmd, 'content', '')
            except:
                content_text = ""
        
        # 如果有内容，绘制第二行
        if content_text and content_text.strip():
            # 计算第一行的实际高度（使用QFontMetrics获取精确高度）
            name_metrics = QFontMetrics(name_font)
            name_height = name_metrics.height()
            
            # 计算第二行的Y坐标（第一行底部 + 间距）
            content_y = name_y + name_height + 3  # 3像素间距
            
            # 小两号字（font_size - 2）
            content_font_size = max(6, int(self.font_size - 2))
            content_font = QFont("Consolas", content_font_size)
            painter.setFont(content_font)
            
            # 计算内容区域（不减去bottom的padding，因为sizeHint已经考虑了）
            content_rect = rect.adjusted(padding, content_y, -padding, -padding)
            
            # 如果内容区域高度不足，至少保证有一个最小高度
            if content_rect.height() <= 0:
                # 重新计算，使用rect的底部作为边界
                content_rect.setTop(content_y)
                content_rect.setLeft(rect.left() + padding)
                content_rect.setRight(rect.right() - padding)
                content_rect.setBottom(rect.bottom() - padding)
                
                # 如果还是无效，说明sizeHint有问题，不绘制
                if content_rect.height() <= 0:
                    return
            
            # 确保宽度有效
            if content_rect.width() <= 0:
                return
            
            # 限制内容长度
            display_text = content_text.strip()
            if len(display_text) > 60:
                display_text = display_text[:60] + "..."
            
            # 使用深灰色显示内容（确保在白色背景下可见）
            old_pen = painter.pen()
            # 使用中等灰色（128, 128, 128）确保可见性
            painter.setPen(QColor(128, 128, 128))  # 中等灰色，更易见
            # 绘制第二行内容
            painter.drawText(content_rect, Qt.AlignLeft | Qt.AlignTop, display_text)
            painter.setPen(old_pen)
    
    def sizeHint(self, option: QStyleOptionViewItem, index):
        """返回项的大小"""
        base_size = super().sizeHint(option, index)
        
        # 获取QTreeWidget
        tree_widget = self.parent()
        if not tree_widget:
            return base_size
        
        # 获取项
        item = tree_widget.itemFromIndex(index)
        if not item:
            return base_size
        
        item_id = item.data(0, Qt.UserRole)
        if not item_id or item_id not in self.commands:
            return base_size
        
        cmd = self.commands[item_id]
        if cmd.is_folder:
            return base_size
        
        # 两行文本需要更多高度
        name_font = QFont("Consolas", self.font_size)
        name_metrics = QFontMetrics(name_font)
        name_height = name_metrics.height()
        
        # 如果有内容，计算内容高度
        content_text = cmd.content if hasattr(cmd, 'content') and cmd.content else ""
        if content_text and content_text.strip():
            content_font_size = max(6, int(self.font_size - 2))
            content_font = QFont("Consolas", content_font_size)
            content_metrics = QFontMetrics(content_font)
            content_height = content_metrics.height()
            # 第一行高度 + 上下padding(各4) + 间距(3) + 第二行高度 + 额外边距(4)
            # 总计：name_height + 4(padding-top) + 3(spacing) + content_height + 4(padding-bottom) + 1(额外边距)
            height = name_height + content_height + 12  # 4+3+4+1=12
        else:
            height = name_height + 8  # 只有一行，上下padding各4
        
        # 确保最小高度
        calculated_height = max(base_size.height(), height)
        return QSize(base_size.width(), calculated_height)


class DraggableTreeWidget(QTreeWidget):
    """支持拖拽的树形控件"""
    items_moved = Signal()  # 拖拽完成信号
    
    def dropEvent(self, event: QDropEvent):
        """重写拖拽事件"""
        super().dropEvent(event)
        # 拖拽完成后发出信号
        self.items_moved.emit()


class CommandItem:
    """命令项数据类"""
    def __init__(self, name: str, content: str, item_id: str = None, parent_id: str = None):
        self.item_id = item_id or f"item_{id(self)}"
        self.name = name
        self.content = content
        self.parent_id = parent_id
        self.is_folder = False
        self.is_pinned = False


class CommandEditDialog(QDialog):
    """命令编辑对话框"""
    
    def __init__(self, parent=None, name: str = "", content: str = "", is_folder: bool = False):
        super().__init__(parent)
        self.setWindowTitle("编辑文件夹" if is_folder else "编辑命令")
        self.setModal(True)
        self.is_folder = is_folder
        self.init_ui(name, content)
    
    def init_ui(self, name: str, content: str):
        """初始化UI"""
        layout = QFormLayout()
        
        self.name_edit = QLineEdit()
        self.name_edit.setText(name)
        layout.addRow("名称:", self.name_edit)
        
        if not self.is_folder:
            self.content_edit = QTextEdit()
            self.content_edit.setPlainText(content)
            self.content_edit.setPlaceholderText("输入要发送的内容...")
            layout.addRow("内容:", self.content_edit)
        
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addRow(buttons)
        
        self.setLayout(layout)
    
    def get_data(self):
        """获取数据"""
        name = self.name_edit.text().strip()
        if not name:
            return None
        
        if self.is_folder:
            return {"name": name, "content": ""}
        else:
            return {"name": name, "content": self.content_edit.toPlainText()}


class CommandNotebook(QWidget):
    """命令库组件"""
    
    command_selected = Signal(str)  # 发送命令内容
    
    def __init__(self, device_id: str, parent=None, font_size: int = 9):
        super().__init__(parent)
        self.device_id = device_id
        self.data_file = f"data/commands_{device_id}.json"
        self.commands: Dict[str, CommandItem] = {}
        # 字体大小（从父窗口获取）
        self.font_size = font_size
        self.init_ui()
        self.load_data()
    
    def init_ui(self):
        """初始化UI"""
        layout = QVBoxLayout()
        
        # 标题行（包含标题和导入导出按钮）
        title_layout = QHBoxLayout()
        self.title_label = QLabel("命令库")
        self.title_label.setStyleSheet("font-weight: bold; font-size: 14px;")
        # 标题字体跟随全局字体大小，但保持加粗
        title_font = QFont("Consolas", self.font_size)
        title_font.setBold(True)
        self.title_label.setFont(title_font)
        title_layout.addWidget(self.title_label)
        
        # 右侧：导入导出按钮
        title_layout.addStretch()
        self.export_btn = QPushButton("导出")
        self.export_btn.clicked.connect(self.export_commands)
        self.import_btn = QPushButton("导入")
        self.import_btn.clicked.connect(self.import_commands)
        title_layout.addWidget(self.export_btn)
        title_layout.addWidget(self.import_btn)
        
        layout.addLayout(title_layout)
        
        # 树形控件（使用自定义类以支持拖拽）
        self.tree = DraggableTreeWidget()
        self.tree.setHeaderLabel("命令列表")
        self.update_tree_font()
        self.tree.itemDoubleClicked.connect(self.on_item_double_clicked)
        self.tree.setContextMenuPolicy(Qt.CustomContextMenu)
        self.tree.customContextMenuRequested.connect(self.show_context_menu)
        # 启用拖拽排序
        self.tree.setDragDropMode(QAbstractItemView.InternalMove)
        self.tree.setDefaultDropAction(Qt.MoveAction)
        self.tree.setDragEnabled(True)
        self.tree.setAcceptDrops(True)
        self.tree.setDropIndicatorShown(True)
        # 连接拖拽完成信号
        self.tree.items_moved.connect(self.on_items_moved)
        
        # 设置自定义委托（用于两行显示，稍后在load_data后设置）
        self.delegate = None
        layout.addWidget(self.tree)
        
        # 按钮
        btn_layout = QHBoxLayout()
        self.add_folder_btn = QPushButton("新建文件夹")
        self.add_folder_btn.clicked.connect(self.add_folder)
        self.add_command_btn = QPushButton("新建命令")
        self.add_command_btn.clicked.connect(self.add_command)
        btn_layout.addWidget(self.add_folder_btn)
        btn_layout.addWidget(self.add_command_btn)
        
        layout.addLayout(btn_layout)
        
        self.setLayout(layout)
    
    def load_data(self):
        """加载数据"""
        if os.path.exists(self.data_file):
            try:
                with open(self.data_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    
                    # 加载命令数据
                    self.commands = {}
                    for item_id, item_data in data.items():
                        if item_id == 'font_size':
                            continue
                        cmd = CommandItem(
                            item_data['name'],
                            item_data.get('content', ''),
                            item_id,
                            item_data.get('parent_id')
                        )
                        cmd.is_folder = item_data.get('is_folder', False)
                        cmd.is_pinned = item_data.get('is_pinned', False)
                        self.commands[item_id] = cmd
                    # 先设置委托（在刷新树之前）
                    if self.delegate is None:
                        self.delegate = CommandTreeDelegate(self.tree, self.commands, self.font_size)
                        self.tree.setItemDelegate(self.delegate)
                    else:
                        self.delegate.commands = self.commands
                        self.delegate.font_size = self.font_size
                    
                    # 刷新树
                    self.refresh_tree()
                    
                    # 刷新后确保委托的commands引用是最新的
                    if self.delegate:
                        self.delegate.commands = self.commands
                        self.delegate.font_size = self.font_size
                        # 强制刷新显示
                        self.tree.viewport().update()
            except Exception as e:
                print(f"加载数据失败: {e}")
        else:
            # 即使没有数据文件，也要设置委托
            if self.delegate is None:
                self.delegate = CommandTreeDelegate(self.tree, self.commands, self.font_size)
                self.tree.setItemDelegate(self.delegate)
    
    def save_data(self):
        """保存数据"""
        os.makedirs(os.path.dirname(self.data_file), exist_ok=True)
        try:
            data = {}
            for item_id, cmd in self.commands.items():
                data[item_id] = {
                    'name': cmd.name,
                    'content': cmd.content,
                    'parent_id': cmd.parent_id,
                    'is_folder': cmd.is_folder,
                    'is_pinned': cmd.is_pinned
                }
            with open(self.data_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"保存数据失败: {e}")
    
    def refresh_tree(self):
        """刷新树形控件"""
        self.tree.clear()
        
        # 更新委托的commands引用（如果委托已创建）
        if hasattr(self, 'delegate') and self.delegate:
            self.delegate.commands = self.commands
            self.delegate.font_size = self.font_size
        else:
            # 如果委托不存在，创建它
            self.delegate = CommandTreeDelegate(self.tree, self.commands, self.font_size)
            self.tree.setItemDelegate(self.delegate)
        
        # 先添加置顶项
        pinned_items = [cmd for cmd in self.commands.values() if cmd.is_pinned and not cmd.is_folder]
        for cmd in sorted(pinned_items, key=lambda x: x.name):
            item = self.create_tree_item(cmd)
            self.tree.addTopLevelItem(item)
        
        # 添加文件夹和命令
        root_items = [cmd for cmd in self.commands.values() if not cmd.parent_id and not cmd.is_pinned]
        folders = [cmd for cmd in root_items if cmd.is_folder]
        commands = [cmd for cmd in root_items if not cmd.is_folder]
        
        # 添加文件夹
        for folder in sorted(folders, key=lambda x: x.name):
            folder_item = self.create_tree_item(folder)
            self.tree.addTopLevelItem(folder_item)
            
            # 添加文件夹下的命令
            children = [cmd for cmd in self.commands.values() if cmd.parent_id == folder.item_id]
            for child_cmd in sorted(children, key=lambda x: x.name):
                child_item = self.create_tree_item(child_cmd)
                folder_item.addChild(child_item)
        
        # 添加根级命令
        for cmd in sorted(commands, key=lambda x: x.name):
            item = self.create_tree_item(cmd)
            self.tree.addTopLevelItem(item)
    
    def create_tree_item(self, cmd: CommandItem) -> QTreeWidgetItem:
        """创建树形项"""
        item = QTreeWidgetItem()
        prefix = "[文件夹]" if cmd.is_folder else "[命令]"
        # 对于命令项，使用委托绘制两行，这里只设置基本文本
        if cmd.is_folder:
            item.setText(0, f"{prefix} {cmd.name}")
        else:
            # 命令项：第一行显示名称（委托会绘制两行）
            prefix_display = "[置顶] " if cmd.is_pinned else ""
            item.setText(0, f"{prefix_display}{prefix} {cmd.name}")
        item.setData(0, Qt.UserRole, cmd.item_id)
        if not cmd.is_folder:
            item.setToolTip(0, cmd.content[:100] if cmd.content else "")
        return item
    
    def on_item_double_clicked(self, item: QTreeWidgetItem, column: int):
        """双击事件"""
        item_id = item.data(0, Qt.UserRole)
        if item_id and item_id in self.commands:
            cmd = self.commands[item_id]
            if not cmd.is_folder:
                self.command_selected.emit(cmd.content)
    
    def show_context_menu(self, position):
        """显示右键菜单"""
        item = self.tree.itemAt(position)
        if not item:
            return
        
        item_id = item.data(0, Qt.UserRole)
        if not item_id or item_id not in self.commands:
            return
        
        cmd = self.commands[item_id]
        menu = QMenu(self)
        
        if not cmd.is_folder:
            send_action = menu.addAction("发送")
            send_action.triggered.connect(lambda: self.command_selected.emit(cmd.content))
            
            copy_action = menu.addAction("复制")
            copy_action.triggered.connect(lambda: self.copy_command(cmd))
            
            menu.addSeparator()
            
            pin_action = menu.addAction("取消置顶" if cmd.is_pinned else "置顶")
            pin_action.triggered.connect(lambda: self.toggle_pin(cmd))
            
            menu.addSeparator()
        
        edit_action = menu.addAction("编辑")
        edit_action.triggered.connect(lambda: self.edit_item(cmd))
        
        delete_action = menu.addAction("删除")
        delete_action.triggered.connect(lambda: self.delete_item(cmd))
        
        menu.exec_(self.tree.mapToGlobal(position))
    
    def copy_command(self, cmd: CommandItem):
        """复制命令"""
        from PySide6.QtWidgets import QApplication
        clipboard = QApplication.clipboard()
        clipboard.setText(cmd.content)
    
    def toggle_pin(self, cmd: CommandItem):
        """切换置顶状态"""
        cmd.is_pinned = not cmd.is_pinned
        self.save_data()
        self.refresh_tree()
    
    def add_folder(self):
        """添加文件夹"""
        dialog = CommandEditDialog(self, is_folder=True)
        if dialog.exec() == QDialog.Accepted:
            data = dialog.get_data()
            if data:
                cmd = CommandItem(data['name'], "", parent_id=None)
                cmd.is_folder = True
                self.commands[cmd.item_id] = cmd
                self.save_data()
                self.refresh_tree()
    
    def add_command(self, name: str = None, content: str = None, parent_id: str = None):
        """添加命令"""
        # 如果提供了名称和内容，直接添加
        if name and content is not None:
            cmd = CommandItem(name, content, parent_id=parent_id)
            self.commands[cmd.item_id] = cmd
            self.save_data()
            self.refresh_tree()
            return cmd
        
        # 否则显示对话框
        # 获取选中的文件夹
        selected = self.tree.currentItem()
        if parent_id is None:
            parent_id = None
            if selected:
                selected_id = selected.data(0, Qt.UserRole)
                if selected_id and selected_id in self.commands:
                    selected_cmd = self.commands[selected_id]
                    if selected_cmd.is_folder:
                        parent_id = selected_cmd.item_id
        
        dialog = CommandEditDialog(self, is_folder=False)
        if dialog.exec() == QDialog.Accepted:
            data = dialog.get_data()
            if data:
                cmd = CommandItem(data['name'], data['content'], parent_id=parent_id)
                self.commands[cmd.item_id] = cmd
                self.save_data()
                self.refresh_tree()
                return cmd
        return None
    
    def edit_item(self, cmd: CommandItem):
        """编辑项"""
        dialog = CommandEditDialog(self, cmd.name, cmd.content, cmd.is_folder)
        if dialog.exec() == QDialog.Accepted:
            data = dialog.get_data()
            if data:
                cmd.name = data['name']
                if not cmd.is_folder:
                    cmd.content = data['content']
                self.save_data()
                self.refresh_tree()
    
    def delete_item(self, cmd: CommandItem):
        """删除项"""
        if cmd.is_folder:
            # 检查是否有子项
            children = [c for c in self.commands.values() if c.parent_id == cmd.item_id]
            if children:
                QMessageBox.warning(self, "提示", "文件夹不为空，请先删除子项")
                return
        
        reply = QMessageBox.question(
            self, "确认", f"确定要删除'{cmd.name}'吗？",
            QMessageBox.Yes | QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            # 删除子项
            if cmd.is_folder:
                children = [c for c in self.commands.values() if c.parent_id == cmd.item_id]
                for child in children:
                    del self.commands[child.item_id]
            del self.commands[cmd.item_id]
            self.save_data()
            self.refresh_tree()
    
    def on_items_moved(self):
        """拖拽完成后更新数据"""
        # 延迟更新，确保UI已经完成移动
        from PySide6.QtCore import QTimer
        QTimer.singleShot(0, self.update_order_from_tree)
    
    def update_order_from_tree(self):
        """根据树结构更新命令的顺序和父级关系"""
        # 遍历树结构，更新命令的parent_id
        root = self.tree.invisibleRootItem()
        
        # 更新根级项
        for i in range(root.childCount()):
            item = root.child(i)
            item_id = item.data(0, Qt.UserRole)
            if item_id and item_id in self.commands:
                cmd = self.commands[item_id]
                # 置顶项保持置顶状态，不改变父级
                if not cmd.is_pinned:
                    # 更新父级关系为None（根级）
                    cmd.parent_id = None
                
                # 处理子项（无论是否置顶，都处理子项）
                self.update_children_parent(item, item_id if not cmd.is_pinned else None)
        
        # 保存数据
        self.save_data()
    
    def update_children_parent(self, parent_item: QTreeWidgetItem, parent_id: str):
        """递归更新子项的父级关系"""
        for i in range(parent_item.childCount()):
            child_item = parent_item.child(i)
            child_id = child_item.data(0, Qt.UserRole)
            if child_id and child_id in self.commands:
                cmd = self.commands[child_id]
                # 更新父级关系
                cmd.parent_id = parent_id
                # 如果子项是文件夹，递归处理其子项
                if cmd.is_folder:
                    self.update_children_parent(child_item, child_id)
    
    def update_tree_font(self):
        """更新树形控件的字体"""
        if hasattr(self, 'tree'):
            font = QFont("Consolas", self.font_size)
            self.tree.setFont(font)
    
    def set_font_size(self, size: int):
        """设置字体大小（由主窗口调用）"""
        self.font_size = size
        self.update_tree_font()
        # 更新标题标签字体
        if hasattr(self, 'title_label'):
            title_font = QFont("Consolas", self.font_size)
            title_font.setBold(True)
            self.title_label.setFont(title_font)
        # 更新委托字体大小
        if hasattr(self, 'delegate'):
            self.delegate.font_size = size
            self.delegate.commands = self.commands
            self.tree.viewport().update()  # 刷新显示
    
    def export_commands(self):
        """导出命令库"""
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "导出命令库",
            f"commands_{self.device_id}.json",
            "JSON文件 (*.json);;所有文件 (*)"
        )
        
        if not file_path:
            return
        
        try:
            # 准备导出数据
            export_data = {
                'device_id': self.device_id,
                'commands': {}
            }
            
            for item_id, cmd in self.commands.items():
                export_data['commands'][item_id] = {
                    'name': cmd.name,
                    'content': cmd.content,
                    'parent_id': cmd.parent_id,
                    'is_folder': cmd.is_folder,
                    'is_pinned': cmd.is_pinned
                }
            
            # 保存到文件
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(export_data, f, ensure_ascii=False, indent=2)
            
            QMessageBox.information(self, "成功", f"命令库已导出到:\n{file_path}")
        except Exception as e:
            QMessageBox.critical(self, "导出失败", f"导出命令库时发生错误:\n{str(e)}")
    
    def import_commands(self):
        """导入命令库"""
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "导入命令库",
            "",
            "JSON文件 (*.json);;所有文件 (*)"
        )
        
        if not file_path:
            return
        
        try:
            # 读取文件
            with open(file_path, 'r', encoding='utf-8') as f:
                import_data = json.load(f)
            
            # 确认导入
            reply = QMessageBox.question(
                self,
                "确认导入",
                "导入命令库将覆盖当前命令库，是否继续？",
                QMessageBox.Yes | QMessageBox.No
            )
            
            if reply != QMessageBox.Yes:
                return
            
            # 导入命令数据
            if 'commands' in import_data:
                commands_data = import_data['commands']
            else:
                # 兼容旧格式（直接是命令字典）
                commands_data = {k: v for k, v in import_data.items() 
                               if k not in ['device_id']}
            
            # 清空当前命令
            self.commands = {}
            
            # 加载新命令
            for item_id, item_data in commands_data.items():
                cmd = CommandItem(
                    item_data['name'],
                    item_data.get('content', ''),
                    item_id,
                    item_data.get('parent_id')
                )
                cmd.is_folder = item_data.get('is_folder', False)
                cmd.is_pinned = item_data.get('is_pinned', False)
                self.commands[item_id] = cmd
            
            # 保存并刷新
            self.save_data()
            self.refresh_tree()
            
            QMessageBox.information(self, "成功", f"已成功导入 {len(self.commands)} 个命令")
        except json.JSONDecodeError as e:
            QMessageBox.critical(self, "导入失败", f"JSON文件格式错误:\n{str(e)}")
        except Exception as e:
            QMessageBox.critical(self, "导入失败", f"导入命令库时发生错误:\n{str(e)}")
