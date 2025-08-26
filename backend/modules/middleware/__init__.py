"""中间件模块

提供API认证、授权、请求处理、响应处理等中间件功能。
"""

from .base_middleware import BaseMiddleware, MiddlewareContext, MiddlewareChain
from .middleware_manager import MiddlewareManager, get_middleware_manager
from .middleware_registry import MiddlewareRegistry, get_middleware_registry, register_conversation_middlewares
from .request_middlewares import (
    RequestValidationMiddleware,
    RequestSizeMiddleware,
    EndpointDetectionMiddleware,
    RequestLoggingMiddleware,
    RequestMetricsMiddleware
)
from .request_id_middleware import RequestIdMiddleware
from .response_middlewares import (
    ResponseFormattingMiddleware,
    ResponseLoggingMiddleware,
    ResponseMetricsMiddleware,
    ErrorHandlingMiddleware,
    CacheControlMiddleware,
    CORSMiddleware
)
from .api_key_middleware import require_api_key
from .auth_middleware import require_auth

# 传统中间件（向后兼容）
from .auth_middleware import get_current_user
from .api_key_middleware import init_api_key_middleware

# 新的洋葱架构中间件
from modules.core.onion.application.middleware_service import MiddlewareApplicationService
from modules.core.onion.infrastructure.middleware_handlers import (
    AuthenticationMiddlewareHandler,
    AuthorizationMiddlewareHandler, 
    LoggingMiddlewareHandler,
    create_middleware_decorator
)
from modules.core.onion.infrastructure.middleware_services import (
    CompositeAuthenticationService,
    RateLimitAuthorizationService,
    StructuredLoggingService
)
# 便捷函数
def create_auth_middleware():
    """创建认证中间件"""
    return AuthenticationMiddlewareHandler()

def create_authz_middleware(require_admin=False):
    """创建授权中间件"""
    return AuthorizationMiddlewareHandler(require_admin=require_admin)

def create_logging_middleware():
    """创建日志中间件"""
    return LoggingMiddlewareHandler()

def create_standard_middleware_chain(require_admin=False):
    """创建标准中间件链（日志 -> 认证 -> 授权）"""
    chain = MiddlewareChain()
    chain.add_handler(create_logging_middleware())
    chain.add_handler(create_auth_middleware())
    chain.add_handler(create_authz_middleware(require_admin=require_admin))
    return chain

# 装饰器便捷函数
def require_auth_onion(func):
    """需要认证的装饰器（使用洋葱架构）"""
    handlers = [
        create_logging_middleware(),
        create_auth_middleware()
    ]
    return create_middleware_decorator(handlers)(func)

def require_admin_onion(func):
    """需要管理员权限的装饰器（使用洋葱架构）"""
    handlers = [
        create_logging_middleware(),
        create_auth_middleware(),
        create_authz_middleware(require_admin=True)
    ]
    return create_middleware_decorator(handlers)(func)

def require_api_key_onion(func):
    """需要API密钥的装饰器（使用洋葱架构）"""
    handlers = [
        create_logging_middleware(),
        create_auth_middleware(),
        create_authz_middleware()
    ]
    return create_middleware_decorator(handlers)(func)

__all__ = [
    # 基础中间件
    'BaseMiddleware',
    'MiddlewareContext',
    'MiddlewareChain',
    
    # 中间件管理
    'MiddlewareManager',
    'get_middleware_manager',
    'MiddlewareRegistry',
    'get_middleware_registry',
    'register_conversation_middlewares',
    
    # 请求中间件
    'RequestValidationMiddleware',
    'RequestSizeMiddleware',
    'EndpointDetectionMiddleware',
    'RequestLoggingMiddleware',
    'RequestMetricsMiddleware',
    
    # 响应中间件
    'ResponseFormattingMiddleware',
    'ResponseLoggingMiddleware',
    'ResponseMetricsMiddleware',
    'ErrorHandlingMiddleware',
    'CacheControlMiddleware',
    'CORSMiddleware',
    
    # 认证中间件
    'require_api_key',
    'require_auth',
    
    # 传统中间件（向后兼容）
    'init_api_key_middleware',
    'get_current_user',
    
    # 洋葱架构中间件
    'MiddlewareApplicationService',
    'AuthenticationMiddlewareHandler',
    'AuthorizationMiddlewareHandler',
    'LoggingMiddlewareHandler',
    'create_middleware_decorator',
    'CompositeAuthenticationService',
    'RateLimitAuthorizationService',
    'StructuredLoggingService',
]