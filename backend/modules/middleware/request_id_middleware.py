"""请求ID中间件

为每个请求生成唯一的request_id，并将其添加到请求上下文和日志中。"""

import time
from typing import Optional
from flask import request, g
from .base_middleware import RequestMiddleware, MiddlewareContext
from ..utils.request_id_manager import request_id_manager, generate_request_id
from ..utils.global_logger import get_logger


class RequestIdMiddleware(RequestMiddleware):
    """请求ID中间件
    
    为每个请求生成唯一的request_id，并将其添加到请求上下文和日志中。
    """
    
    def __init__(self):
        super().__init__("RequestId")
        self.priority = 5  # 最高优先级，确保在所有其他中间件之前执行
        self.logger = get_logger('middleware.RequestId')
        
    def process_request(self, context: MiddlewareContext) -> MiddlewareContext:
        """生成并设置请求ID"""
        try:
            # 尝试从请求头获取request_id
            request_id = (
                context.request.headers.get('X-Request-ID') or
                context.request.headers.get('X-Request-Id') or
                context.request.headers.get('Request-ID') or
                context.request.headers.get('Request-Id')
            )
            
            # 如果没有，则生成一个新的
            if not request_id:
                request_id = generate_request_id()
                self.logger.debug(f"生成新的请求ID: {request_id}")
            else:
                self.logger.debug(f"使用客户端提供的请求ID: {request_id}")
                
            # 确保 request_id 被设置到 Flask 的 g 对象中（无论是生成的还是客户端提供的）
            request_id_manager.set_request_id(request_id)
                
            # 将request_id存储到上下文
            context.set_shared_data("request_id", request_id)
            
            # 记录请求开始时间
            request_start_time = time.time()
            context.set_shared_data("request_start_time", request_start_time)
            
            # 记录请求基本信息
            self.logger.info(
                f"请求开始 - 方法: {context.request.method}, "
                f"路径: {context.request.path}, IP: {context.request.remote_addr}, "
                f"User-Agent: {context.request.headers.get('User-Agent', 'N/A')[:100]}"
            )
            
            return context
            
        except Exception as e:
            # 确保即使出错也有request_id
            if 'request_id' not in locals():
                request_id = generate_request_id()
                context.set_shared_data("request_id", request_id)
                
            self.logger.error(f"生成请求ID失败: {str(e)}")
            # 即使生成request_id失败，也不应该阻止请求处理
            return context
    
    def process_response(self, context: MiddlewareContext) -> MiddlewareContext:
        """处理响应，记录请求完成信息并添加Request-ID响应头"""
        try:
            # 获取request_id并添加到响应头
            request_id = context.get_shared_data("request_id")
            if request_id and context.response:
                # 添加Request-ID到响应头
                if hasattr(context.response, 'headers'):
                    context.response.headers['X-Request-ID'] = request_id
                    self.logger.debug(f"已添加Request-ID响应头: {request_id}")
            
            request_start_time = context.get_shared_data("request_start_time")
            
            if request_start_time:
                request_duration = time.time() - request_start_time
                context.set_shared_data("request_duration", request_duration)
                
                # 记录请求完成信息
                status_code = getattr(context.response, 'status_code', 'N/A') if context.response else 'N/A'
                self.logger.info(
                    f"请求完成 - 状态码: {status_code}, "
                    f"耗时: {request_duration:.4f}秒"
                )
                
                # 如果请求耗时过长，记录警告
                if request_duration > 10.0:  # 10秒
                    self.logger.warning(
                        f"请求耗时过长: {request_duration:.4f}秒"
                    )
            
            return context
            
        except Exception as e:
            self.logger.error(f"处理响应时出错: {str(e)}")
            return context