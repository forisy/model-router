"""中间件管理器

负责管理和协调中间件的注册、配置和执行。
"""

from modules.utils.global_logger import get_logger
from typing import Dict, List, Optional, Callable, Any
from flask import Request, Response, jsonify
from .base_middleware import BaseMiddleware, MiddlewareChain, MiddlewareContext


class MiddlewareManager:
    """中间件管理器
    
    提供中间件的注册、配置和执行管理功能。
    """
    
    def __init__(self):
        self.logger = get_logger('middleware.manager')
        self.chains: Dict[str, MiddlewareChain] = {}
        self.global_chain = MiddlewareChain()
        self.middleware_registry: Dict[str, BaseMiddleware] = {}
        
    def register_middleware(self, middleware: BaseMiddleware, chain_name: str = "global"):
        """注册中间件到指定链
        
        Args:
            middleware: 中间件实例
            chain_name: 链名称，默认为全局链
        """
        # 注册到中间件注册表
        self.middleware_registry[middleware.name] = middleware
        
        # 添加到指定链
        if chain_name == "global":
            self.global_chain.add_middleware(middleware)
        else:
            if chain_name not in self.chains:
                self.chains[chain_name] = MiddlewareChain()
            self.chains[chain_name].add_middleware(middleware)
            
        self.logger.info(f"注册中间件 {middleware.name} 到链 {chain_name}")
        
    def unregister_middleware(self, middleware_name: str, chain_name: str = "global"):
        """从指定链中注销中间件"""
        if chain_name == "global":
            self.global_chain.remove_middleware(middleware_name)
        elif chain_name in self.chains:
            self.chains[chain_name].remove_middleware(middleware_name)
            
        # 从注册表中移除
        if middleware_name in self.middleware_registry:
            del self.middleware_registry[middleware_name]
            
        self.logger.info(f"注销中间件 {middleware_name} 从链 {chain_name}")
        
    def get_middleware(self, middleware_name: str) -> Optional[BaseMiddleware]:
        """获取中间件实例"""
        return self.middleware_registry.get(middleware_name)
        
    def enable_middleware(self, middleware_name: str):
        """启用中间件"""
        middleware = self.get_middleware(middleware_name)
        if middleware:
            middleware.set_enabled(True)
            self.logger.info(f"启用中间件: {middleware_name}")
        else:
            self.logger.warning(f"未找到中间件: {middleware_name}")
            
    def disable_middleware(self, middleware_name: str):
        """禁用中间件"""
        middleware = self.get_middleware(middleware_name)
        if middleware:
            middleware.set_enabled(False)
            self.logger.info(f"禁用中间件: {middleware_name}")
        else:
            self.logger.warning(f"未找到中间件: {middleware_name}")
            
    def get_chain(self, chain_name: str = "global") -> MiddlewareChain:
        """获取中间件链"""
        if chain_name == "global":
            return self.global_chain
        return self.chains.get(chain_name, MiddlewareChain())
        
    def process_request(self, request: Request, chain_name: str = "global") -> MiddlewareContext:
        """处理请求通过中间件链
        
        Args:
            request: Flask请求对象
            chain_name: 使用的中间件链名称
            
        Returns:
            处理后的中间件上下文
        """
        context = MiddlewareContext(request)
        chain = self.get_chain(chain_name)
        
        self.logger.debug(f"开始处理请求，使用链: {chain_name}")
        context = chain.execute_request_chain(context)
        
        return context
        
    def process_response(self, context: MiddlewareContext, chain_name: str = "global") -> MiddlewareContext:
        """处理响应通过中间件链
        
        Args:
            context: 中间件上下文
            chain_name: 使用的中间件链名称
            
        Returns:
            处理后的中间件上下文
        """
        chain = self.get_chain(chain_name)
        
        self.logger.debug(f"开始处理响应，使用链: {chain_name}")
        context = chain.execute_response_chain(context)
        
        return context
        
    def create_error_response(self, context: MiddlewareContext) -> Response:
        """根据上下文中的错误创建错误响应"""
        if not context.has_errors():
            return jsonify({"error": "未知错误"}), 500
            
        # 使用第一个错误作为主要错误
        primary_error = context.errors[0]
        error_response = {
            "error": primary_error["message"],
            "code": primary_error["code"]
        }
        
        # 如果有多个错误，添加详细信息
        if len(context.errors) > 1:
            error_response["details"] = [
                {"message": err["message"], "code": err["code"]} 
                for err in context.errors[1:]
            ]
            
        return jsonify(error_response), primary_error["code"]
        
    def execute_with_middleware(self, 
                              request: Request, 
                              handler: Callable[[MiddlewareContext], Any],
                              chain_name: str = "global") -> Response:
        """执行带中间件的请求处理
        
        Args:
            request: Flask请求对象
            handler: 业务处理函数
            chain_name: 中间件链名称
            
        Returns:
            Flask响应对象
        """
        try:
            # 处理请求中间件
            context = self.process_request(request, chain_name)
            
            # 如果请求处理中有错误，直接返回错误响应
            if context.has_errors() or not context.should_continue:
                return self.create_error_response(context)
                
            # 执行业务逻辑
            try:
                result = handler(context)
                
                # 如果结果是Response对象，直接设置到context
                if isinstance(result, Response):
                    context.response = result
                else:
                    # 否则创建JSON响应
                    context.response = jsonify(result) if result is not None else jsonify({})
                    
            except Exception as e:
                self.logger.error(f"业务处理失败: {str(e)}")
                context.set_error(f"业务处理错误: {str(e)}", 500)
                return self.create_error_response(context)
                
            # 处理响应中间件
            context = self.process_response(context, chain_name)
            
            # 如果响应处理中有错误，返回错误响应
            if context.has_errors():
                return self.create_error_response(context)
                
            # 对于流式响应，确保不进行额外的处理，直接返回
            if context.response and hasattr(context.response, 'direct_passthrough') and context.response.direct_passthrough:
                return context.response
                
            return context.response or jsonify({})
            
        except Exception as e:
            self.logger.error(f"中间件执行失败: {str(e)}")
            return jsonify({"error": f"中间件执行错误: {str(e)}"}), 500
            
    def list_all_middlewares(self) -> Dict[str, List[str]]:
        """列出所有链中的中间件"""
        result = {
            "global": self.global_chain.list_middlewares()
        }
        
        for chain_name, chain in self.chains.items():
            result[chain_name] = chain.list_middlewares()
            
        return result
        
    def get_middleware_status(self) -> Dict[str, Dict[str, Any]]:
        """获取所有中间件的状态信息"""
        status = {}
        
        for name, middleware in self.middleware_registry.items():
            status[name] = {
                "enabled": middleware.is_enabled(),
                "priority": middleware.priority,
                "class": middleware.__class__.__name__
            }
            
        return status
    
    def set_chain_context(self, chain_name: str, key: str, value: Any):
        """设置中间件链的上下文数据
        
        Args:
            chain_name: 中间件链名称
            key: 上下文键
            value: 上下文值
        """
        if not hasattr(self, '_chain_contexts'):
            self._chain_contexts = {}
        
        if chain_name not in self._chain_contexts:
            self._chain_contexts[chain_name] = {}
            
        self._chain_contexts[chain_name][key] = value
        self.logger.debug(f"设置链 {chain_name} 上下文: {key} = {value}")
    
    def get_chain_context(self, chain_name: str, key: str, default: Any = None) -> Any:
        """获取中间件链的上下文数据
        
        Args:
            chain_name: 中间件链名称
            key: 上下文键
            default: 默认值
            
        Returns:
            上下文值
        """
        if not hasattr(self, '_chain_contexts'):
            return default
            
        return self._chain_contexts.get(chain_name, {}).get(key, default)
    
    def execute_chain(self, chain_name: str, context: 'MiddlewareContext') -> 'MiddlewareContext':
        """执行指定的中间件链
        
        Args:
            chain_name: 中间件链名称
            context: 中间件上下文
            
        Returns:
            处理后的上下文
        """
        # 获取链的上下文数据并合并到当前上下文
        chain_context = getattr(self, '_chain_contexts', {}).get(chain_name, {})
        for key, value in chain_context.items():
            if not context.get_shared_data(key):
                context.set_shared_data(key, value)
        
        # 执行请求处理链
        if chain_name in self.chains:
            context = self.chains[chain_name].execute_request_chain(context)
        else:
            self.logger.warning(f"中间件链 {chain_name} 不存在")
            
        return context


# 全局中间件管理器实例
_middleware_manager = None


def get_middleware_manager() -> MiddlewareManager:
    """获取全局中间件管理器实例"""
    global _middleware_manager
    if _middleware_manager is None:
        _middleware_manager = MiddlewareManager()
    return _middleware_manager


def init_middleware_manager() -> MiddlewareManager:
    """初始化中间件管理器"""
    global _middleware_manager
    _middleware_manager = MiddlewareManager()
    return _middleware_manager