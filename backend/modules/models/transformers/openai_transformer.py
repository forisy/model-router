"""OpenAI风格转换器

处理OpenAI风格的API请求和响应转换。
"""

from typing import Dict, Any
from .base_transformer import BaseTransformer

class OpenAIStyleTransformer(BaseTransformer):
    """OpenAI风格转换器"""
    
    def request_to_internal_format(self, data: Dict[str, Any], model_name: str) -> Dict[str, Any]:
        """将OpenAI风格的请求格式转换为内部标准格式
        
        Args:
            data: OpenAI风格的请求数据
            model_name: 模型名称
            
        Returns:
            内部标准格式的请求数据
        """
        # OpenAI风格基本就是内部标准格式，直接返回
        return data.copy()
    
    def request_from_internal_format(self, data: Dict[str, Any], model_name: str) -> Dict[str, Any]:
        """将内部标准格式转换为OpenAI风格的请求格式
        
        Args:
            data: 内部标准格式的请求数据
            model_name: 模型名称
            
        Returns:
            OpenAI风格的请求数据
        """
        # OpenAI风格基本就是内部标准格式，只需要确保model字段正确
        transformed_data = data.copy()
        # 从模型名称中提取实际的模型ID（去除提供商前缀）
        actual_model_name = model_name.split("/", 1)[1] if "/" in model_name else model_name
        transformed_data["model"] = actual_model_name
        return transformed_data
        
    def response_to_internal_format(self, data: Dict[str, Any], model_name: str) -> Dict[str, Any]:
        """将OpenAI风格的响应格式转换为内部标准格式
        
        Args:
            data: OpenAI风格的响应数据
            model_name: 模型名称
            
        Returns:
            内部标准格式的响应数据
        """
        # OpenAI风格基本就是内部标准格式，直接返回
        return data.copy()
    
    def response_from_internal_format(self, data: Dict[str, Any], model_name: str) -> Dict[str, Any]:
        """将内部标准格式转换为OpenAI风格的响应格式
        
        Args:
            data: 内部标准格式的响应数据
            model_name: 模型名称
            
        Returns:
            OpenAI风格的响应数据
        """
        # OpenAI风格基本就是内部标准格式，只需要确保model字段正确
        transformed_data = data.copy()
        # 从模型名称中提取实际的模型ID（去除提供商前缀）
        actual_model_name = model_name.split("/", 1)[1] if "/" in model_name else model_name
        transformed_data["model"] = actual_model_name
        return transformed_data
    
    def get_endpoint_url(self, endpoint_url: str) -> str:
        """获取OpenAI风格的API地址
        
        Args:
            endpoint_url: 原始地址
            
        Returns:
            转换后的地址
        """
        return '/v1/chat/completions'

