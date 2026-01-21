"""
TCP长连接管理模块
"""
import socket
import threading
import time
from typing import Optional, Callable, Tuple
from .device_manager import Device


class TCPConnection:
    """TCP长连接类"""
    
    def __init__(self, device: Device, timeout: int = 5):
        self.device = device
        self.timeout = timeout
        self.sock: Optional[socket.socket] = None
        self.is_connected = False
        self.receive_thread: Optional[threading.Thread] = None
        self.receive_callback: Optional[Callable[[bytes], None]] = None
        self.error_callback: Optional[Callable[[str], None]] = None
        self._stop_receiving = False
        self._lock = threading.Lock()
    
    def connect(self) -> Tuple[bool, str]:
        """
        建立TCP连接
        
        返回: (成功标志, 错误信息)
        """
        if self.is_connected:
            return True, "已连接"
        
        if not self.device.port:
            return False, "端口未设置"
        
        try:
            self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.sock.settimeout(self.timeout)
            self.sock.connect((self.device.host, self.device.port))
            self.sock.settimeout(None)  # 长连接不需要超时
            self.is_connected = True
            self._stop_receiving = False
            
            # 启动接收线程
            self.receive_thread = threading.Thread(target=self._receive_loop, daemon=True)
            self.receive_thread.start()
            
            return True, ""
        except socket.timeout:
            return False, "连接超时"
        except ConnectionRefusedError:
            return False, "连接被拒绝"
        except Exception as e:
            return False, str(e)
    
    def disconnect(self):
        """断开连接"""
        self._stop_receiving = True
        
        with self._lock:
            if self.sock:
                try:
                    self.sock.close()
                except:
                    pass
                self.sock = None
            self.is_connected = False
        
        if self.receive_thread and self.receive_thread.is_alive():
            self.receive_thread.join(timeout=1)
    
    def send(self, data: bytes) -> Tuple[bool, str]:
        """
        发送数据（长连接状态下）
        
        返回: (成功标志, 错误信息)
        """
        if not self.is_connected or not self.sock:
            return False, "未连接"
        
        try:
            with self._lock:
                if not self.sock:
                    return False, "连接已断开"
                self.sock.sendall(data)
            return True, ""
        except Exception as e:
            self.is_connected = False
            return False, str(e)
    
    def _receive_loop(self):
        """接收数据循环（后台线程）"""
        buffer_size = 4096
        
        while not self._stop_receiving and self.is_connected:
            try:
                # 检查socket是否存在
                sock = None
                with self._lock:
                    if not self.sock:
                        break
                    sock = self.sock
                
                # 在锁外进行socket操作，避免阻塞
                if sock:
                    sock.settimeout(0.5)
                    try:
                        data = sock.recv(buffer_size)
                        if not data:
                            # 连接已关闭
                            self.is_connected = False
                            if self.error_callback:
                                self.error_callback("连接已关闭")
                            break
                        
                        # 调用回调处理接收到的数据
                        print(f"[DEBUG] Received {len(data)} bytes, callback: {self.receive_callback is not None}")
                        if self.receive_callback and data:
                            try:
                                print(f"[DEBUG] Calling receive_callback with {len(data)} bytes")
                                self.receive_callback(data)
                                print("[DEBUG] receive_callback completed")
                            except Exception as e:
                                # 回调执行出错，记录但不中断接收循环
                                print(f"[DEBUG] Callback error: {str(e)}")
                                if self.error_callback:
                                    self.error_callback(f"回调执行错误: {str(e)}")
                        else:
                            print(f"[DEBUG] No callback or empty data. callback={self.receive_callback is not None}, data_len={len(data) if data else 0}")
                    except socket.timeout:
                        # 超时是正常的，继续循环
                        continue
                    except Exception as e:
                        self.is_connected = False
                        if self.error_callback:
                            self.error_callback(f"接收错误: {str(e)}")
                        break
                else:
                    break
            except Exception as e:
                self.is_connected = False
                if self.error_callback:
                    self.error_callback(f"接收错误: {str(e)}")
                break
    
    def set_receive_callback(self, callback: Callable[[bytes], None]):
        """设置接收数据回调"""
        self.receive_callback = callback
    
    def set_error_callback(self, callback: Callable[[str], None]):
        """设置错误回调"""
        self.error_callback = callback


class TCPConnectionManager:
    """TCP连接管理器（单例模式，管理所有设备的连接）"""
    
    _instance = None
    _lock = threading.Lock()
    
    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance.connections: dict[str, TCPConnection] = {}
        return cls._instance
    
    def get_connection(self, device: Device) -> TCPConnection:
        """获取或创建连接"""
        if device.device_id not in self.connections:
            self.connections[device.device_id] = TCPConnection(device)
        return self.connections[device.device_id]
    
    def remove_connection(self, device_id: str):
        """移除连接"""
        if device_id in self.connections:
            conn = self.connections[device_id]
            conn.disconnect()
            del self.connections[device_id]
    
    def close_all(self):
        """关闭所有连接"""
        for conn in self.connections.values():
            conn.disconnect()
        self.connections.clear()
