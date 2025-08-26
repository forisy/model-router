"""通用中间件链配置

为不同类型的控制器提供预配置的中间件链。
"""

from modules.utils.global_logger import get_logger
from typing import Dict, List, Any, Optional
from .middleware_manager import get_middleware_manager
from .request_validation_middleware import (
    RequestDataValidationMiddleware,
    RequestSizeValidationMiddleware,
    RequestContentTypeMiddleware
)
from .request_middlewares import (
    RequestLoggingMiddleware,
    RequestMetricsMiddleware
)
from .response_middlewares import (
    ResponseFormattingMiddleware,
    ResponseLoggingMiddleware,
    ErrorHandlingMiddleware
)


class CommonMiddlewareChains:
    """通用中间件链管理器
    
    提供预配置的中间件链，用于不同类型的控制器。
    """
    
    def __init__(self):
        self.logger = get_logger('middleware.common_chains')
        self.middleware_manager = get_middleware_manager()
        
    def register_admin_api_chain(self, required_fields: Optional[List[str]] = None):
        """注册管理API中间件链
        
        Args:
            required_fields: 必填字段列表
        """
        chain_name = "admin_api"
        
        # 创建中间件实例
        middlewares = [
            RequestContentTypeMiddleware(),
            RequestDataValidationMiddleware(),
            RequestSizeValidationMiddleware(max_size_mb=10),  # 管理API限制较小
            RequestLoggingMiddleware(),
            RequestMetricsMiddleware(),
            ErrorHandlingMiddleware(),
            ResponseFormattingMiddleware(),
            ResponseLoggingMiddleware()
        ]
        
        # 注册中间件链
        for middleware in middlewares:
            self.middleware_manager.register_middleware(middleware, chain_name)
            
        # 如果指定了必填字段，设置到上下文中
        if required_fields:
            self.middleware_manager.set_chain_context(chain_name, 'required_fields', required_fields)
            
        self.logger.info(f"注册管理API中间件链: {chain_name}")
        
    def register_public_api_chain(self, required_fields: Optional[List[str]] = None):
        """注册公共API中间件链
        
        Args:
            required_fields: 必填字段列表
        """
        chain_name = "public_api"
        
        # 创建中间件实例
        middlewares = [
            RequestContentTypeMiddleware(),
            RequestDataValidationMiddleware(),
            RequestSizeValidationMiddleware(max_size_mb=5),  # 公共API限制更小
            RequestLoggingMiddleware(),
            RequestMetricsMiddleware(),
            ErrorHandlingMiddleware(),
            ResponseFormattingMiddleware(),
            ResponseLoggingMiddleware()
        ]
        
        # 注册中间件链
        for middleware in middlewares:
            self.middleware_manager.register_middleware(middleware, chain_name)
            
        # 如果指定了必填字段，设置到上下文中
        if required_fields:
            self.middleware_manager.set_chain_context(chain_name, 'required_fields', required_fields)
            
        self.logger.info(f"注册公共API中间件链: {chain_name}")
        
    def register_crud_api_chain(self, required_fields: Optional[List[str]] = None):
        """注册CRUD API中间件链
        
        Args:
            required_fields: 必填字段列表
        """
        chain_name = "crud_api"
        
        # 创建中间件实例
        middlewares = [
            RequestContentTypeMiddleware(),
            RequestDataValidationMiddleware(),
            RequestSizeValidationMiddleware(max_size_mb=2),  # CRUD操作通常数据较小
            RequestLoggingMiddleware(),
            RequestMetricsMiddleware(),
            ErrorHandlingMiddleware(),
            ResponseFormattingMiddleware(),
            ResponseLoggingMiddleware()
        ]
        
        # 注册中间件链
        for middleware in middlewares:
            self.middleware_manager.register_middleware(middleware, chain_name)
            
        # 如果指定了必填字段，设置到上下文中
        if required_fields:
            self.middleware_manager.set_chain_context(chain_name, 'required_fields', required_fields)
            
        self.logger.info(f"注册CRUD API中间件链: {chain_name}")
        
    def register_auth_api_chain(self, required_fields: Optional[List[str]] = None):
        """注册认证API中间件链
        
        Args:
            required_fields: 必填字段列表
        """
        chain_name = "auth_api"
        
        # 创建中间件实例
        middlewares = [
            RequestContentTypeMiddleware(),
            RequestDataValidationMiddleware(),
            RequestSizeValidationMiddleware(max_size_mb=1),  # 认证数据很小
            RequestLoggingMiddleware(),
            RequestMetricsMiddleware(),
            ErrorHandlingMiddleware(),
            ResponseFormattingMiddleware(),
            ResponseLoggingMiddleware()
        ]
        
        # 注册中间件链
        for middleware in middlewares:
            self.middleware_manager.register_middleware(middleware, chain_name)
            
        # 如果指定了必填字段，设置到上下文中
        if required_fields:
            self.middleware_manager.set_chain_context(chain_name, 'required_fields', required_fields)
            
        self.logger.info(f"注册认证API中间件链: {chain_name}")
        
    def execute_chain(self, chain_name: str, required_fields: Optional[List[str]] = None) -> Dict[str, Any]:
        """执行指定的中间件链
        
        Args:
            chain_name: 中间件链名称
            required_fields: 必填字段列表（可选，会覆盖链的默认配置）
            
        Returns:
            处理结果字典
        """
        from .base_middleware import MiddlewareContext
        from flask import request
        
        # 创建上下文
        context = MiddlewareContext(request)
        context.set_shared_data('request_url', request.url)
        context.set_shared_data('request_method', request.method)
        
        # 设置必填字段
        if required_fields:
            context.set_shared_data('required_fields', required_fields)
        
        # 执行中间件链
        result_context = self.middleware_manager.execute_chain(chain_name, context)
        
        # 检查是否有错误
        if result_context.has_errors():
            error_info = result_context.errors[0] if result_context.errors else {'message': '未知错误', 'code': 500}
            return {
                'success': False,
                'error': error_info['message'],
                'status_code': error_info['code']
            }
        
        # 返回处理结果
        return {
            'success': True,
            'context': result_context,
            'json_data': result_context.get_shared_data('json_data'),
            'has_json_data': result_context.get_shared_data('has_json_data', False),
            'request_size': result_context.get_shared_data('request_size', 0),
            'content_type': result_context.get_shared_data('content_type'),
            'validation_passed': result_context.get_shared_data('validation_passed', False)
        }


# 全局实例
_common_chains = None


def get_common_middleware_chains() -> CommonMiddlewareChains:
    """获取通用中间件链管理器实例"""
    global _common_chains
    if _common_chains is None:
        _common_chains = CommonMiddlewareChains()
    return _common_chains


def register_all_common_chains():
    """注册所有通用中间件链"""
    chains = get_common_middleware_chains()
    
    # 注册各种类型的中间件链
    chains.register_admin_api_chain()
    chains.register_public_api_chain()
    chains.register_crud_api_chain()
    chains.register_auth_api_chain(['username', 'password'])  # 认证API的默认必填字段
    
    get_logger('middleware.common_chains').info("所有通用中间件链注册完成")