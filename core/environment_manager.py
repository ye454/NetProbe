"""
环境管理模块 - 类似Apifox的环境变量管理
"""
import uuid
import json
from typing import List, Dict, Optional
from .database import Database


class Environment:
    """环境类"""
    
    def __init__(self, env_id: str, name: str, variables: Dict = None, is_default: bool = False):
        self.env_id = env_id
        self.name = name
        self.variables = variables or {}
        self.is_default = is_default
    
    def get_variable(self, key: str) -> Optional[str]:
        """获取环境变量值"""
        return self.variables.get(key)
    
    def set_variable(self, key: str, value: str):
        """设置环境变量"""
        self.variables[key] = value
    
    def replace_variables(self, text: str) -> str:
        """替换文本中的环境变量 {{key}}"""
        result = text
        for key, value in self.variables.items():
            result = result.replace(f"{{{{{key}}}}}", str(value))
        return result


class EnvironmentManager:
    """环境管理器"""
    
    def __init__(self, database: Database):
        self.database = database
        self._load_environments()
    
    def _load_environments(self):
        """从数据库加载环境"""
        pass
    
    def create_environment(self, name: str, variables: Dict = None, 
                          is_default: bool = False) -> Environment:
        """创建新环境"""
        env_id = str(uuid.uuid4())
        env = Environment(env_id, name, variables or {}, is_default)
        self.save_environment(env)
        return env
    
    def save_environment(self, env: Environment):
        """保存环境"""
        variables_json = json.dumps(env.variables, ensure_ascii=False)
        self.database.save_environment(
            env.env_id, env.name, variables_json, 1 if env.is_default else 0
        )
    
    def get_environment(self, env_id: str) -> Optional[Environment]:
        """获取环境"""
        envs = self.get_all_environments()
        for env in envs:
            if env.env_id == env_id:
                return env
        return None
    
    def get_all_environments(self) -> List[Environment]:
        """获取所有环境"""
        envs_data = self.database.get_environments()
        environments = []
        for data in envs_data:
            variables = {}
            try:
                if data["variables"]:
                    variables = json.loads(data["variables"])
            except:
                pass
            
            env = Environment(
                data["id"], data["name"], variables,
                bool(data.get("is_default", 0))
            )
            environments.append(env)
        return environments
    
    def get_default_environment(self) -> Optional[Environment]:
        """获取默认环境"""
        data = self.database.get_default_environment()
        if not data:
            return None
        
        variables = {}
        try:
            if data["variables"]:
                variables = json.loads(data["variables"])
        except:
            pass
        
        return Environment(
            data["id"], data["name"], variables,
            bool(data.get("is_default", 0))
        )
    
    def delete_environment(self, env_id: str):
        """删除环境"""
        self.database.delete_environment(env_id)
