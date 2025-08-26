"""模型路由配置管理器

统一管理模型路由过程中的各种配置信息，包括API风格、端点信息等。
"""

from typing import Dict, Any, Optional
from modules.utils.global_logger import get_logger

logger = get_logger('models.route_config_manager')

class ModelRouteConfigManager:
    """模型路由配置管理器"""
    
    def __init__(self):
        self._cache = {}
    
    def get_endpoint_style(self, request_data: Dict[str, Any], endpoint_path: str = None, endpoint_styles: Dict[str, str] = None) -> str:
        """
        获取端点风格
        
        Args:
            request_data: 请求数据
            endpoint_path: 端点路径（可选）
            endpoint_styles: 端点风格映射（可选）
            
        Returns:
            端点风格字符串
        """
        # 首先尝试从请求数据中获取
        if request_data and '_endpoint_style' in request_data:
            return request_data['_endpoint_style']
        
        # 如果有端点路径和风格映射，尝试检测
        if endpoint_path and endpoint_styles:
            from modules.utils.endpoint_utils import EndpointUtils
            return EndpointUtils.detect_endpoint_style(endpoint_path, endpoint_styles)
        
        # 默认返回openai风格
        return "openai"
    
    def should_transform(self, endpoint_style: str, provider_style: str) -> bool:
        """
        判断是否需要进行风格转换
        
        Args:
            endpoint_style: 端点风格
            provider_style: 提供商风格
            
        Returns:
            是否需要转换
        """
        return endpoint_style != provider_style

# 创建全局实例
route_config_manager = ModelRouteConfigManager()