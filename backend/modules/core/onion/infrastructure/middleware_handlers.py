"""中间件处理器基础设施实现"""


from typing import Optional, List, Callable, Any
from functools import wraps

import sys
import os

# 添加 domain 目录到 Python 路径
domain_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'domain')
sys.path.insert(0, domain_path)

from middleware import (
    IMiddlewareHandler, AuthenticationResult, AuthenticationContext,
    MiddlewareRequest, MiddlewareResponse
)
from .middleware_services import (
    CompositeAuthenticationService, RateLimitAuthorizationService, StructuredLoggingService
)

from modules.utils.global_logger import get_logger

logger = get_logger('core.middleware_handlers')


class AuthenticationMiddlewareHandler(IMiddlewareHandler):
    """认证中间件处理器"""
    
    def __init__(self):
        self.auth_service = CompositeAuthenticationService()
        self.logging_service = StructuredLoggingService()
    
    def handle(self, request: MiddlewareRequest, next_handler: Optional[Callable] = None) -> MiddlewareResponse:
        """处理认证中间件逻辑"""
        try:
            # 记录请求
            self.logging_service.log_request(request)
            
            # 尝试从不同来源获取认证信息
            auth_result, context = self._authenticate_request(request)
            
            if auth_result == AuthenticationResult.SUCCESS and context:
                # 认证成功，继续处理
                request.auth_context = context
                self.logging_service.log_request(request, context)
                
                if next_handler:
                    return next_handler(request)
                else:
                    return MiddlewareResponse(
                        status_code=200,
                        message="认证成功",
                        data={'authenticated': True, 'user': context.username}
                    )
            else:
                # 认证失败
                response = MiddlewareResponse(
                    status_code=401,
                    message="认证失败",
                    data={'error': '无效的认证凭据'}
                )
                self.logging_service.log_response(request, response)
                return response
                
        except Exception as e:
            self.logging_service.log_error(request, e)
            return MiddlewareResponse(
                status_code=500,
                message="认证处理错误",
                data={'error': str(e)}
            )
    
    def _authenticate_request(self, request: MiddlewareRequest) -> tuple[AuthenticationResult, Optional[AuthenticationContext]]:
        """从请求中提取并验证认证信息"""
        # 1. 检查Authorization头（Bearer token）
        auth_header = request.headers.get('Authorization', '')
        if auth_header.startswith('Bearer '):
            token = auth_header[7:]
            result, context = self.auth_service.authenticate_jwt(token)
            if result == AuthenticationResult.SUCCESS:
                return result, context
        
        # 2. 检查X-API-Key头
        api_key = request.headers.get('X-API-Key')
        if api_key:
            result, context = self.auth_service.authenticate_api_key(api_key)
            if result == AuthenticationResult.SUCCESS:
                return result, context
        
        # 3. 检查查询参数中的api_key
        api_key = request.query_params.get('api_key')
        if api_key:
            result, context = self.auth_service.authenticate_api_key(api_key)
            if result == AuthenticationResult.SUCCESS:
                return result, context
        
        # 4. 检查查询参数中的token
        token = request.query_params.get('token')
        if token:
            result, context = self.auth_service.authenticate_jwt(token)
            if result == AuthenticationResult.SUCCESS:
                return result, context
        
        return AuthenticationResult.FAILED, None
    
    def get_priority(self) -> int:
        """获取中间件优先级（数字越小优先级越高）"""
        return 1  # 认证中间件优先级最高


class AuthorizationMiddlewareHandler(IMiddlewareHandler):
    """授权中间件处理器"""
    
    def __init__(self, require_admin: bool = False):
        self.require_admin = require_admin
        self.auth_service = CompositeAuthenticationService()
        self.authz_service = RateLimitAuthorizationService()
        self.logging_service = StructuredLoggingService()
    
    def handle(self, request: MiddlewareRequest, next_handler: Optional[Callable] = None) -> MiddlewareResponse:
        """处理授权中间件逻辑"""
        try:
            context = getattr(request, 'auth_context', None)
            
            if not context:
                response = MiddlewareResponse(
                    status_code=401,
                    message="未认证",
                    data={'error': '需要认证'}
                )
                self.logging_service.log_response(request, response, context)
                return response
            
            # 检查管理员权限（如果需要）
            if self.require_admin and not self.auth_service.validate_admin_access(context):
                response = MiddlewareResponse(
                    status_code=403,
                    message="权限不足",
                    data={'error': '需要管理员权限'}
                )
                self.logging_service.log_response(request, response, context)
                return response
            
            # 检查基本授权
            if not self.authz_service.authorize_request(context, request):
                response = MiddlewareResponse(
                    status_code=403,
                    message="授权失败",
                    data={'error': '访问被拒绝'}
                )
                self.logging_service.log_response(request, response, context)
                return response
            
            # 检查速率限制
            if not self.authz_service.check_rate_limit(context, request):
                response = MiddlewareResponse(
                    status_code=429,
                    message="请求过于频繁",
                    data={'error': '超过速率限制'}
                )
                self.logging_service.log_response(request, response, context)
                return response
            
            # 授权成功，继续处理
            if next_handler:
                return next_handler(request)
            else:
                return MiddlewareResponse(
                    status_code=200,
                    message="授权成功",
                    data={'authorized': True}
                )
                
        except Exception as e:
            self.logging_service.log_error(request, e, getattr(request, 'auth_context', None))
            return MiddlewareResponse(
                status_code=500,
                message="授权处理错误",
                data={'error': str(e)}
            )
    
    def get_priority(self) -> int:
        """获取中间件优先级（数字越小优先级越高）"""
        return 2  # 授权中间件在认证之后


class LoggingMiddlewareHandler(IMiddlewareHandler):
    """日志中间件处理器"""
    
    def __init__(self):
        self.logging_service = StructuredLoggingService()
    
    def handle(self, request: MiddlewareRequest, next_handler: Optional[Callable] = None) -> MiddlewareResponse:
        """处理日志中间件逻辑"""
        context = getattr(request, 'auth_context', None)
        
        try:
            # 记录请求
            self.logging_service.log_request(request, context)
            
            # 继续处理
            if next_handler:
                response = next_handler(request)
            else:
                response = MiddlewareResponse(
                    status_code=200,
                    message="日志记录完成",
                    data={'logged': True}
                )
            
            # 记录响应
            self.logging_service.log_response(request, response, context)
            return response
            
        except Exception as e:
            self.logging_service.log_error(request, e, context)
            return MiddlewareResponse(
                status_code=500,
                message="日志处理错误",
                data={'error': str(e)}
            )
    
    def get_priority(self) -> int:
        """获取中间件优先级（数字越小优先级越高）"""
        return 3  # 日志中间件优先级最低


class MiddlewareChain:
    """中间件链，用于组合多个中间件处理器"""
    
    def __init__(self):
        self.handlers: List[IMiddlewareHandler] = []
    
    def add_handler(self, handler: IMiddlewareHandler) -> 'MiddlewareChain':
        """添加中间件处理器"""
        self.handlers.append(handler)
        return self
    
    def handle(self, request: MiddlewareRequest) -> MiddlewareResponse:
        """执行中间件链"""
        if not self.handlers:
            return MiddlewareResponse(
                status_code=200,
                message="无中间件处理器",
                data={}
            )
        
        def create_next_handler(index: int):
            if index >= len(self.handlers):
                return None
            
            def next_handler(req: MiddlewareRequest) -> MiddlewareResponse:
                current_handler = self.handlers[index]
                next_fn = create_next_handler(index + 1)
                return current_handler.handle(req, next_fn)
            
            return next_handler
        
        # 开始执行中间件链
        first_handler = self.handlers[0]
        next_fn = create_next_handler(1)
        return first_handler.handle(request, next_fn)


def create_middleware_decorator(handlers: List[IMiddlewareHandler]):
    """创建中间件装饰器"""
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            # 从Flask请求构建MiddlewareRequest
            from flask import request as flask_request
            
            middleware_request = MiddlewareRequest(
                method=flask_request.method,
                path=flask_request.path,
                headers=dict(flask_request.headers),
                query_params=dict(flask_request.args),
                body=flask_request.get_data(as_text=True) if flask_request.data else None,
                remote_addr=flask_request.remote_addr,
                user_agent=flask_request.headers.get('User-Agent', '')
            )
            
            # 创建中间件链
            chain = MiddlewareChain()
            for handler in handlers:
                chain.add_handler(handler)
            
            # 添加最终处理器（调用原始函数）
            def final_handler(req: MiddlewareRequest) -> MiddlewareResponse:
                try:
                    result = func(*args, **kwargs)
                    return MiddlewareResponse(
                        status_code=200,
                        message="成功",
                        data=result if isinstance(result, dict) else {'result': result}
                    )
                except Exception as e:
                    return MiddlewareResponse(
                        status_code=500,
                        message="处理错误",
                        data={'error': str(e)}
                    )
            
            chain.add_handler(type('FinalHandler', (IMiddlewareHandler,), {
                'handle': lambda self, req, next_handler=None: final_handler(req)
            })())
            
            # 执行中间件链
            response = chain.handle(middleware_request)
            
            # 如果中间件返回错误，抛出异常或返回错误响应
            if response.status_code >= 400:
                from flask import jsonify
                return jsonify(response.data), response.status_code
            
            return response.data
        
        return wrapper
    return decorator