"""系统管理路由接口定义"""

from abc import ABC, abstractmethod
from typing import Union, Tuple, Dict
from flask import Response


class SystemManagementRouteInterface(ABC):
    """系统管理路由接口"""
    
    @abstractmethod
    def get_system_info(self) -> Union[Response, Tuple[Dict, int]]:
        """获取系统信息"""
        pass