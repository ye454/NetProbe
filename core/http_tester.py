"""
HTTP 测试模块
"""
import time
import requests
from typing import Optional, Tuple, Dict
from .device_manager import Device


class HTTPTester:
    """HTTP 测试器"""
    
    def __init__(self, timeout: int = 10):
        self.timeout = timeout
    
    def test(self, device: Device, method: str = "GET", 
            path: str = "/", headers: Dict[str, str] = None,
            data: str = None, json_data: Dict = None) -> Tuple[bool, str, Optional[str], int, int]:
        """
        执行HTTP测试
        
        返回: (成功标志, 错误信息, 响应文本, 状态码, 耗时毫秒)
        """
        if device.protocol.upper() not in ["HTTP", "HTTPS"]:
            return False, "设备协议不是HTTP/HTTPS", None, 0, 0
        
        url = f"{device.protocol.lower()}://{device.host}"
        if device.port and device.port not in [80, 443]:
            url += f":{device.port}"
        url += path
        
        start_time = time.time()
        
        try:
            method = method.upper()
            request_kwargs = {
                "timeout": self.timeout,
                "headers": headers or {}
            }
            
            if json_data:
                request_kwargs["json"] = json_data
            elif data:
                request_kwargs["data"] = data
            
            response = requests.request(method, url, **request_kwargs)
            duration_ms = int((time.time() - start_time) * 1000)
            
            return True, "", response.text, response.status_code, duration_ms
            
        except requests.exceptions.Timeout:
            duration_ms = int((time.time() - start_time) * 1000)
            return False, "请求超时", None, 0, duration_ms
        except requests.exceptions.ConnectionError as e:
            duration_ms = int((time.time() - start_time) * 1000)
            return False, f"连接错误: {str(e)}", None, 0, duration_ms
        except Exception as e:
            duration_ms = int((time.time() - start_time) * 1000)
            return False, str(e), None, 0, duration_ms
