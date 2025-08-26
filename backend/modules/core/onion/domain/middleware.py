"""中间件领域接口"""

from abc import ABC, abstractmethod
from typing import Any, Dict, Optional, Callable
from dataclasses import dataclass
from enum import Enum


class AuthenticationResult(Enum):
    """认证结果枚举"""
    SUCCESS = "success"
    FAILED = "failed"
    EXPIRED = "expired"
    INVALID_FORMAT = "invalid_format"
    INSUFFICIENT_PRIVILEGES = "insufficient_privileges"


@dataclass
class AuthenticationContext:
    """认证上下文"""
    user_id: Optional[str] = None
    username: Optional[str] = None
    is_admin: bool = False
    api_key_id: Optional[str] = None
    token_type: Optional[str] = None
    expires_at: Optional[int] = None
    metadata: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}


@dataclass
class MiddlewareRequest:
    """中间件请求上下文"""
    path: str
    method: str
    headers: Dict[str, str]
    query_params: Dict[str, str]
    body: Optional[Any] = None
    remote_addr: Optional[str] = None
    user_agent: Optional[str] = None


@dataclass
class MiddlewareResponse:
    """中间件响应"""
    status_code: int
    message: str
    data: Optional[Dict[str, Any]] = None
    headers: Optional[Dict[str, str]] = None


class IAuthenticationService(ABC):
    """认证服务接口"""
    
    @abstractmethod
    def authenticate_jwt(self, token: str) -> tuple[AuthenticationResult, Optional[AuthenticationContext]]:
        """JWT令牌认证"""
        pass
    
    @abstractmethod
    def authenticate_api_key(self, api_key: str) -> tuple[AuthenticationResult, Optional[AuthenticationContext]]:
        """API密钥认证"""
        pass
    
    @abstractmethod
    def validate_admin_access(self, context: AuthenticationContext) -> bool:
        """验证管理员访问权限"""
        pass


class IAuthorizationService(ABC):
    """授权服务接口"""
    
    @abstractmethod
    def authorize_request(self, context: AuthenticationContext, request: MiddlewareRequest) -> bool:
        """授权请求"""
        pass
    
    @abstractmethod
    def check_rate_limit(self, context: AuthenticationContext, request: MiddlewareRequest) -> bool:
        """检查速率限制"""
        pass


class ILoggingService(ABC):
    """日志服务接口"""
    
    @abstractmethod
    def log_request(self, request: MiddlewareRequest, context: Optional[AuthenticationContext] = None) -> None:
        """记录请求日志"""
        pass
    
    @abstractmethod
    def log_response(self, request: MiddlewareRequest, response: MiddlewareResponse, 
                    context: Optional[AuthenticationContext] = None) -> None:
        """记录响应日志"""
        pass
    
    @abstractmethod
    def log_error(self, request: MiddlewareRequest, error: Exception, 
                 context: Optional[AuthenticationContext] = None) -> None:
        """记录错误日志"""
        pass


class IMiddlewareHandler(ABC):
    """中间件处理器接口"""
    
    @abstractmethod
    def handle(self, request: MiddlewareRequest, next_handler: Callable) -> Any:
        """处理中间件逻辑"""
        pass
    
    @abstractmethod
    def get_priority(self) -> int:
        """获取中间件优先级（数字越小优先级越高）"""
        pass