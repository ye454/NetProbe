"""
数据库模块 - SQLite 历史记录和指令库管理
"""
import sqlite3
import os
from datetime import datetime
from typing import List, Dict, Optional, Tuple
from pathlib import Path


class Database:
    """数据库管理类，负责历史记录和指令库的存储"""
    
    def __init__(self, db_path: str = "data/netprobe.db"):
        """初始化数据库连接"""
        self.db_path = db_path
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        self._init_database()
    
    def _init_database(self):
        """初始化数据库表结构"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # 历史记录表（设备隔离）
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                device_id TEXT NOT NULL,
                test_type TEXT NOT NULL,
                request_data TEXT,
                response_data TEXT,
                status_code INTEGER,
                error_message TEXT,
                duration_ms INTEGER,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # 指令库表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS command_library (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                test_type TEXT NOT NULL,
                content TEXT NOT NULL,
                description TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # 设置表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # 设备表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS devices (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                host TEXT NOT NULL,
                port INTEGER,
                protocol TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # HTTP接口表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS http_apis (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                method TEXT NOT NULL,
                path TEXT NOT NULL,
                base_url TEXT,
                headers TEXT,
                params TEXT,
                body TEXT,
                description TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # 环境管理表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS environments (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL UNIQUE,
                variables TEXT NOT NULL,
                is_default INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        conn.commit()
        conn.close()
    
    def add_history(self, device_id: str, test_type: str, request_data: str = "",
                   response_data: str = "", status_code: int = None,
                   error_message: str = None, duration_ms: int = 0) -> int:
        """添加历史记录"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO history 
            (device_id, test_type, request_data, response_data, status_code, 
             error_message, duration_ms)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (device_id, test_type, request_data, response_data, 
              status_code, error_message, duration_ms))
        record_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return record_id
    
    def get_history(self, device_id: str = None, limit: int = 100) -> List[Dict]:
        """获取历史记录"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        if device_id:
            cursor.execute("""
                SELECT * FROM history 
                WHERE device_id = ? 
                ORDER BY created_at DESC 
                LIMIT ?
            """, (device_id, limit))
        else:
            cursor.execute("""
                SELECT * FROM history 
                ORDER BY created_at DESC 
                LIMIT ?
            """, (limit,))
        
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]
    
    def clear_history(self, device_id: str = None):
        """清空历史记录"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        if device_id:
            cursor.execute("DELETE FROM history WHERE device_id = ?", (device_id,))
        else:
            cursor.execute("DELETE FROM history")
        conn.commit()
        conn.close()
    
    def save_command(self, name: str, test_type: str, content: str, 
                    description: str = "") -> int:
        """保存指令到指令库"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("""
            INSERT OR REPLACE INTO command_library 
            (name, test_type, content, description, updated_at)
            VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)
        """, (name, test_type, content, description))
        record_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return record_id
    
    def get_commands(self, test_type: str = None) -> List[Dict]:
        """获取指令库列表"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        if test_type:
            cursor.execute("""
                SELECT * FROM command_library 
                WHERE test_type = ? 
                ORDER BY updated_at DESC
            """, (test_type,))
        else:
            cursor.execute("""
                SELECT * FROM command_library 
                ORDER BY updated_at DESC
            """)
        
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]
    
    def delete_command(self, command_id: int):
        """删除指令"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("DELETE FROM command_library WHERE id = ?", (command_id,))
        conn.commit()
        conn.close()
    
    def save_device(self, device_id: str, name: str, host: str, 
                   port: int = None, protocol: str = "TCP"):
        """保存设备信息"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("""
            INSERT OR REPLACE INTO devices 
            (id, name, host, port, protocol, updated_at)
            VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
        """, (device_id, name, host, port, protocol))
        conn.commit()
        conn.close()
    
    def get_devices(self) -> List[Dict]:
        """获取所有设备"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM devices ORDER BY updated_at DESC")
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]
    
    def delete_device(self, device_id: str):
        """删除设备（同时删除相关历史记录）"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("DELETE FROM devices WHERE id = ?", (device_id,))
        cursor.execute("DELETE FROM history WHERE device_id = ?", (device_id,))
        conn.commit()
        conn.close()
    
    def save_http_api(self, api_id: str, name: str, method: str, path: str,
                     base_url: str = "", headers: str = "", params: str = "",
                     body: str = "", description: str = "") -> str:
        """保存HTTP接口"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("""
            INSERT OR REPLACE INTO http_apis 
            (id, name, method, path, base_url, headers, params, body, description, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
        """, (api_id, name, method, path, base_url, headers, params, body, description))
        conn.commit()
        conn.close()
        return api_id
    
    def get_http_apis(self) -> List[Dict]:
        """获取所有HTTP接口"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM http_apis ORDER BY updated_at DESC")
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]
    
    def get_http_api(self, api_id: str) -> Optional[Dict]:
        """获取单个HTTP接口"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM http_apis WHERE id = ?", (api_id,))
        row = cursor.fetchone()
        conn.close()
        return dict(row) if row else None
    
    def delete_http_api(self, api_id: str):
        """删除HTTP接口"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("DELETE FROM http_apis WHERE id = ?", (api_id,))
        conn.commit()
        conn.close()
    
    def save_environment(self, env_id: str, name: str, variables: str, 
                        is_default: int = 0) -> str:
        """保存环境"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        if is_default:
            cursor.execute("UPDATE environments SET is_default = 0")
        cursor.execute("""
            INSERT OR REPLACE INTO environments 
            (id, name, variables, is_default, updated_at)
            VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)
        """, (env_id, name, variables, is_default))
        conn.commit()
        conn.close()
        return env_id
    
    def get_environments(self) -> List[Dict]:
        """获取所有环境"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM environments ORDER BY is_default DESC, updated_at DESC")
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]
    
    def get_default_environment(self) -> Optional[Dict]:
        """获取默认环境"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM environments WHERE is_default = 1 LIMIT 1")
        row = cursor.fetchone()
        conn.close()
        return dict(row) if row else None
    
    def delete_environment(self, env_id: str):
        """删除环境"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("DELETE FROM environments WHERE id = ?", (env_id,))
        conn.commit()
        conn.close()
    
    def get_setting(self, key: str) -> Optional[str]:
        """获取设置值"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT value FROM settings WHERE key = ?", (key,))
        row = cursor.fetchone()
        conn.close()
        return row[0] if row else None
    
    def set_setting(self, key: str, value: str):
        """设置设置值"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("""
            INSERT OR REPLACE INTO settings (key, value, updated_at)
            VALUES (?, ?, CURRENT_TIMESTAMP)
        """, (key, value))
        conn.commit()
        conn.close()
