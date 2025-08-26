"""中间件基础设施服务实现"""


import time
from typing import Optional, Dict, Any
from collections import defaultdict, deque
from datetime import datetime, timedelta

import sys
import os

# 添加 domain 目录到 Python 路径
domain_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'domain')
sys.path.insert(0, domain_path)

from middleware import (
    IAuthenticationService, IAuthorizationService, ILoggingService,
    AuthenticationResult, AuthenticationContext, MiddlewareRequest, MiddlewareResponse
)
from modules.auth.jwt_handler import JWTHandler
from modules.core.container import get_service

from modules.utils.global_logger import get_logger

logger = get_logger('core.middleware_infrastructure')


class JwtAuthenticationService(IAuthenticationService):
    """JWT认证服务实现"""
    
    def __init__(self):
        self.jwt_handler = JWTHandler()
    
    def authenticate_jwt(self, token: str) -> tuple[AuthenticationResult, Optional[AuthenticationContext]]:
        """JWT令牌认证"""
        try:
            payload = self.jwt_handler.verify_token(token)
            if not payload:
                return AuthenticationResult.FAILED, None
            
            context = AuthenticationContext(
                user_id=payload.get('user_id'),
                username=payload.get('username'),
                is_admin=payload.get('is_admin', False),
                token_type='jwt',
                expires_at=payload.get('exp'),
                metadata=payload
            )
            
            return AuthenticationResult.SUCCESS, context
            
        except Exception as e:
            logger.warning(f"JWT认证失败: {str(e)}")
            return AuthenticationResult.FAILED, None
    
    def authenticate_api_key(self, api_key: str) -> tuple[AuthenticationResult, Optional[AuthenticationContext]]:
        """API密钥认证（使用新的洋葱架构服务）"""
        try:
            # 使用新的洋葱架构API密钥服务
            api_key_service = get_service('api_key_service')
            
            # 执行API密钥认证
            api_key_info = api_key_service.authenticate_api_key(api_key)
            
            if api_key_info:
                context = AuthenticationContext(
                    user_id=str(api_key_info.user_id) if api_key_info.user_id else None,
                    username=f"api_key_{api_key_info.id.value}",
                    is_admin=False,
                    api_key_id=str(api_key_info.id.value),
                    token_type='api_key',
                    metadata={'api_key_name': api_key_info.name}
                )
                return AuthenticationResult.SUCCESS, context
            
            return AuthenticationResult.FAILED, None
            
        except Exception as e:
            logger.warning(f"API密钥认证失败: {str(e)}")
            return AuthenticationResult.FAILED, None
    
    def validate_admin_access(self, context: AuthenticationContext) -> bool:
        """验证管理员访问权限"""
        return context.is_admin if context else False


class RateLimitAuthorizationService(IAuthorizationService):
    """基于速率限制的授权服务实现"""
    
    def __init__(self, 
                 default_rate_limit: int = 100,  # 每分钟请求数
                 admin_rate_limit: int = 1000,   # 管理员每分钟请求数
                 window_size: int = 60):         # 时间窗口（秒）
        self.default_rate_limit = default_rate_limit
        self.admin_rate_limit = admin_rate_limit
        self.window_size = window_size
        
        # 使用滑动窗口记录请求
        self._request_windows: Dict[str, deque] = defaultdict(deque)
        self._blocked_users: Dict[str, datetime] = {}
    
    def authorize_request(self, context: AuthenticationContext, request: MiddlewareRequest) -> bool:
        """授权请求"""
        # 基本授权逻辑（可以根据需要扩展）
        if not context:
            return False
        
        # 检查用户是否被阻止
        user_key = self._get_user_key(context)
        if user_key in self._blocked_users:
            if datetime.now() < self._blocked_users[user_key]:
                return False
            else:
                # 解除阻止
                del self._blocked_users[user_key]
        
        return True
    
    def check_rate_limit(self, context: AuthenticationContext, request: MiddlewareRequest) -> bool:
        """检查速率限制"""
        if not context:
            return False
        
        user_key = self._get_user_key(context)
        current_time = time.time()
        
        # 获取用户的请求窗口
        request_window = self._request_windows[user_key]
        
        # 清理过期的请求记录
        while request_window and current_time - request_window[0] > self.window_size:
            request_window.popleft()
        
        # 确定速率限制
        rate_limit = self.admin_rate_limit if context.is_admin else self.default_rate_limit
        
        # 检查是否超过限制
        if len(request_window) >= rate_limit:
            # 阻止用户一段时间
            self._blocked_users[user_key] = datetime.now() + timedelta(minutes=5)
            logger.warning(f"用户 {user_key} 超过速率限制，被临时阻止")
            return False
        
        # 记录当前请求
        request_window.append(current_time)
        return True
    
    def _get_user_key(self, context: AuthenticationContext) -> str:
        """获取用户唯一标识"""
        if context.api_key_id:
            return f"api_key_{context.api_key_id}"
        elif context.user_id:
            return f"user_{context.user_id}"
        else:
            return f"unknown_{hash(str(context.metadata))}"


class StructuredLoggingService(ILoggingService):
    """结构化日志服务实现"""
    
    def __init__(self):
        self.request_logger = get_logger('middleware.request')
        self.response_logger = get_logger('middleware.response')
        self.error_logger = get_logger('middleware.error')
    
    def log_request(self, request: MiddlewareRequest, context: Optional[AuthenticationContext] = None) -> None:
        """记录请求日志"""
        log_data = {
            'timestamp': datetime.now().isoformat(),
            'method': request.method,
            'path': request.path,
            'remote_addr': request.remote_addr,
            'user_agent': request.user_agent,
            'query_params': request.query_params
        }
        
        if context:
            log_data.update({
                'user_id': context.user_id,
                'username': context.username,
                'is_admin': context.is_admin,
                'token_type': context.token_type,
                'api_key_id': context.api_key_id
            })
        
        self.request_logger.info(f"请求: {request.method} {request.path}", extra=log_data)
    
    def log_response(self, request: MiddlewareRequest, response: MiddlewareResponse, 
                    context: Optional[AuthenticationContext] = None) -> None:
        """记录响应日志"""
        log_data = {
            'timestamp': datetime.now().isoformat(),
            'method': request.method,
            'path': request.path,
            'status_code': response.status_code,
            'message': response.message,
            'remote_addr': request.remote_addr
        }
        
        if context:
            log_data.update({
                'user_id': context.user_id,
                'username': context.username,
                'token_type': context.token_type
            })
        
        if response.status_code >= 400:
            self.response_logger.warning(f"响应: {response.status_code} {response.message}", extra=log_data)
        else:
            self.response_logger.info(f"响应: {response.status_code} {response.message}", extra=log_data)
    
    def log_error(self, request: MiddlewareRequest, error: Exception, 
                 context: Optional[AuthenticationContext] = None) -> None:
        """记录错误日志"""
        log_data = {
            'timestamp': datetime.now().isoformat(),
            'method': request.method,
            'path': request.path,
            'error_type': type(error).__name__,
            'error_message': str(error),
            'remote_addr': request.remote_addr
        }
        
        if context:
            log_data.update({
                'user_id': context.user_id,
                'username': context.username,
                'token_type': context.token_type
            })
        
        self.error_logger.error(f"中间件错误: {str(error)}", extra=log_data, exc_info=True)


class CompositeAuthenticationService(IAuthenticationService):
    """组合认证服务，支持多种认证方式"""
    
    def __init__(self):
        self.jwt_service = JwtAuthenticationService()
    
    def authenticate_jwt(self, token: str) -> tuple[AuthenticationResult, Optional[AuthenticationContext]]:
        """JWT令牌认证"""
        return self.jwt_service.authenticate_jwt(token)
    
    def authenticate_api_key(self, api_key: str) -> tuple[AuthenticationResult, Optional[AuthenticationContext]]:
        """API密钥认证"""
        return self.jwt_service.authenticate_api_key(api_key)
    
    def validate_admin_access(self, context: AuthenticationContext) -> bool:
        """验证管理员访问权限"""
        return self.jwt_service.validate_admin_access(context)