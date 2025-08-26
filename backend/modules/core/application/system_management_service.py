"""系统管理应用服务实现"""

from typing import Union, Tuple, Dict
from flask import Response
from modules.core.interfaces.system_management.system_interface import SystemManagementRouteInterface
from modules.models.manager import ModelManager
import psutil
import platform
import datetime
import os


class SystemManagementApplicationService(SystemManagementRouteInterface):
    """系统管理应用服务"""
    
    def __init__(self, model_manager: ModelManager):
        self.model_manager = model_manager
    
    def get_system_info(self) -> Union[Response, Tuple[Dict, int]]:
        """获取系统信息"""
        try:
            # 获取CPU信息
            cpu_percent = psutil.cpu_percent(interval=1)
            cpu_count = psutil.cpu_count(logical=True)

            # 获取内存信息
            memory_info = psutil.virtual_memory()
            memory_total = round(memory_info.total / (1024**3), 2)  # GB
            memory_available = round(memory_info.available / (1024**3), 2) # GB
            memory_percent = memory_info.percent

            # 获取磁盘信息 (假设只关心根分区或C盘)
            if platform.system() != 'Windows':
                disk_info = psutil.disk_usage('/')
            else:
                # 在Windows上尝试获取系统盘信息
                disk_info = psutil.disk_usage('C:\\\\') if os.path.exists('C:\\\\') else psutil.disk_usage(os.getcwd())
            disk_total = round(disk_info.total / (1024**3), 2) # GB
            disk_used = round(disk_info.used / (1024**3), 2)   # GB
            disk_percent = disk_info.percent

            # 获取网络信息 (简单示例，可以根据需要扩展)
            net_io = psutil.net_io_counters()
            bytes_sent = round(net_io.bytes_sent / (1024**2), 2) # MB
            bytes_recv = round(net_io.bytes_recv / (1024**2), 2) # MB

            # 获取系统启动时间
            boot_time_timestamp = psutil.boot_time()
            boot_time = datetime.datetime.fromtimestamp(boot_time_timestamp).strftime("%Y-%m-%d %H:%M:%S")

            # 获取Python版本
            python_version = platform.python_version()

            # 获取操作系统信息
            os_system = platform.system()
            os_release = platform.release()
            os_version = platform.version()

            system_data = {
                "cpu_percent": cpu_percent,
                "cpu_count": cpu_count,
                "memory_total_gb": memory_total,
                "memory_available_gb": memory_available,
                "memory_percent": memory_percent,
                "disk_total_gb": disk_total,
                "disk_used_gb": disk_used,
                "disk_percent": disk_percent,
                "network_bytes_sent_mb": bytes_sent,
                "network_bytes_recv_mb": bytes_recv,
                "boot_time": boot_time,
                "python_version": python_version,
                "os_system": os_system,
                "os_release": os_release,
                "os_version": os_version,
            }
            return system_data, 200
        except Exception as e:
            error_msg = f"获取系统信息失败: {str(e)}"
            return {"error": error_msg}, 500