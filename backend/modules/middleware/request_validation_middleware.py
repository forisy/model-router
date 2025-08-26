"""通用请求验证中间件

处理JSON数据验证、必填字段检查等通用请求验证逻辑。
"""

import logging
from typing import Dict, Any, List, Optional
from flask import request
from modules.middleware.base_middleware import BaseMiddleware, MiddlewareContext


class RequestDataValidationMiddleware(BaseMiddleware):
    """请求数据验证中间件
    
    负责验证JSON请求数据和必填字段检查。
    """
    
    def __init__(self):
        super().__init__("RequestDataValidation")
        self.priority = 20  # 在基础验证之后执行
        
    def process_request(self, context: MiddlewareContext) -> MiddlewareContext:
        """处理请求数据验证"""
        try:
            # 获取JSON数据
            json_data = request.get_json()
            
            # 存储原始JSON数据到上下文
            context.set_shared_data('json_data', json_data)
            context.set_shared_data('has_json_data', json_data is not None)
            
            # 检查是否需要验证必填字段
            required_fields = context.get_shared_data('required_fields')
            if required_fields and json_data:
                self._validate_required_fields(json_data, required_fields)
                context.set_shared_data('validation_passed', True)
            
            self.logger.debug(f"请求数据验证完成，有JSON数据: {json_data is not None}")
            return context
            
        except Exception as e:
            self.logger.error(f"请求数据验证失败: {str(e)}")
            context.set_error(f"请求数据验证失败: {str(e)}", 400)
            return context
    
    def _validate_required_fields(self, data: Dict[str, Any], required_fields: List[str]):
        """验证必填字段
        
        Args:
            data: 请求数据
            required_fields: 必填字段列表
            
        Raises:
            ValueError: 当缺少必填字段时
        """
        if not data:
            raise ValueError("缺少请求数据")
        
        missing_fields = []
        for field in required_fields:
            if field not in data or not data[field]:
                missing_fields.append(field)
        
        if missing_fields:
            raise ValueError(f"缺少必填字段: {', '.join(missing_fields)}")


class RequestSizeValidationMiddleware(BaseMiddleware):
    """请求大小验证中间件
    
    检查请求大小并设置相应的处理参数。
    """
    
    def __init__(self, max_size_mb: int = 50):
        super().__init__("RequestSizeValidation")
        self.priority = 25
        self.max_size_mb = max_size_mb
        self.max_size_bytes = max_size_mb * 1024 * 1024
        
    def process_request(self, context: MiddlewareContext) -> MiddlewareContext:
        """处理请求大小验证"""
        try:
            # 获取请求数据
            json_data = context.get_shared_data('json_data')
            
            if json_data:
                # 计算请求大小
                request_size = len(str(json_data))
                context.set_shared_data('request_size', request_size)
                
                # 检查请求大小限制
                if request_size > self.max_size_bytes:
                    raise ValueError(f"请求大小 {request_size} 字节超过限制 {self.max_size_bytes} 字节")
                
                # 根据请求大小设置处理参数
                if request_size > 5 * 1024 * 1024:  # 5MB
                    context.set_shared_data('is_large_request', True)
                    context.set_shared_data('suggested_timeout', 300)  # 5分钟
                elif request_size > 1024 * 1024:  # 1MB
                    context.set_shared_data('is_medium_request', True)
                    context.set_shared_data('suggested_timeout', 120)  # 2分钟
                else:
                    context.set_shared_data('is_small_request', True)
                    context.set_shared_data('suggested_timeout', 60)   # 1分钟
                
                self.logger.debug(f"请求大小验证完成: {request_size} 字节")
            else:
                context.set_shared_data('request_size', 0)
                context.set_shared_data('is_small_request', True)
                context.set_shared_data('suggested_timeout', 30)
            
            return context
            
        except Exception as e:
            self.logger.error(f"请求大小验证失败: {str(e)}")
            context.set_error(f"请求大小验证失败: {str(e)}", 413)  # Payload Too Large
            return context


class RequestContentTypeMiddleware(BaseMiddleware):
    """请求内容类型验证中间件
    
    验证请求的Content-Type是否符合要求。
    """
    
    def __init__(self, allowed_types: Optional[List[str]] = None):
        super().__init__("RequestContentType")
        self.priority = 15
        self.allowed_types = allowed_types or ['application/json']
        
    def process_request(self, context: MiddlewareContext) -> MiddlewareContext:
        """处理内容类型验证"""
        try:
            content_type = request.content_type
            
            # 存储内容类型信息
            context.set_shared_data('content_type', content_type)
            
            # 如果有数据但内容类型不匹配，给出警告
            if request.data and content_type:
                # 检查内容类型是否在允许列表中
                is_allowed = any(allowed_type in content_type for allowed_type in self.allowed_types)
                
                if not is_allowed:
                    self.logger.warning(f"不支持的内容类型: {content_type}，允许的类型: {self.allowed_types}")
                    # 不直接报错，让后续中间件处理
                
                context.set_shared_data('content_type_valid', is_allowed)
            else:
                context.set_shared_data('content_type_valid', True)
            
            self.logger.debug(f"内容类型验证完成: {content_type}")
            return context
            
        except Exception as e:
            self.logger.error(f"内容类型验证失败: {str(e)}")
            context.set_error(f"内容类型验证失败: {str(e)}", 400)
            return context