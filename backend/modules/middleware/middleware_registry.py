"""中间件注册器

提供配置驱动的中间件注册和管理功能。
"""

from modules.utils.global_logger import get_logger
from typing import Dict, List, Any, Optional, Type
from .base_middleware import BaseMiddleware
from .middleware_manager import get_middleware_manager
from .request_middlewares import (
    RequestValidationMiddleware,
    RequestSizeMiddleware,
    EndpointDetectionMiddleware,
    RequestLoggingMiddleware,
    RequestMetricsMiddleware
)
from .request_id_middleware import RequestIdMiddleware
from .request_validation_middleware import (
    RequestDataValidationMiddleware,
    RequestSizeValidationMiddleware,
    RequestContentTypeMiddleware
)
from .response_middlewares import (
    ResponseFormattingMiddleware,
    ResponseLoggingMiddleware,
    ResponseMetricsMiddleware,
    ErrorHandlingMiddleware,
    CacheControlMiddleware,
    CORSMiddleware
)


class MiddlewareRegistry:
    """中间件注册器
    
    管理中间件的注册、配置和初始化。
    """
    
    def __init__(self):
        self.logger = get_logger('middleware.registry')
        self.middleware_classes: Dict[str, Type[BaseMiddleware]] = {}
        self.default_config = self._get_default_config()
        self._register_builtin_middlewares()
        
    def _get_default_config(self) -> Dict[str, Any]:
        """获取默认中间件配置"""
        return {
            "health_chain": {
                "enabled": True,
                "middlewares": [
                    {
                        "name": "RequestId",
                        "class": "RequestIdMiddleware",
                        "enabled": True,
                        "priority": 150,
                        "config": {}
                    },
                    {
                        "name": "ErrorHandling",
                        "class": "ErrorHandlingMiddleware",
                        "enabled": True,
                        "priority": 90,
                        "config": {}
                    },
                    {
                        "name": "ResponseFormatting",
                        "class": "ResponseFormattingMiddleware",
                        "enabled": True,
                        "priority": 100,
                        "config": {}
                    },
                    {
                        "name": "CORS",
                        "class": "CORSMiddleware",
                        "enabled": True,
                        "priority": 140,
                        "config": {
                            "allowed_origins": ["*"]
                        }
                    }
                 ]
             },
             "conversation_chain": {
                "enabled": True,
                "middlewares": [
                    {
                        "name": "RequestId",
                        "class": "RequestIdMiddleware",
                        "enabled": True,
                        "priority": 5,
                        "config": {}
                    },
                    {
                        "name": "RequestValidation",
                        "class": "RequestValidationMiddleware",
                        "enabled": True,
                        "priority": 10,
                        "config": {
                            "required_fields": ["model"]
                        }
                    },
                    {
                        "name": "RequestSize",
                        "class": "RequestSizeMiddleware",
                        "enabled": True,
                        "priority": 20,
                        "config": {
                            "max_size": 52428800  # 50MB
                        }
                    },
                    {
                        "name": "EndpointDetection",
                        "class": "EndpointDetectionMiddleware",
                        "enabled": True,
                        "priority": 30,
                        "config": {
                            "api_prefixes": ["/api", "/admin"],
                            "endpoint_styles": {
                                "/chat/completions": "openai",
                                "/messages": "anthropic",
                                "/responses": "openai",
                                "/v1beta/models/{model}:generateContent": "gemini",
                                "/v1beta/models/{model}:streamGenerateContent": "gemini",
                                "/embeddings": "openai",
                                "/rerank": "openai",
                                "/images/generations": "openai"
                            }
                        }
                    },
                    {
                        "name": "RequestLogging",
                        "class": "RequestLoggingMiddleware",
                        "enabled": True,
                        "priority": 40,
                        "config": {
                            "log_request_body": False
                        }
                    },
                    {
                        "name": "RequestMetrics",
                        "class": "RequestMetricsMiddleware",
                        "enabled": True,
                        "priority": 50,
                        "config": {}
                    },
                    {
                        "name": "ErrorHandling",
                        "class": "ErrorHandlingMiddleware",
                        "enabled": True,
                        "priority": 90,
                        "config": {}
                    },
                    {
                        "name": "ResponseFormatting",
                        "class": "ResponseFormattingMiddleware",
                        "enabled": True,
                        "priority": 100,
                        "config": {}
                    },
                    {
                        "name": "ResponseLogging",
                        "class": "ResponseLoggingMiddleware",
                        "enabled": True,
                        "priority": 110,
                        "config": {
                            "log_response_body": False
                        }
                    },
                    {
                        "name": "ResponseMetrics",
                        "class": "ResponseMetricsMiddleware",
                        "enabled": True,
                        "priority": 120,
                        "config": {}
                    },
                    {
                        "name": "CacheControl",
                        "class": "CacheControlMiddleware",
                        "enabled": True,
                        "priority": 130,
                        "config": {}
                    },
                    {
                        "name": "CORS",
                        "class": "CORSMiddleware",
                        "enabled": True,
                        "priority": 140,
                        "config": {
                            "allowed_origins": ["*"]
                        }
                    }
                ]
            }
        }
        
    def _register_builtin_middlewares(self):
        """注册内置中间件类"""
        builtin_middlewares = {
            "RequestIdMiddleware": RequestIdMiddleware,
            "RequestValidationMiddleware": RequestValidationMiddleware,
            "RequestSizeMiddleware": RequestSizeMiddleware,
            "EndpointDetectionMiddleware": EndpointDetectionMiddleware,
            "RequestLoggingMiddleware": RequestLoggingMiddleware,
            "RequestMetricsMiddleware": RequestMetricsMiddleware,
            "RequestDataValidationMiddleware": RequestDataValidationMiddleware,
            "RequestSizeValidationMiddleware": RequestSizeValidationMiddleware,
            "RequestContentTypeMiddleware": RequestContentTypeMiddleware,
            "ResponseFormattingMiddleware": ResponseFormattingMiddleware,
            "ResponseLoggingMiddleware": ResponseLoggingMiddleware,
            "ResponseMetricsMiddleware": ResponseMetricsMiddleware,
            "ErrorHandlingMiddleware": ErrorHandlingMiddleware,
            "CacheControlMiddleware": CacheControlMiddleware,
            "CORSMiddleware": CORSMiddleware
        }
        
        for name, middleware_class in builtin_middlewares.items():
            self.register_middleware_class(name, middleware_class)
            
    def register_middleware_class(self, name: str, middleware_class: Type[BaseMiddleware]):
        """注册中间件类
        
        Args:
            name: 中间件类名
            middleware_class: 中间件类
        """
        if not issubclass(middleware_class, BaseMiddleware):
            raise TypeError(f"中间件类 {name} 必须继承自 BaseMiddleware")
            
        self.middleware_classes[name] = middleware_class
        self.logger.info(f"注册中间件类: {name}")
        
    def create_middleware_instance(self, middleware_config: Dict[str, Any]) -> BaseMiddleware:
        """根据配置创建中间件实例
        
        Args:
            middleware_config: 中间件配置
            
        Returns:
            中间件实例
        """
        class_name = middleware_config.get("class")
        if not class_name or class_name not in self.middleware_classes:
            raise ValueError(f"未知的中间件类: {class_name}")
            
        middleware_class = self.middleware_classes[class_name]
        config = middleware_config.get("config", {})
        
        # 创建中间件实例
        try:
            if config:
                instance = middleware_class(**config)
            else:
                instance = middleware_class()
        except Exception as e:
            self.logger.error(f"创建中间件实例失败 {class_name}: {str(e)}")
            raise
            
        # 设置中间件属性
        instance.name = middleware_config.get("name", instance.name)
        instance.priority = middleware_config.get("priority", instance.priority)
        instance.set_enabled(middleware_config.get("enabled", True))
        
        return instance
        
    def register_chain_from_config(self, chain_name: str, config: Optional[Dict[str, Any]] = None):
        """根据配置注册中间件链
        
        Args:
            chain_name: 链名称
            config: 链配置，如果为None则使用默认配置
        """
        if config is None:
            config = self.default_config.get(chain_name, {})
            
        if not config.get("enabled", True):
            self.logger.info(f"中间件链 {chain_name} 已禁用")
            return
            
        middlewares_config = config.get("middlewares", [])
        manager = get_middleware_manager()
        
        self.logger.info(f"注册中间件链 {chain_name}，包含 {len(middlewares_config)} 个中间件")
        
        for middleware_config in middlewares_config:
            try:
                middleware = self.create_middleware_instance(middleware_config)
                manager.register_middleware(middleware, chain_name)
            except Exception as e:
                self.logger.error(f"注册中间件失败 {middleware_config.get('name', 'unknown')}: {str(e)}")
                
    def load_config_from_file(self, config_path: str) -> Dict[str, Any]:
        """从文件加载中间件配置
        
        Args:
            config_path: 配置文件路径
            
        Returns:
            配置字典
        """
        import json
        import os
        
        if not os.path.exists(config_path):
            self.logger.warning(f"中间件配置文件不存在: {config_path}，使用默认配置")
            return self.default_config
            
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                config = json.load(f)
            self.logger.info(f"从文件加载中间件配置: {config_path}")
            return config
        except Exception as e:
            self.logger.error(f"加载中间件配置文件失败 {config_path}: {str(e)}")
            return self.default_config
            
    def initialize_default_chains(self):
        """初始化默认中间件链"""
        self.logger.info("初始化默认中间件链")
        
        for chain_name in self.default_config.keys():
            self.register_chain_from_config(chain_name)
            
    def get_chain_config(self, chain_name: str) -> Dict[str, Any]:
        """获取链配置
        
        Args:
            chain_name: 链名称
            
        Returns:
            链配置
        """
        return self.default_config.get(chain_name, {})
        
    def update_chain_config(self, chain_name: str, config: Dict[str, Any]):
        """更新链配置
        
        Args:
            chain_name: 链名称
            config: 新配置
        """
        self.default_config[chain_name] = config
        self.logger.info(f"更新中间件链配置: {chain_name}")
        
    def list_available_middleware_classes(self) -> List[str]:
        """列出可用的中间件类
        
        Returns:
            中间件类名列表
        """
        return list(self.middleware_classes.keys())


# 全局中间件注册器实例
_middleware_registry = None


def get_middleware_registry() -> MiddlewareRegistry:
    """获取全局中间件注册器实例"""
    global _middleware_registry
    if _middleware_registry is None:
        _middleware_registry = MiddlewareRegistry()
    return _middleware_registry


def init_middleware_registry() -> MiddlewareRegistry:
    """初始化中间件注册器"""
    global _middleware_registry
    _middleware_registry = MiddlewareRegistry()
    return _middleware_registry


def register_conversation_middlewares():
    """注册对话相关的中间件"""
    registry = get_middleware_registry()
    registry.initialize_default_chains()
    
    logger = get_logger('middleware.init')
    logger.info("对话中间件注册完成")