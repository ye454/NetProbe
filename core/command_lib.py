"""
指令库管理模块
"""
from typing import List, Dict, Optional
from .database import Database


class CommandLibrary:
    """指令库管理类"""
    
    def __init__(self, database: Database):
        self.database = database
    
    def save_command(self, name: str, test_type: str, content: str, 
                    description: str = "") -> int:
        """保存指令"""
        return self.database.save_command(name, test_type, content, description)
    
    def get_commands(self, test_type: str = None) -> List[Dict]:
        """获取指令列表"""
        return self.database.get_commands(test_type)
    
    def delete_command(self, command_id: int):
        """删除指令"""
        self.database.delete_command(command_id)
    
    def get_command_by_name(self, name: str) -> Optional[Dict]:
        """根据名称获取指令"""
        commands = self.database.get_commands()
        for cmd in commands:
            if cmd["name"] == name:
                return cmd
        return None
