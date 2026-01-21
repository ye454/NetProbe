"""
设备管理模块 - 多设备隔离管理
"""
import uuid
from typing import Dict, List, Optional
from .database import Database


class Device:
    """设备类，封装设备信息和状态"""
    
    def __init__(self, device_id: str, name: str, host: str, 
                 port: int = None, protocol: str = "TCP"):
        self.device_id = device_id
        self.name = name
        self.host = host
        self.port = port
        self.protocol = protocol
        self.is_connected = False
        self.last_test_time = None
    
    def to_dict(self) -> Dict:
        """转换为字典"""
        return {
            "device_id": self.device_id,
            "name": self.name,
            "host": self.host,
            "port": self.port,
            "protocol": self.protocol,
            "is_connected": self.is_connected
        }


class DeviceManager:
    """设备管理器，负责多设备的创建、管理和隔离"""
    
    def __init__(self, database: Database):
        self.database = database
        self.devices: Dict[str, Device] = {}
        self._load_devices()
    
    def _load_devices(self):
        """从数据库加载设备"""
        device_list = self.database.get_devices()
        for dev_data in device_list:
            device = Device(
                device_id=dev_data["id"],
                name=dev_data["name"],
                host=dev_data["host"],
                port=dev_data["port"],
                protocol=dev_data["protocol"]
            )
            self.devices[device.device_id] = device
    
    def create_device(self, name: str, host: str, port: int = None, 
                     protocol: str = "TCP") -> Device:
        """创建新设备"""
        device_id = str(uuid.uuid4())
        device = Device(device_id, name, host, port, protocol)
        self.devices[device_id] = device
        self.database.save_device(device_id, name, host, port, protocol)
        return device
    
    def get_device(self, device_id: str) -> Optional[Device]:
        """获取设备"""
        return self.devices.get(device_id)
    
    def get_all_devices(self) -> List[Device]:
        """获取所有设备"""
        return list(self.devices.values())
    
    def update_device(self, device_id: str, name: str = None, 
                     host: str = None, port: int = None, 
                     protocol: str = None):
        """更新设备信息"""
        device = self.devices.get(device_id)
        if not device:
            return
        
        if name is not None:
            device.name = name
        if host is not None:
            device.host = host
        if port is not None:
            device.port = port
        if protocol is not None:
            device.protocol = protocol
        
        self.database.save_device(
            device_id, device.name, device.host, 
            device.port, device.protocol
        )
    
    def delete_device(self, device_id: str):
        """删除设备"""
        if device_id in self.devices:
            del self.devices[device_id]
            self.database.delete_device(device_id)
    
    def set_device_connected(self, device_id: str, connected: bool):
        """设置设备连接状态"""
        device = self.devices.get(device_id)
        if device:
            device.is_connected = connected
