"""
Socket服务端核心模块
"""
import socket
import threading
import time
from typing import Optional, Callable, Dict
from datetime import datetime


class ClientConnection:
    """客户端连接类"""
    
    def __init__(self, sock: socket.socket, addr: tuple, client_id: str):
        self.sock = sock
        self.addr = addr
        self.client_id = client_id
        self.is_connected = True
        self.receive_thread: Optional[threading.Thread] = None
        self._stop_receiving = False
    
    def start_receive(self, callback: Callable[[str, bytes], None]):
        """启动接收线程"""
        self._stop_receiving = False
        self.receive_thread = threading.Thread(
            target=self._receive_loop,
            args=(callback,),
            daemon=True
        )
        self.receive_thread.start()
    
    def _receive_loop(self, callback: Callable[[str, bytes], None]):
        """接收数据循环"""
        buffer_size = 4096
        while not self._stop_receiving and self.is_connected:
            try:
                self.sock.settimeout(0.5)
                data = self.sock.recv(buffer_size)
                if not data:
                    self.is_connected = False
                    callback(self.client_id, None)
                    break
                callback(self.client_id, data)
            except socket.timeout:
                continue
            except Exception:
                self.is_connected = False
                callback(self.client_id, None)
                break
    
    def send(self, data: bytes) -> bool:
        """发送数据"""
        if not self.is_connected or not self.sock:
            return False
        try:
            self.sock.sendall(data)
            return True
        except Exception:
            self.is_connected = False
            return False
    
    def close(self):
        """关闭连接"""
        self._stop_receiving = True
        self.is_connected = False
        if self.sock:
            try:
                self.sock.close()
            except:
                pass
        if self.receive_thread and self.receive_thread.is_alive():
            if threading.current_thread() != self.receive_thread:
                self.receive_thread.join(timeout=1)


class SocketServer:
    """Socket服务端类"""
    
    def __init__(self, port: int = 8888):
        self.port = port
        self.server_sock: Optional[socket.socket] = None
        self.is_running = False
        self.accept_thread: Optional[threading.Thread] = None
        self.clients: Dict[str, ClientConnection] = {}
        self._lock = threading.Lock()
        self._client_counter = 0
        
        self.on_client_connected: Optional[Callable[[str, tuple], None]] = None
        self.on_client_disconnected: Optional[Callable[[str], None]] = None
        self.on_message_received: Optional[Callable[[str, bytes], None]] = None
        self.on_log: Optional[Callable[[str], None]] = None
    
    def start(self) -> tuple[bool, str]:
        """启动服务端"""
        if self.is_running:
            return False, "服务已运行"
        
        try:
            self.server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.server_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.server_sock.bind(('0.0.0.0', self.port))
            self.server_sock.listen(5)
            self.server_sock.settimeout(0.5)
            self.is_running = True
            
            self.accept_thread = threading.Thread(target=self._accept_loop, daemon=True)
            self.accept_thread.start()
            
            self._log(f"服务端启动成功，监听端口: {self.port}")
            return True, ""
        except OSError as e:
            if e.errno == 10048:
                return False, f"端口 {self.port} 已被占用"
            if e.errno == 10013:
                return False, f"端口 {self.port} 无法监听（错误 10013），可能被系统或安全软件阻止，请检查防火墙或更换端口"
            return False, str(e)
        except Exception as e:
            return False, str(e)
    
    def stop(self):
        """停止服务端"""
        if not self.is_running:
            return
        
        self.is_running = False
        
        with self._lock:
            for client in list(self.clients.values()):
                client.close()
            self.clients.clear()
        
        if self.server_sock:
            try:
                self.server_sock.close()
            except:
                pass
            self.server_sock = None
        
        if self.accept_thread and self.accept_thread.is_alive():
            self.accept_thread.join(timeout=1)
        
        self._log("服务端已停止")
    
    def _accept_loop(self):
        """接受连接循环"""
        while self.is_running:
            try:
                if not self.server_sock:
                    break
                client_sock, addr = self.server_sock.accept()
                self._handle_new_client(client_sock, addr)
            except socket.timeout:
                continue
            except Exception as e:
                if self.is_running:
                    self._log(f"接受连接错误: {str(e)}")
                break
    
    def _handle_new_client(self, sock: socket.socket, addr: tuple):
        """处理新客户端连接"""
        with self._lock:
            self._client_counter += 1
            client_id = f"Client_{self._client_counter}"
            
            client = ClientConnection(sock, addr, client_id)
            client.start_receive(self._on_client_message)
            self.clients[client_id] = client
        
        self._log(f"客户端连接: {client_id} ({addr[0]}:{addr[1]})")
        if self.on_client_connected:
            self.on_client_connected(client_id, addr)
    
    def _on_client_message(self, client_id: str, data: Optional[bytes]):
        """处理客户端消息"""
        if data is None:
            self._handle_client_disconnect(client_id)
        else:
            self._log(f"收到 {client_id} 消息: {len(data)} 字节")
            if self.on_message_received:
                self.on_message_received(client_id, data)
    
    def _handle_client_disconnect(self, client_id: str):
        """处理客户端断开"""
        with self._lock:
            if client_id in self.clients:
                self.clients[client_id].close()
                del self.clients[client_id]
        
        self._log(f"客户端断开: {client_id}")
        if self.on_client_disconnected:
            self.on_client_disconnected(client_id)
    
    def send_to_client(self, client_id: str, data: bytes) -> bool:
        """向指定客户端发送数据"""
        with self._lock:
            if client_id not in self.clients:
                return False
            client = self.clients[client_id]
        
        success = client.send(data)
        if success:
            self._log(f"发送到 {client_id}: {len(data)} 字节")
        else:
            self._log(f"发送到 {client_id} 失败")
        return success
    
    def send_to_all(self, data: bytes) -> int:
        """向所有客户端发送数据"""
        count = 0
        with self._lock:
            clients = list(self.clients.values())
        
        for client in clients:
            if client.send(data):
                count += 1
        
        if count > 0:
            self._log(f"广播消息: {len(data)} 字节，发送给 {count} 个客户端")
        return count
    
    def get_clients(self) -> list[str]:
        """获取所有客户端ID列表"""
        with self._lock:
            return list(self.clients.keys())
    
    def disconnect_client(self, client_id: str):
        """断开指定客户端"""
        with self._lock:
            if client_id in self.clients:
                self.clients[client_id].close()
                del self.clients[client_id]
        self._log(f"主动断开客户端: {client_id}")
    
    def _log(self, message: str):
        """记录日志"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        log_message = f"[{timestamp}] {message}"
        if self.on_log:
            self.on_log(log_message)
