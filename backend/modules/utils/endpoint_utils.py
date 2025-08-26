"""端点处理工具类

提供端点相关的通用工具方法，避免代码重复
"""

from typing import List, Dict, Any
from .global_logger import get_logger

logger = get_logger('utils.endpoint_utils')

class EndpointUtils:
    """端点处理工具类"""
    
    @staticmethod
    def strip_prefix(url: str, prefixes: List[str]) -> str:
        """从URL中移除前缀，优先匹配较长的前缀
        
        Args:
            url: 原始URL
            prefixes: 前缀列表
            
        Returns:
            移除前缀后的URL
        """
        # 按长度排序前缀，优先匹配较长的前缀
        sorted_prefixes = sorted(prefixes, key=len, reverse=True)
        for prefix in sorted_prefixes:
            if prefix and url.startswith(f"{prefix}/"):
                return url[len(f"{prefix}/"):]
        # 如果没有匹配的前缀，移除开头的斜杠
        if url.startswith('/'):
            return url[1:]
        return url
    
    @staticmethod
    def detect_endpoint_style(endpoint_path: str, endpoint_styles: Dict[str, str]) -> str:
        """检测端点的API风格
        
        Args:
            endpoint_path: 端点路径
            endpoint_styles: 端点风格映射字典
            
        Returns:
            API风格字符串
        """
        # 确保路径以/开头
        if not endpoint_path.startswith("/"):
            endpoint_path = "/" + endpoint_path
        
        # 处理带有参数的路径模板
        normalized_path = endpoint_path
        if ":generateContent" in endpoint_path:
            normalized_path = "/v1beta/models/{model}:generateContent"
        elif ":streamGenerateContent" in endpoint_path:
            normalized_path = "/v1beta/models/{model}:streamGenerateContent"
        
        # 查找匹配的风格
        style = endpoint_styles.get(normalized_path, "openai")  # 默认为openai风格
        logger.debug(f"检测到端点 {endpoint_path} 的风格为: {style}")
        return style
    
    @staticmethod
    def detect_streaming_request(endpoint_path: str, request_data: Dict[str, Any]) -> bool:
        """检测是否为流式请求
        
        Args:
            endpoint_path: 端点路径
            request_data: 请求数据
            
        Returns:
            是否为流式请求
        """
        # 检查URL路径
        if "stream" in endpoint_path.lower():
            return True
            
        # 检查请求参数
        if isinstance(request_data, dict):
            stream_param = request_data.get('stream', False)
            if isinstance(stream_param, bool):
                return stream_param
            elif isinstance(stream_param, str):
                return stream_param.lower() == 'true'
                
        return False
    
    @staticmethod
    def normalize_endpoint_path(endpoint_path: str) -> str:
        """标准化端点路径
        
        Args:
            endpoint_path: 原始端点路径
            
        Returns:
            标准化后的端点路径
        """
        # 确保路径以/开头
        if not endpoint_path.startswith("/"):
            endpoint_path = "/" + endpoint_path
            
        # 移除末尾的斜杠
        if endpoint_path.endswith("/") and len(endpoint_path) > 1:
            endpoint_path = endpoint_path[:-1]
            
        return endpoint_path

class ModeDetectionUtils:
    """模式检测工具类"""
    
    @staticmethod
    def detect_mode_from_request(request_data: Dict[str, Any]) -> str:
        """通过分析请求参数自动识别模式
        
        Args:
            request_data: 请求数据
            
        Returns:
            识别出的模式 ("standard" 或 "thinking")
        """
        from modules.utils.mode_detector import detect_mode_from_request
        return detect_mode_from_request(request_data)