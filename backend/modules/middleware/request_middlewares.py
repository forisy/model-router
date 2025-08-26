"""请求处理中间件

包含各种请求预处理中间件，如参数验证、大小检查、端点检测等。
"""

import time
import json
from typing import Dict, Any, List, Optional
from flask import request, g
from .base_middleware import RequestMiddleware, MiddlewareContext
from modules.utils.endpoint_utils import EndpointUtils


class RequestValidationMiddleware(RequestMiddleware):
    """请求验证中间件
    
    验证请求的基本格式和必要字段。
    """
    
    def __init__(self, required_fields: Optional[List[str]] = None):
        super().__init__("RequestValidation")
        self.required_fields = required_fields or ["model"]
        self.priority = 10  # 最高优先级
        
    def process_request(self, context: MiddlewareContext) -> MiddlewareContext:
        """验证请求数据"""
        request_id = context.get_shared_data("request_id", "N/A")
        
        try:
            self.logger.debug(f"开始请求验证 - 必填字段: {self.required_fields}")
            
            # 检查Content-Type
            content_type = context.request.content_type
            self.logger.debug(f"检查Content-Type: {content_type}")
            
            if content_type and 'application/json' not in content_type:
                self.logger.warning(f"不支持的Content-Type: {content_type}")
                context.set_error(f"不支持的Content-Type: {content_type}，请使用application/json", 400)
                return context
                
            # 获取JSON数据
            self.logger.debug(f"开始解析JSON数据")
            try:
                data = context.request.get_json()
                if data is None:
                    self.logger.error(f"请求体为空或不是有效的JSON格式")
                    context.set_error("请求体必须是有效的JSON格式", 400)
                    return context
                    
                self.logger.debug(f"JSON解析成功，数据键: {list(data.keys()) if isinstance(data, dict) else 'non-dict'}")
                
            except Exception as e:
                self.logger.error(f"JSON解析失败: {str(e)}")
                context.set_error(f"JSON解析失败: {str(e)}", 400)
                return context
                
            # 验证必填字段
            self.logger.debug(f"开始验证必填字段")
            missing_fields = []
            for field in self.required_fields:
                if field not in data or not data[field]:
                    missing_fields.append(field)
                    self.logger.debug(f"缺少必填字段: {field}")
                    
            if missing_fields:
                self.logger.warning(f"缺少必填字段: {', '.join(missing_fields)}")
                context.set_error(f"缺少必填字段: {', '.join(missing_fields)}", 400)
                return context
                
            # 将验证后的数据存储到上下文
            context.set_shared_data("request_data", data)
            model_name = data.get("model")
            context.set_shared_data("model_name", model_name)
            
            self.logger.info(f"请求验证通过 - 模型: {model_name}, 数据大小: {len(str(data))} 字符")
            return context
            
        except Exception as e:
            self.logger.error(f"请求验证过程中发生异常: {str(e)}")
            self.logger.exception(f"请求验证异常详情:")
            context.set_error(f"请求验证错误: {str(e)}", 500)
            return context


class RequestSizeMiddleware(RequestMiddleware):
    """请求大小检查中间件
    
    检查请求大小并设置相应的超时时间。
    """
    
    def __init__(self, max_size: int = 50 * 1024 * 1024):  # 50MB
        super().__init__("RequestSize")
        self.max_size = max_size
        self.priority = 20
        
    def process_request(self, context: MiddlewareContext) -> MiddlewareContext:
        """检查请求大小"""
        request_id = context.get_shared_data("request_id", "N/A")
        
        try:
            self.logger.debug(f"开始请求大小检查 - 最大限制: {self.max_size} bytes")
            
            # 检查Content-Length
            content_length = context.request.content_length
            self.logger.debug(f"Content-Length头: {content_length}")
            
            if content_length and content_length > self.max_size:
                size_mb = content_length / (1024 * 1024)
                max_mb = self.max_size / (1024 * 1024)
                self.logger.warning(f"请求内容过大: {content_length} bytes ({size_mb:.2f} MB)，最大允许: {self.max_size} bytes ({max_mb:.2f} MB)")
                context.set_error(
                    f"请求内容过大: {content_length} 字节，最大允许: {self.max_size} 字节", 
                    413
                )
                return context
                
            # 获取请求数据并计算大小
            data = context.get_shared_data("request_data")
            if data:
                self.logger.debug(f"开始计算请求数据实际大小")
                request_size = len(json.dumps(data, ensure_ascii=False))
                context.set_shared_data("request_size", request_size)
                
                size_mb = request_size / (1024 * 1024)
                self.logger.debug(f"请求数据实际大小: {request_size} bytes ({size_mb:.2f} MB)")
                
                # 根据请求大小设置超时时间
                if request_size > 10 * 1024 * 1024:  # 10MB
                    timeout = 180
                    self.logger.warning(f"大请求警告: {request_size} 字节 ({size_mb:.2f} MB)，设置超时: {timeout}秒")
                elif request_size > 5 * 1024 * 1024:  # 5MB
                    timeout = 120
                    self.logger.info(f"中等请求: {request_size} 字节 ({size_mb:.2f} MB)，设置超时: {timeout}秒")
                else:
                    timeout = 60  # 默认超时
                    self.logger.debug(f"普通请求: {request_size} 字节 ({size_mb:.2f} MB)，设置超时: {timeout}秒")
                    
                # 如果请求中没有指定超时时间，则使用计算的超时时间
                if "timeout" not in data:
                    data["timeout"] = timeout
                    context.set_shared_data("request_data", data)
                    self.logger.debug(f"自动设置超时时间: {timeout}秒")
                else:
                    self.logger.debug(f"使用用户指定的超时时间: {data['timeout']}秒")
                    
                context.set_shared_data("suggested_timeout", timeout)
                self.logger.info(f"请求大小检查完成 - 大小: {request_size} 字节 ({size_mb:.2f} MB)，建议超时: {timeout}秒")
            else:
                self.logger.debug(f"未找到请求数据，跳过大小计算")
                
            return context
            
        except Exception as e:
            self.logger.error(f"请求大小检查过程中发生异常: {str(e)}")
            self.logger.exception(f"请求大小检查异常详情:")
            context.set_error(f"请求大小检查错误: {str(e)}", 500)
            return context


class EndpointDetectionMiddleware(RequestMiddleware):
    """端点检测中间件
    
    检测请求的端点路径和API风格。
    """
    
    def __init__(self, api_prefixes: Optional[List[str]] = None, endpoint_styles: Optional[Dict[str, str]] = None):
        super().__init__("EndpointDetection")
        self.api_prefixes = api_prefixes or ["/api/v1", "/api", "/admin"]
        self.endpoint_styles = endpoint_styles or {
            "/chat/completions": "openai",
            "/messages": "anthropic",
            "/responses": "openai",
            "/v1beta/models/{model}:generateContent": "gemini",
            "/v1beta/models/{model}:streamGenerateContent": "gemini",
            "/embeddings": "openai",
            "/rerank": "openai",
            "/images/generations": "openai"
        }
        self.priority = 30
        

        
    def process_request(self, context: MiddlewareContext) -> MiddlewareContext:
        """检测端点信息"""
        request_id = context.get_shared_data("request_id", "N/A")
        
        try:
            request_url = context.request.path
            method = context.request.method
            
            self.logger.debug(f"开始端点检测 - {method} {request_url}")
            
            # 提取端点路径
            endpoint_path = EndpointUtils.strip_prefix(request_url, self.api_prefixes)
            self.logger.debug(f"去除前缀后的端点路径: {endpoint_path}")
            
            # 检测端点风格
            endpoint_style = EndpointUtils.detect_endpoint_style(endpoint_path, self.endpoint_styles)
            self.logger.debug(f"检测到端点风格: {endpoint_style}")
            
            # 检测端点类型
            endpoint_type = "unknown"
            endpoint_category = "api"
            
            if "/chat/completions" in endpoint_path:
                endpoint_type = "chat"
                endpoint_category = "ai"
                self.logger.debug(f"检测到聊天完成端点")
            elif "/completions" in endpoint_path:
                endpoint_type = "completion"
                endpoint_category = "ai"
                self.logger.debug(f"检测到文本完成端点")
            elif "/embeddings" in endpoint_path:
                endpoint_type = "embedding"
                endpoint_category = "ai"
                self.logger.debug(f"检测到嵌入向量端点")
            elif "/models" in endpoint_path:
                endpoint_type = "models"
                endpoint_category = "meta"
                self.logger.debug(f"检测到模型列表端点")
            elif "/health" in endpoint_path:
                endpoint_type = "health"
                endpoint_category = "system"
                self.logger.debug(f"检测到健康检查端点")
            elif "/ready" in endpoint_path:
                endpoint_type = "readiness"
                endpoint_category = "system"
                self.logger.debug(f"检测到就绪检查端点")
            elif "/images/generations" in endpoint_path:
                endpoint_type = "image_generation"
                endpoint_category = "ai"
                self.logger.debug(f"检测到图像生成端点")
            elif "/rerank" in endpoint_path:
                endpoint_type = "rerank"
                endpoint_category = "ai"
                self.logger.debug(f"检测到重排序端点")
            else:
                self.logger.warning(f"未知端点类型: {endpoint_path}")
            
            # 检测是否为流式请求
            data = context.get_shared_data("request_data", {})
            is_stream = "stream" in request_url.lower() or data.get('stream', False)
            
            if is_stream:
                self.logger.debug(f"检测到流式请求")
            else:
                self.logger.debug(f"检测到非流式请求")
            
            # 存储端点信息到上下文
            context.set_shared_data("endpoint_path", endpoint_path)
            context.set_shared_data("endpoint_style", endpoint_style)
            context.set_shared_data("endpoint_type", endpoint_type)
            context.set_shared_data("endpoint_category", endpoint_category)
            context.set_shared_data("is_stream", is_stream)
            context.set_shared_data("original_url", request_url)
            context.set_shared_data("request_method", method)
            
            # 将端点信息添加到请求数据中
            if data:
                data['_endpoint_url'] = endpoint_path
                data['_endpoint_style'] = endpoint_style
                data['_endpoint_type'] = endpoint_type
                data['_endpoint_category'] = endpoint_category
                if is_stream:
                    data['stream'] = True
                context.set_shared_data("request_data", data)
                self.logger.debug(f"端点信息已添加到请求数据")
                
            # 记录端点检测结果
            if endpoint_category == "ai":
                self.logger.info(
                    f"AI端点检测完成 - {method} {endpoint_path} -> {endpoint_type} ({endpoint_style}), 流式: {is_stream}"
                )
            else:
                self.logger.info(
                    f"端点检测完成 - {method} {endpoint_path} -> {endpoint_type} ({endpoint_category}), 流式: {is_stream}"
                )
            
            return context
            
        except Exception as e:
            self.logger.error(f"端点检测过程中发生异常: {str(e)}")
            self.logger.exception(f"端点检测异常详情:")
            context.set_error(f"端点检测错误: {str(e)}", 500)
            return context


class RequestLoggingMiddleware(RequestMiddleware):
    """请求日志中间件
    
    记录请求的详细信息。
    """
    
    def __init__(self, log_request_body: bool = False):
        super().__init__("RequestLogging")
        self.log_request_body = log_request_body
        self.priority = 40
        
    def process_request(self, context: MiddlewareContext) -> MiddlewareContext:
        """记录请求信息"""
        request_id = context.get_shared_data("request_id", "N/A")
        
        try:
            self.logger.debug(f"开始请求日志记录")
            
            # 获取请求基本信息
            method = context.request.method
            path = context.request.path
            remote_addr = context.request.remote_addr or "unknown"
            user_agent = context.request.headers.get('User-Agent', 'Unknown')
            content_type = context.request.content_type or "unknown"
            content_length = context.request.content_length or 0
            
            # 获取请求数据和端点信息
            data = context.get_shared_data("request_data", {})
            model_name = data.get("model", "unknown")
            endpoint_type = context.get_shared_data("endpoint_type", "unknown")
            endpoint_category = context.get_shared_data("endpoint_category", "api")
            is_stream = context.get_shared_data("is_stream", False)
            
            # 获取请求头信息
            auth_header = "present" if context.request.headers.get('Authorization') else "missing"
            accept_header = context.request.headers.get('Accept', 'unknown')
            
            # 记录详细的请求信息
            self.logger.info(
                f"请求开始 - {method} {path} | "
                f"端点: {endpoint_type}({endpoint_category}) | "
                f"模型: {model_name} | "
                f"流式: {is_stream} | "
                f"IP: {remote_addr}"
            )
            
            # 记录请求头和技术细节
            self.logger.debug(
                f"请求详情 - "
                f"Content-Type: {content_type} | "
                f"Content-Length: {content_length} | "
                f"Accept: {accept_header} | "
                f"Auth: {auth_header} | "
                f"UA: {user_agent[:100]}{'...' if len(user_agent) > 100 else ''}"
            )
            
            # 如果是AI端点，记录更多详细信息
            if endpoint_category == "ai" and data:
                messages_count = 0
                if "messages" in data and isinstance(data["messages"], list):
                    messages_count = len(data["messages"])
                    
                temperature = data.get("temperature", "default")
                max_tokens = data.get("max_tokens", "default")
                
                self.logger.info(
                    f"AI请求参数 - "
                    f"消息数: {messages_count} | "
                    f"温度: {temperature} | "
                    f"最大令牌: {max_tokens}"
                )
            
            # 可选：记录请求体（仅在调试模式下）
            if self.log_request_body and data:
                # 隐藏敏感信息
                safe_data = {k: v for k, v in data.items() if k not in ['api_key', 'authorization']}
                self.logger.debug(f"请求体: {json.dumps(safe_data, ensure_ascii=False, indent=2)}")
            
            # 存储请求开始时间和日志标记
            start_time = time.time()
            context.set_shared_data("request_start_time", start_time)
            context.set_shared_data("request_logged", True)
            
            self.logger.debug(f"请求日志记录完成")
            return context
            
        except Exception as e:
            self.logger.error(f"请求日志记录过程中发生异常: {str(e)}")
            self.logger.exception(f"请求日志记录异常详情:")
            # 即使日志记录失败，也不应该阻止请求继续处理
            return context
    
    def process_response(self, context: MiddlewareContext) -> MiddlewareContext:
        """记录响应信息"""
        request_id = context.get_shared_data("request_id", "N/A")
        
        try:
            self.logger.debug(f"开始响应日志记录")
            
            # 计算请求处理时间
            start_time = context.get_shared_data("request_start_time")
            duration = 0
            if start_time:
                duration = time.time() - start_time
                context.set_shared_data("request_duration", duration)
            
            # 获取响应信息
            status_code = getattr(context.response, 'status_code', 'unknown')
            content_length = 0
            content_type = "unknown"
            
            if hasattr(context.response, 'headers'):
                content_length = context.response.headers.get('Content-Length', 0)
                content_type = context.response.headers.get('Content-Type', 'unknown')
            
            # 获取端点和模型信息
            endpoint_type = context.get_shared_data("endpoint_type", "unknown")
            endpoint_category = context.get_shared_data("endpoint_category", "api")
            model_name = context.get_shared_data("model_name", "unknown")
            is_stream = context.get_shared_data("is_stream", False)
            
            # 记录基本响应信息
            self.logger.info(
                f"请求完成 - "
                f"状态: {status_code} | "
                f"耗时: {duration:.3f}s | "
                f"端点: {endpoint_type} | "
                f"模型: {model_name} | "
                f"流式: {is_stream}"
            )
            
            # 记录响应技术细节
            self.logger.debug(
                f"响应详情 - "
                f"Content-Type: {content_type} | "
                f"Content-Length: {content_length} | "
                f"Duration: {duration:.6f}s"
            )
            
            # 根据状态码记录不同级别的日志
            if status_code >= 500:
                self.logger.error(f"服务器错误响应: {status_code}")
            elif status_code >= 400:
                self.logger.warning(f"客户端错误响应: {status_code}")
            elif status_code >= 300:
                self.logger.info(f"重定向响应: {status_code}")
            else:
                self.logger.debug(f"成功响应: {status_code}")
            
            # 性能警告
            if duration > 30:
                self.logger.warning(
                    f"请求处理时间过长: {duration:.3f}s (>{30}s) - "
                    f"端点: {endpoint_type}, 模型: {model_name}"
                )
            elif duration > 10:
                self.logger.info(
                    f"请求处理时间较长: {duration:.3f}s (>{10}s) - "
                    f"端点: {endpoint_type}, 模型: {model_name}"
                )
            
            # AI端点特殊处理
            if endpoint_category == "ai":
                # 记录AI请求的性能指标
                if duration > 5:
                    self.logger.info(f"AI请求完成 - 模型: {model_name}, 耗时: {duration:.3f}s")
                
                # 如果有错误，记录更多上下文
                if status_code >= 400:
                    error_msg = context.get_error()
                    if error_msg:
                        self.logger.error(f"AI请求失败 - 错误: {error_msg}")
            
            self.logger.debug(f"响应日志记录完成")
            return context
            
        except Exception as e:
            self.logger.error(f"响应日志记录过程中发生异常: {str(e)}")
            self.logger.exception(f"响应日志记录异常详情:")
            # 即使日志记录失败，也不应该影响响应
            return context


class RequestMetricsMiddleware(RequestMiddleware):
    """请求指标中间件
    
    收集请求的性能指标。
    """
    
    def __init__(self):
        super().__init__("RequestMetrics")
        self.priority = 50
        self.request_count = 0
        
    def process_request(self, context: MiddlewareContext) -> MiddlewareContext:
        """开始收集请求指标"""
        request_id = context.get_shared_data("request_id", "N/A")
        
        try:
            self.logger.debug(f"开始收集请求指标")
            
            # 记录请求开始时间
            start_time = time.time()
            context.set_shared_data("metrics_start_time", start_time)
            
            # 获取请求信息
            endpoint_type = context.get_shared_data("endpoint_type", "unknown")
            endpoint_category = context.get_shared_data("endpoint_category", "api")
            model_name = context.get_shared_data("model_name", "unknown")
            is_stream = context.get_shared_data("is_stream", False)
            request_method = context.get_shared_data("request_method", "unknown")
            
            # 增加请求计数
            self.request_count += 1
            current_count = self.request_count
            
            # 记录详细的请求指标
            metrics = {
                "request_id": request_id,  # 添加唯一的 request_id
                "request_time": start_time,
                "request_number": current_count,
                "method": context.request.method,
                "path": context.request.path,
                "user_agent": context.request.headers.get("User-Agent", ""),
                "content_length": context.request.content_length or 0,
                "model_name": model_name,
                "endpoint_type": endpoint_type,
                "endpoint_category": endpoint_category,
                "endpoint_style": context.get_shared_data("endpoint_style"),
                "is_stream": is_stream,
                "remote_addr": context.request.remote_addr or "unknown"
            }
            
            context.set_shared_data("request_metrics", metrics)
            context.set_shared_data("request_number", current_count)  # 确保 request_number 也存储到上下文中
            context.set_shared_data("metrics_enabled", True)
            
            # 记录指标收集开始
            self.logger.info(
                f"指标收集开始 - "
                f"请求ID: {request_id} | "
                f"请求#{current_count} | "
                f"端点: {endpoint_type}({endpoint_category}) | "
                f"方法: {request_method} | "
                f"模型: {model_name} | "
                f"流式: {is_stream}"
            )
            
            # 如果是AI端点，记录特殊指标
            if endpoint_category == "ai":
                self.logger.debug(f"AI端点指标收集 - 模型: {model_name}")
            
            return context
            
        except Exception as e:
            self.logger.error(f"请求指标收集过程中发生异常: {str(e)}")
            self.logger.exception(f"请求指标收集异常详情:")
            return context
    
    def process_response(self, context: MiddlewareContext) -> MiddlewareContext:
        """完成指标收集"""
        request_id = context.get_shared_data("request_id", "N/A")
        
        try:
            self.logger.debug(f"完成指标收集")
            
            # 计算请求处理时间
            start_time = context.get_shared_data("metrics_start_time")
            if start_time:
                duration = time.time() - start_time
                context.set_shared_data("request_duration", duration)
                
                # 更新指标
                metrics = context.get_shared_data("request_metrics", {})
                metrics.update({
                    "response_time": time.time(),
                    "duration": duration,
                    "status_code": getattr(context.response, 'status_code', 'unknown'),
                    "request_id": request_id  # 添加 request_id 到指标中
                })
                
                context.set_shared_data("request_metrics", metrics)
                
                # 记录性能指标
                request_number = context.get_shared_data("request_number", 0)
                endpoint_type = context.get_shared_data("endpoint_type", "unknown")
                model_name = context.get_shared_data("model_name", "unknown")
                
                self.logger.info(
                    f"指标收集完成 - "
                    f"请求ID: {request_id} | "
                    f"请求#{request_number} | "
                    f"耗时: {duration:.3f}s | "
                    f"端点: {endpoint_type} | "
                    f"模型: {model_name}"
                )
                
                # 性能警告
                if duration > 30:
                    self.logger.warning(
                        f"性能警告 - 请求处理时间过长: {duration:.3f}s"
                    )
                
            return context
            
        except Exception as e:
            self.logger.error(f"响应指标收集过程中发生异常: {str(e)}")
            self.logger.exception(f"响应指标收集异常详情:")
            return context