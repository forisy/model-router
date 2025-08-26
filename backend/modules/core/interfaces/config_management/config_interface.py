"""配置管理路由接口定义"""

from abc import ABC, abstractmethod
from typing import Dict, Any, Union, Tuple
from flask import Response


class ConfigManagementRouteInterface(ABC):
    """配置管理路由接口"""
    
    @abstractmethod
    def reload_config(self) -> Union[Response, Tuple[Dict, int]]:
        """重新加载配置"""
        pass
    
    @abstractmethod
    def sync_models(self) -> Union[Response, Tuple[Dict, int]]:
        """同步模型"""
        pass
    
    @abstractmethod
    def get_providers(self) -> Union[Response, Tuple[Dict, int]]:
        """获取提供商列表"""
        pass
    
    @abstractmethod
    def add_provider(self, provider_data: Dict[str, Any]) -> Union[Response, Tuple[Dict, int]]:
        """添加提供商"""
        pass
    
    @abstractmethod
    def update_provider(self, provider_id: str, provider_data: Dict[str, Any]) -> Union[Response, Tuple[Dict, int]]:
        """更新提供商"""
        pass
    
    @abstractmethod
    def delete_provider(self, provider_id: str) -> Union[Response, Tuple[Dict, int]]:
        """删除提供商"""
        pass