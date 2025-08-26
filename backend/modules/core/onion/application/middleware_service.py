"""中间件应用服务"""


from typing import List, Optional, Callable, Any
from functools import wraps
from flask import request, jsonify

import sys
import os

# 添加 domain 目录到 Python 路径
domain_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'domain')
sys.path.insert(0, domain_path)

from middleware import (
    IAuthenticationService, IAuthorizationService, ILoggingService, IMiddlewareHandler,
    MiddlewareRequest, MiddlewareResponse, AuthenticationResult, AuthenticationContext
)

from modules.utils.global_logger import get_logger

logger = get_logger('core.middleware_service')


class MiddlewareApplicationService:
    """中间件应用服务"""
    
    def __init__(self, 
                 authentication_service: IAuthenticationService,
                 authorization_service: IAuthorizationService,
                 logging_service: ILoggingService):
        self.authentication_service = authentication_service
        self.authorization_service = authorization_service
        self.logging_service = logging_service
        self._handlers: List[IMiddlewareHandler] = []
    
    def register_handler(self, handler: IMiddlewareHandler) -> None:
        """注册中间件处理器"""
        self._handlers.append(handler)
        # 按优先级排序
        self._handlers.sort(key=lambda h: h.get_priority())
        logger.debug(f"注册中间件处理器: {handler.__class__.__name__}")
    
    def create_auth_decorator(self, require_admin: bool = False):
        """创建认证装饰器"""
        def decorator(f):
            @wraps(f)
            def decorated_function(*args, **kwargs):
                # 构建中间件请求对象
                middleware_request = self._build_middleware_request()
                
                # 记录请求日志
                self.logging_service.log_request(middleware_request)
                
                try:
                    # 执行认证
                    auth_result, auth_context = self._authenticate_request(middleware_request)
                    
                    if auth_result != AuthenticationResult.SUCCESS:
                        response = self._create_error_response(auth_result)
                        self.logging_service.log_response(middleware_request, response, auth_context)
                        return jsonify({"error": response.message}), response.status_code
                    
                    # 检查管理员权限
                    if require_admin and not self.authentication_service.validate_admin_access(auth_context):
                        response = MiddlewareResponse(
                            status_code=403,
                            message="需要管理员权限"
                        )
                        self.logging_service.log_response(middleware_request, response, auth_context)
                        return jsonify({"error": response.message}), response.status_code
                    
                    # 执行授权检查
                    if not self.authorization_service.authorize_request(auth_context, middleware_request):
                        response = MiddlewareResponse(
                            status_code=403,
                            message="访问被拒绝"
                        )
                        self.logging_service.log_response(middleware_request, response, auth_context)
                        return jsonify({"error": response.message}), response.status_code
                    
                    # 检查速率限制
                    if not self.authorization_service.check_rate_limit(auth_context, middleware_request):
                        response = MiddlewareResponse(
                            status_code=429,
                            message="请求过于频繁"
                        )
                        self.logging_service.log_response(middleware_request, response, auth_context)
                        return jsonify({"error": response.message}), response.status_code
                    
                    # 将认证上下文添加到请求中
                    request.current_user = auth_context
                    
                    # 执行原始函数
                    result = f(*args, **kwargs)
                    
                    # 记录成功响应
                    success_response = MiddlewareResponse(
                        status_code=200,
                        message="请求成功"
                    )
                    self.logging_service.log_response(middleware_request, success_response, auth_context)
                    
                    return result
                    
                except Exception as e:
                    # 记录错误日志
                    self.logging_service.log_error(middleware_request, e)
                    logger.error(f"中间件处理错误: {str(e)}")
                    return jsonify({"error": "内部服务器错误"}), 500
            
            return decorated_function
        return decorator
    
    def create_api_key_decorator(self):
        """创建API密钥认证装饰器"""
        def decorator(f):
            @wraps(f)
            def decorated_function(*args, **kwargs):
                # 构建中间件请求对象
                middleware_request = self._build_middleware_request()
                
                # 记录请求日志
                self.logging_service.log_request(middleware_request)
                
                try:
                    # 执行认证（支持多种认证方式）
                    auth_result, auth_context = self._authenticate_request(middleware_request, allow_api_key=True)
                    
                    if auth_result != AuthenticationResult.SUCCESS:
                        response = self._create_error_response(auth_result)
                        self.logging_service.log_response(middleware_request, response, auth_context)
                        return jsonify({"error": response.message}), response.status_code
                    
                    # 特殊处理管理员接口
                    if '/admin' in middleware_request.path:
                        if auth_context.token_type != 'jwt' or not auth_context.is_admin:
                            response = MiddlewareResponse(
                                status_code=403,
                                message="管理员接口只接受Bearer令牌认证"
                            )
                            self.logging_service.log_response(middleware_request, response, auth_context)
                            return jsonify({"error": response.message}), response.status_code
                    
                    # 执行授权检查
                    if not self.authorization_service.authorize_request(auth_context, middleware_request):
                        response = MiddlewareResponse(
                            status_code=403,
                            message="访问被拒绝"
                        )
                        self.logging_service.log_response(middleware_request, response, auth_context)
                        return jsonify({"error": response.message}), response.status_code
                    
                    # 将认证上下文添加到请求中
                    request.current_user = auth_context
                    
                    # 执行原始函数
                    result = f(*args, **kwargs)
                    
                    # 记录成功响应
                    success_response = MiddlewareResponse(
                        status_code=200,
                        message="请求成功"
                    )
                    self.logging_service.log_response(middleware_request, success_response, auth_context)
                    
                    return result
                    
                except Exception as e:
                    # 记录错误日志
                    self.logging_service.log_error(middleware_request, e)
                    logger.error(f"中间件处理错误: {str(e)}")
                    return jsonify({"error": "内部服务器错误"}), 500
            
            return decorated_function
        return decorator
    
    def _build_middleware_request(self) -> MiddlewareRequest:
        """构建中间件请求对象"""
        return MiddlewareRequest(
            path=request.path,
            method=request.method,
            headers=dict(request.headers),
            query_params=dict(request.args),
            body=request.get_json(silent=True),
            remote_addr=request.remote_addr,
            user_agent=request.headers.get('User-Agent')
        )
    
    def _authenticate_request(self, middleware_request: MiddlewareRequest, 
                            allow_api_key: bool = False) -> tuple[AuthenticationResult, Optional[AuthenticationContext]]:
        """执行请求认证"""
        # 获取认证信息
        auth_header = middleware_request.headers.get('Authorization')
        api_key_header = middleware_request.headers.get('X-API-Key')
        query_api_key = middleware_request.query_params.get('api_key') or middleware_request.query_params.get('key')
        
        # 确定认证方式和令牌
        auth_token = None
        auth_type = None
        
        if auth_header:
            if auth_header.startswith('Bearer '):
                auth_token = auth_header[7:]
                auth_type = 'jwt'
            elif auth_header.startswith('Api-Key '):
                auth_token = auth_header[8:]
                auth_type = 'api_key'
            else:
                auth_token = auth_header
                auth_type = 'jwt'  # 默认尝试JWT
        elif api_key_header and allow_api_key:
            auth_token = api_key_header
            auth_type = 'api_key'
        elif query_api_key and allow_api_key:
            auth_token = query_api_key
            auth_type = 'api_key'
        
        if not auth_token:
            return AuthenticationResult.INVALID_FORMAT, None
        
        # 根据认证类型执行认证
        if auth_type == 'jwt':
            return self.authentication_service.authenticate_jwt(auth_token)
        elif auth_type == 'api_key' and allow_api_key:
            return self.authentication_service.authenticate_api_key(auth_token)
        else:
            return AuthenticationResult.INVALID_FORMAT, None
    
    def _create_error_response(self, auth_result: AuthenticationResult) -> MiddlewareResponse:
        """创建错误响应"""
        error_messages = {
            AuthenticationResult.FAILED: "认证失败",
            AuthenticationResult.EXPIRED: "令牌已过期",
            AuthenticationResult.INVALID_FORMAT: "无效的认证格式",
            AuthenticationResult.INSUFFICIENT_PRIVILEGES: "权限不足"
        }
        
        status_codes = {
            AuthenticationResult.FAILED: 401,
            AuthenticationResult.EXPIRED: 401,
            AuthenticationResult.INVALID_FORMAT: 401,
            AuthenticationResult.INSUFFICIENT_PRIVILEGES: 403
        }
        
        return MiddlewareResponse(
            status_code=status_codes.get(auth_result, 401),
            message=error_messages.get(auth_result, "认证失败")
        )
    
    def get_current_user(self) -> Optional[AuthenticationContext]:
        """获取当前认证用户的信息"""
        if hasattr(request, 'current_user'):
            return request.current_user
        return None