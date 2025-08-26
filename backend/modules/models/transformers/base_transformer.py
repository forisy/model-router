"""转换器基类

定义了所有转换器的接口和通用功能。
"""

from typing import Dict, Any, Optional
from abc import ABC, abstractmethod
from modules.utils.global_logger import get_logger

logger = get_logger('models.transformers.base_transformer')

class BaseTransformer(ABC):
    """转换器基类"""
    
    def __init__(self, provider_name: str):
        self.provider_name = provider_name
        self.logger = get_logger(f'models.transformers.{self.__class__.__name__}')
    
    @abstractmethod
    def request_to_internal_format(self, data: Dict[str, Any], model_name: str) -> Dict[str, Any]:
        """将该风格的请求格式转换为内部标准格式
        
        Args:
            data: 该风格的请求数据
            model_name: 模型名称
            
        Returns:
            内部标准格式的请求数据
        """
        pass
    
    @abstractmethod
    def request_from_internal_format(self, data: Dict[str, Any], model_name: str) -> Dict[str, Any]:
        """将内部标准格式转换为该风格的请求格式
        
        Args:
            data: 内部标准格式的请求数据
            model_name: 模型名称
            
        Returns:
            该风格的请求数据
        """
        pass
        
    @abstractmethod
    def response_to_internal_format(self, data: Dict[str, Any], model_name: str) -> Dict[str, Any]:
        """将该风格的响应格式转换为内部标准格式
        
        Args:
            data: 该风格的响应数据
            model_name: 模型名称
            
        Returns:
            内部标准格式的响应数据
        """
        pass
    
    @abstractmethod
    def response_from_internal_format(self, data: Dict[str, Any], model_name: str) -> Dict[str, Any]:
        """将内部标准格式转换为该风格的响应格式
        
        Args:
            data: 内部标准格式的响应数据
            model_name: 模型名称
            
        Returns:
            该风格的响应数据
        """
        pass

    @abstractmethod
    def get_endpoint_url(self, endpoint_url: str) -> str:
        """将提供商API响应格式转换为内部响应格式
        
        Args:
            endpoint_url: 原始地址
            
        Returns:
            转换后的地址
        """
        pass