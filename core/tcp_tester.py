"""
TCP Socket 测试模块
"""
import socket
import time
from typing import Optional, Tuple
from .device_manager import Device


class TCPTester:
    """TCP Socket 测试器"""
    
    def __init__(self, timeout: int = 5):
        self.timeout = timeout
    
    def test(self, device: Device, data: bytes = b"", 
            receive: bool = True) -> Tuple[bool, str, Optional[bytes], int]:
        """
        执行TCP测试
        
        返回: (成功标志, 错误信息, 响应数据, 耗时毫秒)
        """
        if not device.port:
            return False, "端口未设置", None, 0
        
        start_time = time.time()
        sock = None
        
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(self.timeout)
            sock.connect((device.host, device.port))
            
            if data:
                sock.sendall(data)
            
            response = None
            if receive:
                response = sock.recv(4096)
            
            duration_ms = int((time.time() - start_time) * 1000)
            return True, "", response, duration_ms
            
        except socket.timeout:
            duration_ms = int((time.time() - start_time) * 1000)
            return False, "连接超时", None, duration_ms
        except ConnectionRefusedError:
            duration_ms = int((time.time() - start_time) * 1000)
            return False, "连接被拒绝", None, duration_ms
        except Exception as e:
            duration_ms = int((time.time() - start_time) * 1000)
            return False, str(e), None, duration_ms
        finally:
            if sock:
                sock.close()
    
    def send_receive(self, device: Device, data: bytes) -> Tuple[bool, str, Optional[bytes], int]:
        """发送并接收数据"""
        return self.test(device, data, receive=True)
    
    def send_only(self, device: Device, data: bytes) -> Tuple[bool, str, Optional[bytes], int]:
        """仅发送数据"""
        return self.test(device, data, receive=False)
