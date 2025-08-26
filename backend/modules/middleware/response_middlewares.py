"""响应处理中间件

包含各种响应后处理中间件，如格式化、错误处理、性能监控等。
"""

import time
import json
from typing import Dict, Any, Optional
from flask import Response, jsonify
from .base_middleware import ResponseMiddleware, MiddlewareContext


class ResponseFormattingMiddleware(ResponseMiddleware):
    """响应格式化中间件
    
    统一响应格式和结构，但聊天端点保持原始供应商输出格式。
    """
    
    def __init__(self):
        super().__init__("ResponseFormatting")
        self.priority = 100
        
    def process_response(self, context: MiddlewareContext) -> MiddlewareContext:
        """格式化响应"""
        try:
            if not context.response:
                return context
                
            # 如果是流式响应，不进行格式化
            if context.get_shared_data("is_stream", False):
                self.logger.debug("跳过流式响应格式化")
                return context
                
            # 检查是否为聊天端点，如果是则跳过格式化以保持原始供应商输出
            if self._is_chat_endpoint(context):
                self.logger.debug("跳过聊天端点响应格式化，保持原始供应商输出")
                # 仅添加必要的安全头部
                if isinstance(context.response, Response):
                    self._add_security_headers(context.response)
                return context
                
            # 对非聊天端点进行标准化格式化
            formatted_response = self._format_standard_response(context)
            if formatted_response:
                context.response = formatted_response
                
            self.logger.debug("响应格式化完成")
            return context
            
        except Exception as e:
            self.logger.error(f"响应格式化失败: {str(e)}")
            return context
            
    def _is_chat_endpoint(self, context: MiddlewareContext) -> bool:
        """检查是否为聊天端点"""
        endpoint_path = context.get_shared_data("endpoint_path", "")
        request_path = context.request.path if context.request else ""
        
        # 检查常见的聊天端点路径
        chat_patterns = [
            "/chat/completions",
            "/messages",
            '/responses',
            '/generateContent',
            '/streamGenerateContent',
            '/embeddings',
            '/rerank',
            '/images/generations'
        ]
        
        for pattern in chat_patterns:
            if pattern in endpoint_path or pattern in request_path:
                return True
                
        return False
        
    def _format_standard_response(self, context: MiddlewareContext):
        """格式化标准响应（非聊天端点）"""
        try:
            response = context.response
            
            # 如果已经是Response对象
            if isinstance(response, Response):
                # 尝试获取JSON数据进行标准化
                try:
                    json_data = response.get_json()
                    if json_data and isinstance(json_data, dict):
                        # 应用标准响应格式
                        formatted_data = self._apply_standard_format(json_data, context)
                        new_response = jsonify(formatted_data)
                        new_response.status_code = response.status_code
                        # 复制原有响应的头部
                        for header, value in response.headers.items():
                            new_response.headers[header] = value
                        self._add_standard_headers(new_response)
                        return new_response
                    else:
                        # 无法解析JSON，保持原样但添加头部
                        self._add_standard_headers(response)
                        return response
                except:
                    # JSON解析失败，保持原样但添加头部
                    self._add_standard_headers(response)
                    return response
            else:
                # 不是Response对象，应用标准格式后转换
                if isinstance(response, dict):
                    formatted_data = self._apply_standard_format(response, context)
                    new_response = jsonify(formatted_data)
                    self._add_standard_headers(new_response)
                    return new_response
                else:
                    # 其他类型，直接转换为JSON响应
                    new_response = jsonify(response)
                    self._add_standard_headers(new_response)
                    return new_response
                    
        except Exception as e:
            self.logger.error(f"标准响应格式化失败: {str(e)}")
            return None
            
    def _apply_standard_format(self, data: dict, context: MiddlewareContext) -> dict:
        """应用标准响应格式"""
        # 如果数据已经包含标准字段，则不重复包装
        if self._is_already_formatted(data):
            return data
            
        # 检查是否为错误响应
        if "error" in data or "message" in data:
            return self._format_error_response(data, context)
            
        # 检查是否为分页响应
        if "pagination" in data or ("data" in data and "total" in data):
            return self._format_pagination_response(data, context)
            
        # 标准成功响应格式
        return {
            "success": True,
            "data": data,
            "timestamp": time.time(),
            "request_id": context.get_shared_data("request_id")
        }
        
    def _is_already_formatted(self, data: dict) -> bool:
        """检查响应是否已经格式化"""
        # 检查是否包含标准格式的关键字段组合
        # 更严格的检测逻辑：需要包含success字段或者error字段+timestamp字段的组合
        has_success = "success" in data
        has_error_with_timestamp = "error" in data and "timestamp" in data
        has_standard_structure = has_success or has_error_with_timestamp
        
        # 如果包含标准结构，进一步检查是否为完整的格式化响应
        if has_standard_structure:
            return True
            
        # 检查是否为分页响应格式（包含data和pagination字段）
        if "data" in data and "pagination" in data:
            return True
            
        # 检查是否为简单的错误响应（只有error或message字段）
        error_only_fields = ["error", "message", "code"]
        if len(data) <= 3 and any(field in data for field in error_only_fields):
            # 这种情况认为是未格式化的错误响应，需要进一步处理
            return False
            
        return False
        
    def _format_error_response(self, data: dict, context: MiddlewareContext) -> dict:
        """格式化错误响应"""
        return {
            "success": False,
            "error": data.get("error", "Unknown error"),
            "message": data.get("message", data.get("error", "Unknown error")),
            "code": data.get("code", "UNKNOWN_ERROR"),
            "timestamp": time.time(),
            "request_id": context.get_shared_data("request_id"),
            "path": context.request.path if context.request else None
        }
        
    def _format_pagination_response(self, data: dict, context: MiddlewareContext) -> dict:
        """格式化分页响应"""
        return {
            "success": True,
            "data": data.get("data", []),
            "pagination": data.get("pagination", {}),
            "timestamp": time.time(),
            "request_id": context.get_shared_data("request_id")
        }
            
    def _add_standard_headers(self, response: Response):
        """添加标准响应头"""
        self._add_security_headers(response)
        # 添加API版本信息
        response.headers['X-API-Version'] = '1.0'
        
    def _add_security_headers(self, response: Response):
        """添加安全响应头"""
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['X-Frame-Options'] = 'DENY'
        response.headers['X-XSS-Protection'] = '1; mode=block'


class ResponseLoggingMiddleware(ResponseMiddleware):
    """响应日志中间件
    
    记录响应的详细信息和性能指标。
    """
    
    def __init__(self, log_response_body: bool = False):
        super().__init__("ResponseLogging")
        self.log_response_body = log_response_body
        self.priority = 110
        
    def process_response(self, context: MiddlewareContext) -> MiddlewareContext:
        """记录响应信息"""
        try:
            # 计算处理时间
            start_time = context.get_shared_data("request_start_time")
            if start_time:
                process_time = time.time() - start_time
                context.set_shared_data("process_time", process_time)
            else:
                process_time = 0
                
            # 获取请求信息
            model_name = context.get_shared_data("model_name")
            endpoint_path = context.get_shared_data("endpoint_path")
            request_size = context.get_shared_data("request_size", 0)
            
            # 获取响应信息
            status_code = getattr(context.response, 'status_code', 200) if context.response else 200
            response_size = 0
            
            # 对于流式响应，跳过获取响应大小以避免消费整个流
            is_stream = context.get_shared_data("is_stream", False)
            if not is_stream and context.response and hasattr(context.response, 'get_data'):
                try:
                    response_data = context.response.get_data()
                    response_size = len(response_data) if response_data else 0
                except:
                    response_size = 0
            elif is_stream:
                response_size = -1  # 标记为流式响应，无法获取大小
                    
            # 记录响应日志
            self.logger.info(
                f"响应完成 - 模型: {model_name}, 端点: {endpoint_path}, "
                f"状态: {status_code}, 耗时: {process_time:.4f}秒, "
                f"请求大小: {request_size} 字节, 响应大小: {response_size} 字节"
            )
            
            # 可选：记录响应体（仅在调试模式下且非流式响应）
            if (self.log_response_body and 
                not context.get_shared_data("is_stream", False) and 
                context.response and 
                hasattr(context.response, 'get_json')):
                try:
                    response_json = context.response.get_json()
                    if response_json:
                        self.logger.debug(f"响应体: {json.dumps(response_json, ensure_ascii=False, indent=2)}")
                except:
                    pass
                    
            return context
            
        except Exception as e:
            self.logger.error(f"响应日志记录失败: {str(e)}")
            return context


class ResponseMetricsMiddleware(ResponseMiddleware):
    """响应指标中间件
    
    收集和记录响应的性能指标。
    """
    
    def __init__(self):
        super().__init__("ResponseMetrics")
        self.priority = 120
        
    def process_response(self, context: MiddlewareContext) -> MiddlewareContext:
        """收集响应指标"""
        try:
            # 获取请求指标
            request_metrics = context.get_shared_data("request_metrics", {})
            
            # 计算响应指标
            process_time = context.get_shared_data("process_time", 0)
            status_code = getattr(context.response, 'status_code', 200) if context.response else 200
            
            response_metrics = {
                "response_time": time.time(),
                "process_time": process_time,
                "status_code": status_code,
                "success": 200 <= status_code < 400,
                "response_size": 0
            }
            
            # 获取响应大小（对于流式响应，跳过以避免消费整个流）
            is_stream = context.get_shared_data("is_stream", False)
            if not is_stream and context.response and hasattr(context.response, 'get_data'):
                try:
                    response_data = context.response.get_data()
                    response_metrics["response_size"] = len(response_data) if response_data else 0
                except:
                    pass
            elif is_stream:
                response_metrics["response_size"] = -1  # 标记为流式响应，无法获取大小
                    
            # 合并请求和响应指标
            full_metrics = {**request_metrics, **response_metrics}
            context.set_shared_data("full_metrics", full_metrics)
            
            # 记录性能指标
            self.logger.debug(f"性能指标: {full_metrics}")
            
            # 如果处理时间过长，记录警告
            if process_time > 30:  # 30秒
                self.logger.warning(
                    f"请求处理时间过长: {process_time:.4f}秒, 模型: {request_metrics.get('model_name')}"
                )
            elif process_time > 10:  # 10秒
                self.logger.info(
                    f"请求处理时间较长: {process_time:.4f}秒, 模型: {request_metrics.get('model_name')}"
                )
                
            return context
            
        except Exception as e:
            self.logger.error(f"响应指标收集失败: {str(e)}")
            return context


class ErrorHandlingMiddleware(ResponseMiddleware):
    """错误处理中间件
    
    统一处理和格式化错误响应。
    """
    
    def __init__(self):
        super().__init__("ErrorHandling")
        self.priority = 90  # 较高优先级，在其他响应中间件之前执行
        
    def process_response(self, context: MiddlewareContext) -> MiddlewareContext:
        """处理错误响应"""
        try:
            # 检查是否有错误
            if context.has_errors():
                error_response = self._create_error_response(context)
                context.response = error_response
                
            # 检查响应状态码
            elif context.response and hasattr(context.response, 'status_code'):
                status_code = context.response.status_code
                if status_code >= 400:
                    self._enhance_error_response(context)
                    
            return context
            
        except Exception as e:
            self.logger.error(f"错误处理失败: {str(e)}")
            # 创建一个基本的错误响应
            context.response = jsonify({
                "error": "内部服务器错误",
                "message": "处理请求时发生未知错误"
            }), 500
            return context
            
    def _create_error_response(self, context: MiddlewareContext) -> Response:
        """创建错误响应"""
        if not context.has_errors():
            return jsonify({"error": "未知错误"}), 500
            
        # 使用第一个错误作为主要错误
        primary_error = context.errors[0]
        
        error_data = {
            "error": primary_error["message"],
            "code": primary_error["code"],
            "timestamp": time.time(),
            "path": context.request.path
        }
        
        # 添加请求ID（如果有）
        request_id = context.get_shared_data("request_id")
        if request_id:
            error_data["request_id"] = request_id
            
        # 如果有多个错误，添加详细信息
        if len(context.errors) > 1:
            error_data["details"] = [
                {"message": err["message"], "code": err["code"]} 
                for err in context.errors[1:]
            ]
            
        return jsonify(error_data), primary_error["code"]
        
    def _enhance_error_response(self, context: MiddlewareContext):
        """增强现有的错误响应"""
        try:
            if not context.response:
                return
                
            # 尝试获取响应数据
            response_data = None
            if hasattr(context.response, 'get_json'):
                try:
                    response_data = context.response.get_json()
                except:
                    pass
                    
            if response_data and isinstance(response_data, dict):
                # 添加时间戳和路径信息
                if "timestamp" not in response_data:
                    response_data["timestamp"] = time.time()
                if "path" not in response_data:
                    response_data["path"] = context.request.path
                    
                # 重新创建响应
                context.response = jsonify(response_data), context.response.status_code
                
        except Exception as e:
            self.logger.error(f"增强错误响应失败: {str(e)}")


class CacheControlMiddleware(ResponseMiddleware):
    """缓存控制中间件
    
    设置适当的缓存控制头。
    """
    
    def __init__(self):
        super().__init__("CacheControl")
        self.priority = 130
        
    def process_response(self, context: MiddlewareContext) -> MiddlewareContext:
        """设置缓存控制头"""
        try:
            if not context.response:
                return context
                
            # 对于AI模型响应，通常不应该缓存
            context.response.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate'
            context.response.headers['Pragma'] = 'no-cache'
            context.response.headers['Expires'] = '0'
            
            self.logger.debug("设置缓存控制头")
            return context
            
        except Exception as e:
            self.logger.error(f"设置缓存控制头失败: {str(e)}")
            return context


class CORSMiddleware(ResponseMiddleware):
    """CORS中间件
    
    处理跨域请求。
    """
    
    def __init__(self, allowed_origins: Optional[list] = None):
        super().__init__("CORS")
        self.allowed_origins = allowed_origins or ["*"]
        self.priority = 140
        
    def process_response(self, context: MiddlewareContext) -> MiddlewareContext:
        """设置CORS头"""
        try:
            if not context.response:
                return context
                
            # 设置CORS头
            origin = context.request.headers.get('Origin')
            if origin and ("*" in self.allowed_origins or origin in self.allowed_origins):
                context.response.headers['Access-Control-Allow-Origin'] = origin
            elif "*" in self.allowed_origins:
                context.response.headers['Access-Control-Allow-Origin'] = "*"
                
            context.response.headers['Access-Control-Allow-Methods'] = 'GET, POST, PUT, DELETE, OPTIONS'
            context.response.headers['Access-Control-Allow-Headers'] = 'Content-Type, Authorization, X-API-Key'
            context.response.headers['Access-Control-Max-Age'] = '86400'
            
            self.logger.debug("设置CORS头")
            return context
            
        except Exception as e:
            self.logger.error(f"设置CORS头失败: {str(e)}")
            return context