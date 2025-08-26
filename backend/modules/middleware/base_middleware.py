"""中间件基础类和接口定义

提供中间件的抽象基类和通用接口。
"""

from modules.utils.global_logger import get_logger
from abc import ABC, abstractmethod
from typing import Any, Dict, Optional, Callable
from flask import Request, Response, g, has_request_context


class MiddlewareContext:
    """中间件上下文
    
    在中间件链中传递的上下文对象，包含请求、响应和共享数据。
    """
    
    def __init__(self, request: Request, data: Optional[Dict[str, Any]] = None):
        self.request = request
        self.response: Optional[Response] = None
        self.data: Dict[str, Any] = data or {}  # 中间件间共享的数据
        self.errors: list = []  # 错误收集
        self.metadata: Dict[str, Any] = {}  # 元数据
        self.should_continue = True  # 是否继续执行后续中间件
        
    def set_error(self, error: str, code: int = 400, stop_execution: bool = True):
        """设置错误并可选择停止执行"""
        self.errors.append({"message": error, "code": code})
        if stop_execution:
            self.should_continue = False
            
    def get_shared_data(self, key: str, default: Any = None) -> Any:
        """获取共享数据"""
        return self.data.get(key, default)
        
    def set_shared_data(self, key: str, value: Any):
        """设置共享数据"""
        self.data[key] = value
        
    def has_errors(self) -> bool:
        """检查是否有错误"""
        return len(self.errors) > 0
        
    def get_request_id(self) -> str:
        """获取请求ID
        
        Returns:
            请求ID字符串，如果未找到则返回'N/A'
        """
        # 优先从Flask的g对象获取
        if has_request_context():
            request_id = getattr(g, 'request_id', None)
            if request_id:
                return request_id
        
        # 从共享数据中获取
        return self.get_shared_data('request_id', 'N/A')
        
    def set_request_id(self, request_id: str):
        """设置请求ID
        
        Args:
            request_id: 请求ID字符串
        """
        # 同时设置到Flask的g对象和共享数据中
        if has_request_context():
            g.request_id = request_id
        self.set_shared_data('request_id', request_id)
        
    def format_log_with_request_id(self, message: str) -> str:
        """格式化日志消息，包含请求ID
        
        Args:
            message: 原始日志消息
            
        Returns:
            包含请求ID的格式化日志消息
        """
        request_id = self.get_request_id()
        return f"[{request_id}] {message}"


class BaseMiddleware(ABC):
    """中间件基类
    
    所有中间件都应该继承此类并实现相应的方法。
    """
    
    def __init__(self, name: str = None):
        self.name = name or self.__class__.__name__
        self.logger = get_logger(f'middleware.{self.name}')
        self.enabled = True
        self.priority = 100  # 优先级，数字越小优先级越高
        
    def is_enabled(self) -> bool:
        """检查中间件是否启用"""
        return self.enabled
        
    def set_enabled(self, enabled: bool):
        """设置中间件启用状态"""
        self.enabled = enabled
        
    @abstractmethod
    def process_request(self, context: MiddlewareContext) -> MiddlewareContext:
        """处理请求
        
        Args:
            context: 中间件上下文
            
        Returns:
            更新后的上下文
        """
        pass
        
    def process_response(self, context: MiddlewareContext) -> MiddlewareContext:
        """处理响应（可选实现）
        
        Args:
            context: 中间件上下文
            
        Returns:
            更新后的上下文
        """
        return context
        
    def handle_error(self, context: MiddlewareContext, error: Exception) -> MiddlewareContext:
        """处理错误（可选实现）
        
        Args:
            context: 中间件上下文
            error: 异常对象
            
        Returns:
            更新后的上下文
        """
        request_id = context.get_request_id()
        self.logger.error(f"[{request_id}] 中间件 {self.name} 处理错误: {str(error)}")
        context.set_error(f"中间件错误: {str(error)}", 500)
        return context
        
    def log_with_request_id(self, context: MiddlewareContext, level: str, message: str):
        """使用请求ID记录日志
        
        Args:
            context: 中间件上下文
            level: 日志级别 ('debug', 'info', 'warning', 'error')
            message: 日志消息
        """
        request_id = context.get_request_id()
        formatted_message = f"[{request_id}] {message}"
        
        log_method = getattr(self.logger, level.lower(), self.logger.info)
        log_method(formatted_message)
        
    def get_request_id_from_context(self, context: MiddlewareContext) -> str:
        """从上下文获取请求ID
        
        Args:
            context: 中间件上下文
            
        Returns:
            请求ID字符串
        """
        return context.get_request_id()
        
    def set_request_id_to_context(self, context: MiddlewareContext, request_id: str):
        """设置请求ID到上下文
        
        Args:
            context: 中间件上下文
            request_id: 请求ID字符串
        """
        context.set_request_id(request_id)
        
    def __str__(self):
        return f"<{self.__class__.__name__}(name={self.name}, enabled={self.enabled}, priority={self.priority})>"


class RequestMiddleware(BaseMiddleware):
    """请求处理中间件基类
    
    专门用于处理请求的中间件。
    """
    
    def __init__(self, name: str = None):
        super().__init__(name)
        self.priority = 50  # 请求中间件默认优先级较高


class ResponseMiddleware(BaseMiddleware):
    """响应处理中间件基类
    
    专门用于处理响应的中间件。
    """
    
    def __init__(self, name: str = None):
        super().__init__(name)
        self.priority = 150  # 响应中间件默认优先级较低
        
    def process_request(self, context: MiddlewareContext) -> MiddlewareContext:
        """响应中间件通常不处理请求"""
        return context


class MiddlewareChain:
    """中间件链
    
    管理和执行中间件链。
    """
    
    def __init__(self):
        self.middlewares: list[BaseMiddleware] = []
        self.logger = get_logger('middleware.chain')
        
    def add_middleware(self, middleware: BaseMiddleware):
        """添加中间件"""
        if not isinstance(middleware, BaseMiddleware):
            raise TypeError("中间件必须继承自BaseMiddleware")
            
        self.middlewares.append(middleware)
        # 按优先级排序
        self.middlewares.sort(key=lambda m: m.priority)
        self.logger.info(f"添加中间件: {middleware}")
        
    def remove_middleware(self, middleware_name: str):
        """移除中间件"""
        self.middlewares = [m for m in self.middlewares if m.name != middleware_name]
        self.logger.info(f"移除中间件: {middleware_name}")
        
    def get_enabled_middlewares(self) -> list[BaseMiddleware]:
        """获取启用的中间件列表"""
        return [m for m in self.middlewares if m.is_enabled()]
        
    def execute_request_chain(self, context: MiddlewareContext) -> MiddlewareContext:
        """执行请求处理链"""
        enabled_middlewares = self.get_enabled_middlewares()
        request_id = context.get_request_id()
        
        self.logger.debug(f"[{request_id}] 执行请求链，中间件数量: {len(enabled_middlewares)}")
        
        for middleware in enabled_middlewares:
            if not context.should_continue:
                self.logger.debug(f"[{request_id}] 中间件链在 {middleware.name} 处停止执行")
                break
                
            try:
                self.logger.debug(f"[{request_id}] 执行中间件: {middleware.name}")
                context = middleware.process_request(context)
            except Exception as e:
                self.logger.error(f"[{request_id}] 中间件 {middleware.name} 执行失败: {str(e)}")
                self.logger.exception(f"[{request_id}] 中间件 {middleware.name} 详细错误信息:")
                context = middleware.handle_error(context, e)
                
        self.logger.debug(f"[{request_id}] 请求链执行完成")
        return context
        
    def execute_response_chain(self, context: MiddlewareContext) -> MiddlewareContext:
        """执行响应处理链（逆序）"""
        enabled_middlewares = self.get_enabled_middlewares()
        # 响应处理按相反顺序执行
        enabled_middlewares.reverse()
        request_id = context.get_request_id()
        
        self.logger.debug(f"[{request_id}] 执行响应链，中间件数量: {len(enabled_middlewares)}")
        
        for middleware in enabled_middlewares:
            try:
                self.logger.debug(f"[{request_id}] 执行响应中间件: {middleware.name}")
                context = middleware.process_response(context)
            except Exception as e:
                self.logger.error(f"[{request_id}] 响应中间件 {middleware.name} 执行失败: {str(e)}")
                self.logger.exception(f"[{request_id}] 响应中间件 {middleware.name} 详细错误信息:")
                context = middleware.handle_error(context, e)
                
        self.logger.debug(f"[{request_id}] 响应链执行完成")
        return context
        
    def list_middlewares(self) -> list[str]:
        """列出所有中间件名称"""
        return [m.name for m in self.middlewares]