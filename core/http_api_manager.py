"""
HTTP接口管理模块 - 类似Apifox的接口管理
"""
import uuid
import json
from typing import List, Dict, Optional
from .database import Database


class HTTPApi:
    """HTTP接口类"""
    
    def __init__(self, api_id: str, name: str, method: str, path: str,
                 base_url: str = "", headers: Dict = None, params: Dict = None,
                 body: str = "", description: str = ""):
        self.api_id = api_id
        self.name = name
        self.method = method
        self.path = path
        self.base_url = base_url
        self.headers = headers or {}
        self.params = params or {}
        self.body = body
        self.description = description
    
    def to_dict(self) -> Dict:
        """转换为字典"""
        return {
            "id": self.api_id,
            "name": self.name,
            "method": self.method,
            "path": self.path,
            "base_url": self.base_url,
            "headers": json.dumps(self.headers, ensure_ascii=False),
            "params": json.dumps(self.params, ensure_ascii=False),
            "body": self.body,
            "description": self.description
        }


class HTTPApiManager:
    """HTTP接口管理器"""
    
    def __init__(self, database: Database):
        self.database = database
    
    def create_api(self, name: str, method: str, path: str, base_url: str = "",
                   headers: Dict = None, params: Dict = None, body: str = "",
                   description: str = "") -> HTTPApi:
        """创建新接口"""
        api_id = str(uuid.uuid4())
        api = HTTPApi(api_id, name, method, path, base_url, headers, params, body, description)
        self.save_api(api)
        return api
    
    def save_api(self, api: HTTPApi):
        """保存接口"""
        self.database.save_http_api(
            api.api_id, api.name, api.method, api.path,
            api.base_url, json.dumps(api.headers, ensure_ascii=False),
            json.dumps(api.params, ensure_ascii=False),
            api.body, api.description
        )
    
    def get_api(self, api_id: str) -> Optional[HTTPApi]:
        """获取接口"""
        data = self.database.get_http_api(api_id)
        if not data:
            return None
        
        headers = {}
        params = {}
        try:
            if data["headers"]:
                headers = json.loads(data["headers"])
        except:
            pass
        try:
            if data["params"]:
                params = json.loads(data["params"])
        except:
            pass
        
        return HTTPApi(
            data["id"], data["name"], data["method"], data["path"],
            data.get("base_url", ""), headers, params,
            data.get("body", ""), data.get("description", "")
        )
    
    def get_all_apis(self) -> List[HTTPApi]:
        """获取所有接口"""
        apis_data = self.database.get_http_apis()
        apis = []
        for data in apis_data:
            headers = {}
            params = {}
            try:
                if data["headers"]:
                    headers = json.loads(data["headers"])
            except:
                pass
            try:
                if data["params"]:
                    params = json.loads(data["params"])
            except:
                pass
            
            api = HTTPApi(
                data["id"], data["name"], data["method"], data["path"],
                data.get("base_url", ""), headers, params,
                data.get("body", ""), data.get("description", "")
            )
            apis.append(api)
        return apis
    
    def delete_api(self, api_id: str):
        """删除接口"""
        self.database.delete_http_api(api_id)
