from typing import Dict, Any, Union, Tuple, Generator, Optional
import requests
from flask import Response, jsonify, stream_with_context
import json

from .response_classifier import ResponseType, ResponseClassifier
from .usage_extractor import UsageDataExtractor
from modules.utils.performance_monitor import PerformanceMonitor
from modules.core.container import get_service
from .transformers.factory import TransformerFactory
from .transformers.style_manager import style_manager
from modules.utils.global_config import global_config

from modules.utils.global_logger import get_logger

logger = get_logger('models.response_handler')

class ResponseHandlerResult:
    """响应处理结果"""
    def __init__(self, response: Response, usage_data: Optional[Dict[str, Any]] = None):
        self.response = response
        self.usage_data = usage_data

class BaseResponseHandler:
    """基础响应处理器"""
    
    def __init__(self, usage_extractor: UsageDataExtractor):
        self.usage_extractor = usage_extractor
    
    def handle(self, response, model_name: str = None, provider_name: str = None, 
               mode: str = "standard", original_model_name: str = None) -> ResponseHandlerResult:
        """处理响应"""
        raise NotImplementedError
    
    def _detect_mode_from_request(self, request_data: Dict[str, Any]) -> str:
        """
        通过分析请求参数自动识别模式
        :param request_data: 请求数据
        :return: 识别出的模式 ("standard" 或 "thinking")
        """
        from modules.utils.endpoint_utils import ModeDetectionUtils
        return ModeDetectionUtils.detect_mode_from_request(request_data)

class DictResponseHandler(BaseResponseHandler):
    """字典响应处理器"""
    
    def __init__(self, usage_extractor: UsageDataExtractor, provider_name: str = None, model_name: str = None, 
                 endpoint_style: str = "openai", provider_style: str = "openai"):
        super().__init__(usage_extractor)
        self.provider_name = provider_name
        self.model_name = model_name
        self.endpoint_style = endpoint_style or global_config.get_default_endpoint_style()
        
        # 检查全局配置是否启用转换器
        if not global_config.is_transformers_enabled():
            logger.info("转换器功能已被全局配置禁用")
            self.provider_transformer = None
            self.endpoint_transformer = None
            self.needs_transformation = False
            return
        
        # 使用StyleManager获取实际的提供商风格
        actual_provider_style = style_manager.get_provider_style(provider_name)
        
        # 创建两个转换器
        self.provider_transformer = TransformerFactory.create_transformer(provider_name, actual_provider_style)
        self.endpoint_transformer = TransformerFactory.create_transformer(provider_name, self.endpoint_style)
        
        # 使用StyleManager判断是否需要转换
        self.needs_transformation = style_manager.should_transform(self.endpoint_style, actual_provider_style)
    
    @PerformanceMonitor.monitor_function
    def handle(self, response: Dict[str, Any], model_name: str = None, provider_name: str = None, 
               mode: str = "standard", original_model_name: str = None) -> ResponseHandlerResult:
        """处理字典响应"""
        # 应用响应转换：provider_style → 内部格式 → endpoint_style
        if self.needs_transformation and global_config.is_transformers_enabled():
            # 第一步：将provider_style响应转换为内部格式
            actual_model_name = model_name or original_model_name or ''
            internal_response = self.provider_transformer.response_to_internal_format(response, actual_model_name)
            logger.debug(f"第一步转换完成，provider_style → 内部格式: {response} → {internal_response}")
            
            # 第二步：将内部格式转换为endpoint_style响应
            transformed_response = self.endpoint_transformer.response_from_internal_format(internal_response, actual_model_name)
            logger.debug(f"第二步转换完成，内部格式 → endpoint_style: {internal_response} → {transformed_response}")
        else:
            transformed_response = response
            
        # 提取用量数据
        usage_data = None
        if model_name and provider_name:
            usage_data = self.usage_extractor.extract_usage_data_from_dict(transformed_response)
        
        flask_response = jsonify(transformed_response)
        return ResponseHandlerResult(flask_response, usage_data)

class StreamResponseHandler(BaseResponseHandler):
    """流式响应处理器"""
    
    def __init__(self, usage_extractor: UsageDataExtractor, provider_name: str = None, model_name: str = None,
                 endpoint_style: str = "openai", provider_style: str = "openai"):
        super().__init__(usage_extractor)
        self.provider_name = provider_name
        self.model_name = model_name
        self.endpoint_style = endpoint_style or global_config.get_default_endpoint_style()
        
        # 检查全局配置是否启用转换器
        if not global_config.is_transformers_enabled():
            logger.info("转换器功能已被全局配置禁用")
            self.provider_transformer = None
            self.endpoint_transformer = None
            self.needs_transformation = False
            return
        
        # 使用StyleManager获取实际的提供商风格
        actual_provider_style = style_manager.get_provider_style(provider_name)
        
        # 创建两个转换器
        self.provider_transformer = TransformerFactory.create_transformer(provider_name, actual_provider_style)
        self.endpoint_transformer = TransformerFactory.create_transformer(provider_name, self.endpoint_style)
        
        # 使用StyleManager判断是否需要转换
        self.needs_transformation = style_manager.should_transform(self.endpoint_style, actual_provider_style)
    
    def handle(self, response: Tuple[Generator[bytes, None, None], str], model_name: str = None, provider_name: str = None, 
               mode: str = "standard", original_model_name: str = None) -> ResponseHandlerResult:
        """处理流式响应"""
        generator_obj, content_type = response
        
        # 设置流式响应的通用头部
        headers = {
            'Cache-Control': 'no-cache',
            'X-Accel-Buffering': 'no',  # 禁用Nginx缓冲
            'Connection': 'keep-alive',
            'Transfer-Encoding': 'chunked'  # 明确指定使用分块传输编码
        }
        
        if 'text/event-stream' in content_type:
            headers['Content-Type'] = 'text/event-stream'
        
        # 包装生成器以提取和记录用量数据
        wrapped_generator = self._wrap_stream_generator_with_usage_recording(
            generator_obj, model_name, provider_name, mode, original_model_name
        )
        
        flask_response = Response(
            stream_with_context(wrapped_generator),
            headers=headers,
            content_type=content_type,
            direct_passthrough=True  # 禁用Flask的响应缓冲，直接传递给WSGI服务器
        )
        # 流式响应不返回初始用量数据，用量数据在流处理过程中记录
        return ResponseHandlerResult(flask_response, None)
    
    def _wrap_stream_generator_with_usage_recording(self, generator_obj: Generator, model_name: str, provider_name: str, 
                                                   mode: str, original_model_name: str) -> Generator[bytes, None, None]:
        """包装流式生成器以提取和记录用量数据"""
        usage_data = None
        try:
            for chunk in generator_obj:
                # 应用响应转换（如果适用）
                chunk = self._transform_chunk_if_needed(chunk, model_name)
                
                # 提取用量数据
                if model_name and provider_name and chunk:
                    extracted_usage = self.usage_extractor.extract_usage_data_from_sse_chunk(chunk)
                    if extracted_usage:
                        usage_data = extracted_usage
                yield chunk
            
            # 在流结束时记录用量数据
            if usage_data and model_name and provider_name:
                self._record_usage_data(usage_data, model_name, provider_name, mode, original_model_name)
                
        except Exception as e:
            logger.error(f"流式生成器处理异常: {str(e)}")
            raise

    def _transform_chunk_if_needed(self, chunk: bytes, model_name: str) -> bytes:
        """如果需要，转换数据块"""
        # 合并条件检查，减少嵌套
        if not chunk or not self.needs_transformation or not global_config.is_transformers_enabled():
            return chunk
            
        # 只对SSE数据块进行转换
        if not chunk.startswith(b'data:'):
            return chunk
            
        try:
            # 提取JSON数据
            data_content = chunk[5:].strip().decode('utf-8')
            if not data_content or data_content == '[DONE]':
                return chunk
                
            json_data = json.loads(data_content)
            # 转换响应数据：将provider_style转换为endpoint_style
            # 先转换为内部格式，再转换为端点格式
            model_name_to_use = model_name or self.model_name or ""
            internal_data = self.provider_transformer.response_to_internal_format(json_data, model_name_to_use)
            transformed_data = self.endpoint_transformer.response_from_internal_format(internal_data, model_name_to_use)
            # 重新序列化为SSE格式
            return f"data: {json.dumps(transformed_data, ensure_ascii=False)}\n\n".encode('utf-8')
        except (json.JSONDecodeError, UnicodeDecodeError):
            # 如果不是有效的JSON，保持原始数据
            return chunk

    def _record_usage_data(self, usage_data: Dict[str, Any], model_name: str, provider_name: str, 
                          mode: str, original_model_name: str = None):
        """
        记录用量数据的通用方法
        
        :param usage_data: 用量数据
        :param model_name: 模型名称
        :param provider_name: 提供商名称
        :param mode: 使用模式
        :param original_model_name: 原始模型名称（用于虚拟模型追踪）
        """
        try:
            # 直接访问全局用量服务变量
            import sys
            import os
            # 添加项目根目录到Python路径
            project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
            if project_root not in sys.path:
                sys.path.append(project_root)
            
            # 导入全局变量
            usage_service = get_service('usage_application_service')
            if usage_service:
                # 从usage_data中提取各个参数
                prompt_tokens = usage_data.get('prompt_tokens', 0)
                completion_tokens = usage_data.get('completion_tokens', 0)
                total_tokens = usage_data.get('total_tokens', 0)
                cached_tokens = usage_data.get('cached_tokens', 0)
                audio_tokens = usage_data.get('audio_tokens', 0)
                reasoning_tokens = usage_data.get('reasoning_tokens', 0)
                
                # 检查是否为虚拟模型请求
                if original_model_name and original_model_name.startswith("virtual/") and original_model_name != model_name:
                    virtual_model_name = original_model_name
                    actual_model_name = model_name
                    usage_service.record_usage(
                        model_name=actual_model_name,
                        virtual_model_name=virtual_model_name,
                        provider_id=provider_name,
                        prompt_tokens=prompt_tokens,
                        completion_tokens=completion_tokens,
                        total_tokens=total_tokens,
                        cached_tokens=cached_tokens,
                        audio_tokens=audio_tokens,
                        reasoning_tokens=reasoning_tokens,
                        mode=mode
                    )
                else:
                    usage_service.record_usage(
                        model_name=model_name,
                        provider_id=provider_name,
                        prompt_tokens=prompt_tokens,
                        completion_tokens=completion_tokens,
                        total_tokens=total_tokens,
                        cached_tokens=cached_tokens,
                        audio_tokens=audio_tokens,
                        reasoning_tokens=reasoning_tokens,
                        mode=mode
                    )
        except Exception as e:
            logger.error(f"记录用量数据失败: {str(e)}")

class HttpResponseHandler(BaseResponseHandler):
    """HTTP响应处理器"""
    
    def __init__(self, usage_extractor: UsageDataExtractor, provider_name: str = None, model_name: str = None,
                 endpoint_style: str = "openai", provider_style: str = "openai"):
        super().__init__(usage_extractor)
        self.provider_name = provider_name
        self.model_name = model_name
        self.endpoint_style = endpoint_style
        
        # 使用StyleManager获取实际的提供商风格
        actual_provider_style = style_manager.get_provider_style(provider_name)
        
        # 创建两个转换器
        self.provider_transformer = TransformerFactory.create_transformer(provider_name, actual_provider_style)
        self.endpoint_transformer = TransformerFactory.create_transformer(provider_name, endpoint_style)
        
        # 使用StyleManager判断是否需要转换
        self.needs_transformation = style_manager.should_transform(endpoint_style, actual_provider_style)
    
    def handle(self, response: requests.Response, model_name: str = None, provider_name: str = None, 
               mode: str = "standard", original_model_name: str = None) -> ResponseHandlerResult:
        """处理HTTP响应"""
        try:
            original_content_type = response.headers.get('Content-Type', '')
            usage_data = None
            
            # 处理SSE流式响应
            if 'text/event-stream' in original_content_type:
                flask_response = self._handle_sse_response(response, model_name, provider_name, mode, original_model_name)
                return ResponseHandlerResult(flask_response, None)
            
            # 处理普通HTTP响应
            return self._handle_regular_response(response, model_name, provider_name)
            
        finally:
            if not response.closed:
                response.close()
    
    def _handle_sse_response(self, response: requests.Response, model_name: str = None, provider_name: str = None, 
                            mode: str = "standard", original_model_name: str = None) -> Response:
        """处理SSE响应"""
        headers = {
            'Cache-Control': 'no-cache',
            'X-Accel-Buffering': 'no',  # 禁用Nginx缓冲
            'Connection': 'keep-alive',
            'Content-Type': 'text/event-stream',
            'Transfer-Encoding': 'chunked'  # 明确指定使用分块传输编码
        }
        
        def stream_generator():
            usage_data = None
            try:
                for line in response.iter_lines():
                    if line:
                        # 应用响应转换（如果适用）
                        if self.response_transformer and line.startswith(b'data:'):
                            try:
                                # 提取JSON数据
                                data_content = line[5:].strip().decode('utf-8')
                                if data_content and data_content != '[DONE]':
                                    json_data = json.loads(data_content)
                                    # 转换响应数据：将provider_style转换为endpoint_style
                                    # 先转换为内部格式，再转换为端点格式
                                    internal_data = self.provider_transformer.response_to_internal_format(json_data, model_name or self.model_name or "")
                                    transformed_data = self.endpoint_transformer.response_from_internal_format(internal_data, model_name or self.model_name or "")
                                    # 重新序列化为SSE格式
                                    line = f"data: {json.dumps(transformed_data, ensure_ascii=False)}".encode('utf-8')
                            except (json.JSONDecodeError, UnicodeDecodeError):
                                # 如果不是有效的JSON，保持原始数据
                                pass
                        
                        # 提取用量数据
                        if model_name and provider_name and line:
                            extracted_usage = self.usage_extractor.extract_usage_data_from_sse_chunk(line)
                            if extracted_usage:
                                usage_data = extracted_usage
                        yield line + b'\n'
                    else:
                        yield b'\n'
                
                # 在流结束时记录用量数据
                if usage_data and model_name and provider_name:
                    self._record_usage_data(usage_data, model_name, provider_name, mode, original_model_name)
                        
            except Exception as e:
                error_msg = f'{"error": "{str(e)}"}'
                yield f"data: {error_msg}\n\n".encode('utf-8')
            finally:
                response.close()
        
        return Response(
            stream_with_context(stream_generator()),
            headers=headers,
            status=response.status_code,
            direct_passthrough=True  # 禁用Flask的响应缓冲，直接传递给WSGI服务器
        )
    
    def _handle_regular_response(self, response: requests.Response, model_name: str, provider_name: str) -> ResponseHandlerResult:
        """处理普通HTTP响应"""
        # 过滤掉不安全的头部
        safe_headers = {}
        excluded_headers = {
            'content-encoding', 'content-length', 'transfer-encoding',
            'connection', 'keep-alive', 'proxy-authenticate',
            'proxy-authorization', 'te', 'trailers', 'upgrade',
            'host', 'authorization'
        }
        
        for name, value in response.headers.items():
            if name.lower() not in excluded_headers:
                safe_headers[name] = value
        
        content = response.content
        usage_data = None
        
        # 如果是JSON响应，尝试提取用量数据
        content_type = response.headers.get('Content-Type', '')
        if 'application/json' in content_type and model_name and provider_name:
            try:
                json_data = json.loads(content.decode('utf-8'))
                # 应用响应转换：provider_style → 内部格式 → endpoint_style
                if self.needs_transformation:
                    # 第一步：将provider_style响应转换为内部格式
                    internal_data = self.provider_transformer.response_to_internal_format(json_data, model_name)
                    logger.debug(f"第一步转换完成，provider_style → 内部格式: {json_data} → {internal_data}")
                    
                    # 第二步：将内部格式转换为endpoint_style响应
                    transformed_data = self.endpoint_transformer.response_from_internal_format(internal_data, model_name)
                    logger.debug(f"第二步转换完成，内部格式 → endpoint_style: {internal_data} → {transformed_data}")
                    
                    # 重新序列化转换后的数据
                    content = json.dumps(transformed_data, ensure_ascii=False).encode('utf-8')
                    # 重新提取用量数据
                    usage_data = self.usage_extractor.extract_usage_data_from_dict(transformed_data)
                else:
                    usage_data = self.usage_extractor.extract_usage_data_from_dict(json_data)
            except Exception:
                pass  # 如果解析失败，忽略用量数据提取
        
        flask_response = Response(
            response=content,
            status=response.status_code,
            headers=safe_headers,
            mimetype=content_type or 'application/octet-stream'
        )
        return ResponseHandlerResult(flask_response, usage_data)

class ResponseHandlerFactory:
    """响应处理器工厂"""
    
    def __init__(self):
        self.usage_extractor = UsageDataExtractor()
        self._handlers = {}
    
    def get_handler(self, response_type: ResponseType, provider_name: str = None, model_name: str = None,
                    endpoint_style: str = "openai", provider_style: str = "openai") -> BaseResponseHandler:
        """获取对应的处理器"""
        # 创建带提供商信息和风格信息的处理器实例
        if response_type == ResponseType.DICT:
            return DictResponseHandler(self.usage_extractor, provider_name, model_name, endpoint_style, provider_style)
        elif response_type == ResponseType.STREAM:
            return StreamResponseHandler(self.usage_extractor, provider_name, model_name, endpoint_style, provider_style)
        elif response_type == ResponseType.HTTP_RESPONSE:
            return HttpResponseHandler(self.usage_extractor, provider_name, model_name, endpoint_style, provider_style)
        else:
            return self._get_default_handler()
    
    def _get_default_handler(self) -> BaseResponseHandler:
        """获取默认处理器"""
        class DefaultHandler(BaseResponseHandler):
            def __init__(self, usage_extractor):
                super().__init__(usage_extractor)
            
            def handle(self, response, model_name: str = None, provider_name: str = None, 
                       mode: str = "standard", original_model_name: str = None) -> ResponseHandlerResult:
                logger.error(f'不支持的响应类型: {type(response).__name__}')
                from flask import jsonify
                flask_response = jsonify({
                    'error': '响应处理失败',
                    'detail': f'不支持的响应类型: {type(response).__name__}'
                }), 500
                return ResponseHandlerResult(flask_response)
        
        return DefaultHandler(self.usage_extractor)