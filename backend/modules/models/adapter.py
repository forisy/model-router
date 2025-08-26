import requests
import json
import time
from typing import Any, Dict, Generator, Union, Optional, Tuple
from modules.auth.factories.authentication_strategy_factory import AuthenticationStrategyFactory

import os
from modules.utils.path_manager import path_manager
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from modules.utils.performance_monitor import PerformanceMonitor
from .transformers.factory import TransformerFactory
from modules.utils.global_config import global_config

# 获取日志记录器
from modules.utils.global_logger import get_logger

logger = get_logger('models.adapter')


class ModelAdapter:
    """
    模型适配器，负责向外部模型服务发起请求。
    支持认证、重试、流式/非流式响应。
    """

    # 类变量存储配置
    _adapter_config = None

    def __init__(self, config: Dict[str, Any], provider_settings: Dict[str, Any], model_manager):
        """
        初始化 ModelAdapter

        :param config: 必须包含 api_base, endpoint_url, 可选 method, timeout, retry_attempts, authentication
        :param provider_settings: 提供商设置
        :param model_manager: 模型管理器实例
        """
        self.config = config
        self.provider_settings = provider_settings
        self.model_manager = model_manager

        self.api_base = config.get("api_base", "")
        self.endpoint_url = config.get("endpoint_url", "")
        self.method = config.get("method", "POST")
        self.timeout = config.get("timeout", 60)  # 增加默认超时时间到60秒
        self.retry_attempts = config.get("retry_attempts", 3)
        self.connection_timeout = config.get("connection_timeout", 10)  # 连接超时时间
        # 模型ID（从配置中获取）
        self.model_id = config.get("model_id")

        # 认证策略
        auth_config = config.get("authentication")
        self.auth_strategy = (
            AuthenticationStrategyFactory.create_strategy(auth_config, self.model_manager)
            if auth_config
            else None
        )

        # 代理配置
        self.proxy_config = self._get_proxy_config()
        
        # 加载适配器配置
        self._load_adapter_config()

        # 创建带连接池和重试策略的会话
        self.session = self._create_session()
        
        # 延迟初始化转换器
        self._endpoint_transformer = None
        self._provider_transformer = None
        self._needs_transformation = None
    
    @property
    def endpoint_transformer(self):
        """获取端点风格转换器"""
        if self._endpoint_transformer is None:
            self._initialize_transformers()
        return self._endpoint_transformer
    
    @property
    def provider_transformer(self):
        """获取提供商风格转换器"""
        if self._provider_transformer is None:
            self._initialize_transformers()
        return self._provider_transformer
        
    @property
    def needs_transformation(self):
        """是否需要转换"""
        if not hasattr(self, '_needs_transformation'):
            self._initialize_transformers()
        return self._needs_transformation
    
    def _initialize_transformers(self):
        """初始化转换器"""
        # 检查全局配置是否启用转换器
        if not global_config.is_transformers_enabled():
            logger.info("转换器功能已被全局配置禁用")
            self._endpoint_transformer = None
            self._provider_transformer = None
            self._needs_transformation = False
            return
        
        # 使用StyleManager获取风格信息并判断是否需要转换
        from .transformers.style_manager import style_manager
        endpoint_style = self.config.get("endpoint_style", global_config.get_default_endpoint_style())
        provider_style = self.config.get("provider_style", "openai")
        provider_name = self.provider_settings.get("id", "unknown")
        
        # 创建endpoint_style转换器（用于客户端格式和内部格式之间的转换）
        self._endpoint_transformer = TransformerFactory.create_transformer(provider_name, endpoint_style)
        
        # 创建provider_style转换器（用于内部格式和提供商格式之间的转换）
        self._provider_transformer = TransformerFactory.create_transformer(provider_name, provider_style)
        
        # 判断是否需要转换
        self._needs_transformation = style_manager.should_transform(endpoint_style, provider_style)

        # 加载适配器配置
        self._load_adapter_config()

        # 创建带连接池和重试策略的会话
        self.session = self._create_session()

    def _create_session(self):
        """
        创建带连接池和重试策略的会话
        
        :return: 配置好的requests.Session对象
        """
        session = requests.Session()
        
        # 配置重试策略
        retry_strategy = Retry(
            total=self.retry_attempts,
            status_forcelist=[429, 500, 502, 503, 504],
            allowed_methods=["HEAD", "GET", "OPTIONS", "POST"],
            backoff_factor=2,  # 增加退避因子
            raise_on_status=False  # 不立即抛出异常，让代码自己处理
        )
        
        # 创建适配器并配置连接池
        adapter = HTTPAdapter(
            max_retries=retry_strategy,
            pool_connections=20,  # 增加连接池大小
            pool_maxsize=50,      # 增加连接池最大连接数
            pool_block=False      # 不阻塞连接池
        )
        
        # 为http和https都使用这个适配器
        session.mount("http://", adapter)
        session.mount("https://", adapter)
        
        return session

    def _get_proxy_config(self) -> Optional[Dict[str, str]]:
        """
        获取代理配置
        
        :return: 代理配置字典或None
        """
        # 从提供商设置中获取代理配置
        proxy_settings = self.provider_settings.get("proxy", {})
        
        # 如果有代理配置，构建代理字典
        if proxy_settings:
            proxy_dict = {}
            if proxy_settings.get("http"):
                proxy_dict["http"] = proxy_settings["http"]
            if proxy_settings.get("https"):
                proxy_dict["https"] = proxy_settings["https"]
            if proxy_settings.get("no_proxy"):
                proxy_dict["no_proxy"] = proxy_settings["no_proxy"]
                
            # 如果有全局代理设置，也添加进去
            if os.getenv("HTTP_PROXY"):
                proxy_dict["http"] = os.getenv("HTTP_PROXY")
            if os.getenv("HTTPS_PROXY"):
                proxy_dict["https"] = os.getenv("HTTPS_PROXY")
                
            return proxy_dict if proxy_dict else None
            
        # 如果没有特定的代理配置，检查全局环境变量
        elif os.getenv("HTTP_PROXY") or os.getenv("HTTPS_PROXY"):
            proxy_dict = {}
            if os.getenv("HTTP_PROXY"):
                proxy_dict["http"] = os.getenv("HTTP_PROXY")
            if os.getenv("HTTPS_PROXY"):
                proxy_dict["https"] = os.getenv("HTTPS_PROXY")
            return proxy_dict
            
        return None

    @classmethod
    def _load_adapter_config(cls):
        """
        加载适配器配置
        """
        if cls._adapter_config is not None:
            return cls._adapter_config
            
        try:
            from modules.utils.config_manager import load_model_adapter_config
            cls._adapter_config = load_model_adapter_config()
            logger.info(f"成功加载适配器配置: {path_manager.model_adapter_config}")
        except Exception as e:
            logger.error(f"加载适配器配置失败，使用默认配置: {str(e)}")
            # 默认配置
            cls._adapter_config = {
                "retry": {
                    "no_retry_keywords": [
                        "Payment Required",
                        "余额不足",
                        "insufficient_quota",
                        "invalid_api_key"
                    ],
                    "no_retry_status_codes": [402]
                },
                "disable": {
                    "disable_keywords": [
                        "quota_exceeded",
                        "rate_limit_exceeded",
                        "insufficient_quota",
                        "billing_quota_exceeded",
                        "model_overloaded",
                        "model_not_available"
                    ],
                    "disable_status_codes": [429, 503]
                }
            }
        return cls._adapter_config

    def _get_retry_config(self):
        """
        获取重试配置
        
        :return: 重试配置字典
        """
        if self._adapter_config is None:
            self._load_adapter_config()
        return self._adapter_config.get("retry", {})

    def _get_disable_config(self):
        """
        获取禁用配置
        
        :return: 禁用配置字典
        """
        if self._adapter_config is None:
            self._load_adapter_config()
        return self._adapter_config.get("disable", {})

    @PerformanceMonitor.monitor_function
    def send_request(self, data: Dict[str, Any], is_streaming: bool = False, endpoint_name: str = "create_chat") -> Union[requests.Response, Tuple[Generator[bytes, None, None], str]]:
        """
        发送请求到外部模型服务

        :param data: 请求数据
        :param is_streaming: 是否启用流式响应
        :param endpoint_name: 端点名称，默认为"create_chat"
        :return: 对于流式响应返回 (generator, content_type) 元组，对于非流式响应返回 requests.Response 对象
        """
        # 应用请求转换：endpoint_style → 内部格式 → provider_style
        if self.needs_transformation and global_config.is_transformers_enabled():
            # 第一步：将endpoint_style请求转换为内部格式
            model_name = data.get('model', '')
            internal_data = self.endpoint_transformer.request_to_internal_format(data, model_name)
            logger.debug(f"第一步转换完成，endpoint_style → 内部格式: {data} → {internal_data}")
            
            # 第二步：将内部格式转换为provider_style请求
            transformed_data = self.provider_transformer.request_from_internal_format(internal_data, model_name)
            logger.debug(f"第二步转换完成，内部格式 → provider_style: {internal_data} → {transformed_data}")
            
            # 从提供商设置的endpoints中获取端点URL，如果没有则使用旧的endpoint_url字段
            endpoints = self.provider_settings.get("endpoints", {})
            provider_endpoint_url = endpoints.get(endpoint_name, self.endpoint_url)
            full_url = self.api_base + self.provider_transformer.get_endpoint_url(provider_endpoint_url)
        else:
            transformed_data = data
            # 从提供商设置的endpoints中获取端点URL，如果没有则使用旧的endpoint_url字段
            endpoints = self.provider_settings.get("endpoints", {})
            provider_endpoint_url = endpoints.get(endpoint_name, self.endpoint_url)
            full_url = self.api_base + "/" + provider_endpoint_url.lstrip('/')

        request_kwargs = {
            "headers": {},
            "json": transformed_data,
            "timeout": (self.connection_timeout, self.timeout),  # (连接超时, 读取超时)
            "stream": is_streaming
        }

        # 添加代理配置
        if self.proxy_config:
            request_kwargs["proxies"] = self.proxy_config
            logger.info(f"使用代理配置: {self.proxy_config}")

        # 计算请求数据大小并优化超时设置
        request_data_size = len(str(data))
        self._optimize_timeout_for_large_request(request_data_size)

        if self.auth_strategy:
            logger.info(f"应用认证策略: {type(self.auth_strategy).__name__}, 提供商: {self.provider_settings.get('id')}")
            request_kwargs = self.auth_strategy.apply_authentication(request_kwargs, self.provider_settings.get('id'))
        else:
            logger.info("无认证策略")

        request_kwargs["headers"].setdefault("Content-Type", "application/json")
        logger.info(f"请求头: {request_kwargs['headers']}")

        truncated_json = self._truncate_dict_values(request_kwargs['json'], max_length=100)
        logger.debug(f"请求体: {truncated_json}")

        for attempt in range(self.retry_attempts):
            try:
                logger.info(f"发送请求 (尝试 {attempt+1}/{self.retry_attempts})")
                response = self.session.request(  # 使用session而不是requests
                    method=self.method,
                    url=full_url,
                    **request_kwargs
                )

                logger.info(f"收到响应，状态码: {response.status_code}")
                
                # 检查是否是虚拟模型请求，并且状态码不是200
                if self.model_id and self._is_virtual_model_request(data) and response.status_code != 200:
                    self._handle_virtual_model_error(data.get("model", ""), self.model_id, response.status_code, response.text)
                
                response.raise_for_status()

                if is_streaming:
                    logger.info("返回流式响应生成器")
                    content_type = response.headers.get('Content-Type', 'application/x-ndjson').lower()
                    return (self._stream_response(response), content_type)
                else:
                    logger.info(f"返回完整响应，内容长度: {len(response.content)} 字节")
                    return response

            except requests.RequestException as e:
                if self._handle_request_exception(e, full_url, request_kwargs, attempt, data):
                    continue
                else:
                    raise

        raise RuntimeError(f"请求失败，重试次数耗尽")

    def _is_virtual_model_request(self, data: Dict[str, Any]) -> bool:
        """
        判断是否是虚拟模型请求
        
        :param data: 请求数据
        :return: True表示是虚拟模型请求，False表示不是
        """
        # 从请求数据中检查是否包含虚拟模型相关信息
        original_model = data.get("model", "")
        return original_model.startswith("virtual/")
        
    def _handle_virtual_model_error(self, original_model: str, actual_model_id: str, status_code: int, response_text: str):
        """
        处理虚拟模型中实际模型的错误响应
        
        :param original_model: 原始模型名称（虚拟模型）
        :param actual_model_id: 实际模型ID
        :param status_code: 错误状态码
        :param response_text: 响应文本
        """
        logger.info(f"虚拟模型 {original_model} 中的实际模型 {actual_model_id} 返回错误状态码 {status_code}")
        # 记录错误信息到虚拟模型错误跟踪器
        try:
            # 从原始模型名称中提取虚拟模型ID
            if original_model.startswith("virtual/"):
                virtual_model_id = original_model[len("virtual/"):]
                # 记录错误到错误跟踪器
                self.model_manager.virtual_model_manager.error_tracker.record_error(
                    virtual_model_id, actual_model_id, status_code, response_text
                )
        except Exception as e:
            logger.error(f"记录虚拟模型错误失败: {str(e)}")

    def _stream_response(self, response: requests.Response) -> Generator[bytes, None, None]:
        """
        包装流式响应，确保SSE格式正确，并过滤掉无效消息

        :param response: 原始响应对象
        :return: 字节流生成器
        """
        chunk_count = 0
        total_bytes = 0
        filtered_count = 0
        last_log_time = time.time()  # 记录上次日志时间
        
        # 获取响应的Content-Type
        content_type = response.headers.get('Content-Type', '').lower()
        is_sse = 'text/event-stream' in content_type
        logger.info(f"流式响应Content-Type: {content_type}, SSE格式: {is_sse}")
        
        try:
            # 使用iter_lines以确保正确处理行分隔
            for line in response.iter_lines(decode_unicode=False):
                if line:  # 过滤掉空行
                    chunk_count += 1
                    total_bytes += len(line)
                    
                    # 减少日志记录频率，每30个数据块记录一次或每5秒记录一次
                    current_time = time.time()
                    if chunk_count % 30 == 0 or (current_time - last_log_time) > 5:
                        logger.debug(f"已处理 {chunk_count} 个数据块，共 {total_bytes} 字节，过滤 {filtered_count} 个无效块")
                        last_log_time = current_time
                    
                    # 增强处理：过滤掉无效消息
                    if self._should_filter_chunk(line):
                        filtered_count += 1
                        continue
                    
                    # 处理SSE格式
                    if is_sse:
                        # 如果行已经是SSE格式（以data:开头），直接发送
                        if line.startswith(b'data:') or line.startswith(b'event:') or line.startswith(b'id:'):
                            yield line + b'\n'
                        else:
                            # 否则，将其包装为SSE格式
                            yield b'data: ' + line + b'\n'
                        # SSE格式要求每个事件后都有一个额外的换行
                        yield b'\n'
                    else:
                        # 非SSE格式，确保每行都有换行符
                        yield line + b'\n'
            
            logger.info(f"流式响应完成，共 {chunk_count} 个数据块，{total_bytes} 字节，过滤 {filtered_count} 个无效块")
        
        except Exception as e:
            logger.error(f"流式响应处理异常: {str(e)}")
            # 返回错误信息时保持SSE格式
            error_msg = json.dumps({"error": str(e)})
            error_data = f"data: {error_msg}\n\n".encode('utf-8')
            yield error_data
        finally:
            response.close()

    def _should_filter_chunk(self, line: bytes) -> bool:
        """
        判断是否应该过滤掉这个数据块
        
        :param line: 数据块
        :return: True表示应该过滤掉，False表示应该保留
        """
        try:
            # 解码为字符串进行检查
            line_str = line.decode('utf-8')
            
            # 检查是否包含无效消息
            lower_line = line_str.lower()
            
            # 过滤掉常见的无效消息
            invalid_messages = [
                "openrouter processing"
            ]

            if lower_line.startswith(':'):
                return True
            
            for msg in invalid_messages:
                if msg in lower_line:
                    logger.debug(f"过滤掉无效消息: {line_str}")
                    return True

            return False
        except Exception as e:
            logger.debug(f"检查数据块时出错，保留原始数据: {str(e)}")
            return False

    def _should_disable_model(self, error_text: str, exception: requests.RequestException) -> bool:
        """
        判断是否应该禁用模型
        
        :param error_text: 错误文本
        :param exception: 异常对象
        :return: True表示应该禁用模型，False表示不应该禁用
        """
        # 获取禁用配置
        disable_config = self._get_disable_config()
        disable_keywords = disable_config.get("disable_keywords", [])
        disable_status_codes = disable_config.get("disable_status_codes", [])
        
        # 检查错误文本是否包含禁用关键词
        for keyword in disable_keywords:
            if keyword.lower() in error_text.lower():
                logger.info(f"检测到模型禁用关键词 '{keyword}'，将禁用模型 {self.model_id}")
                return True
        
        # 检查特定的状态码
        if isinstance(exception, requests.exceptions.HTTPError) and exception.response is not None:
            status_code = exception.response.status_code
            # 配置的状态码也可能表示模型暂时不可用
            if status_code in disable_status_codes:
                logger.info(f"检测到状态码 {status_code}，将禁用模型 {self.model_id}")
                return True
                
        return False

    def _optimize_timeout_for_large_request(self, request_data_size: int):
        """
        根据请求大小优化超时设置
        
        :param request_data_size: 请求数据大小（字符数）
        """
        # 对于超大请求（10MB以上），应用特殊超时设置
        if request_data_size > 10 * 1024 * 1024:
            logger.info(f"检测到超大请求 ({request_data_size} 字符)，应用特殊超时设置")
            self.timeout = 300  # 5分钟
            self.connection_timeout = 60  # 1分钟
            self.retry_attempts = 3
            
            # 重新创建会话以应用新的超时设置
            self.session = self._create_session()
            logger.info(f"会话已重新配置（超大请求），超时时间: {self.timeout}秒，连接超时: {self.connection_timeout}秒，重试次数: {self.retry_attempts}")
        # 对于大请求（5MB以上），动态调整超时设置
        elif request_data_size > 5 * 1024 * 1024:
            logger.info(f"检测到大请求 ({request_data_size} 字符)，优化超时设置")
            # 根据请求大小动态增加超时时间
            size_factor = min(request_data_size / (5 * 1024 * 1024), 9)  # 最多增加9倍
            self.timeout = max(self.timeout, int(60 * (1 + size_factor)))
            self.connection_timeout = max(self.connection_timeout, int(20 * (1 + size_factor/3)))
            # 增加重试次数
            self.retry_attempts = 3
            
            # 重新创建会话以应用新的超时设置
            self.session = self._create_session()
            logger.info(f"会话已重新配置，超时时间: {self.timeout}秒，连接超时: {self.connection_timeout}秒，重试次数: {self.retry_attempts}")

    def _handle_request_exception(self, e: requests.RequestException, full_url: str, request_kwargs: Dict[str, Any], attempt: int, data: Dict[str, Any]) -> bool:
        """
        处理请求异常
        
        :param e: 异常对象
        :param full_url: 完整URL
        :param request_kwargs: 请求参数
        :param attempt: 当前尝试次数
        :param data: 请求数据
        :return: True表示应该重试，False表示应该抛出异常
        """
        logger.error(f"请求异常 (尝试 {attempt+1}/{self.retry_attempts}): {str(e)}")
        error_text = str(e)
        if isinstance(e, requests.exceptions.HTTPError) and e.response is not None:
            try:
                error_text = e.response.text
            except:
                pass

        # 特殊处理连接超时和读取超时
        is_timeout_error = isinstance(e, (requests.exceptions.ConnectTimeout, requests.exceptions.ReadTimeout, requests.exceptions.Timeout))
        is_write_timeout = "The write operation timed out" in str(e)
        if is_timeout_error or is_write_timeout:
            logger.warning(f"检测到超时错误: {type(e).__name__}, 错误信息: {str(e)}")

        # 获取重试配置
        retry_config = self._get_retry_config()
        no_retry_keywords = retry_config.get("no_retry_keywords", [])
        no_retry_status_codes = retry_config.get("no_retry_status_codes", [])

        should_not_retry = False
        for keyword in no_retry_keywords:
            if keyword.lower() in error_text.lower():
                should_not_retry = True
                break

        status_code_no_retry = False
        if isinstance(e, requests.exceptions.HTTPError) and e.response is not None:
            if e.response.status_code in no_retry_status_codes:
                status_code_no_retry = True

        if should_not_retry or status_code_no_retry:
            logger.error(f"遇到不重试错误（文本包含关键词或状态码在不重试列表中），不再重试，抛出异常: {str(e)}")
            # 记录详细的错误信息
            logger.error(f"错误详情 - URL: {full_url}, 状态码: {getattr(e, 'response', {}).get('status_code', 'N/A') if isinstance(e, requests.exceptions.HTTPError) else 'N/A'}, 响应内容: {error_text[:200]}...")
            # 检查是否是用量限制错误，如果是则禁用模型
            if self._should_disable_model(error_text, e):
                self._disable_model()
            return False

        if attempt >= self.retry_attempts - 1:
            logger.error(f"重试次数耗尽，抛出异常: {str(e)}")
            # 对于超时错误，记录更多信息
            if is_timeout_error or is_write_timeout:
                logger.error(f"超时错误详情 - 请求URL: {full_url}, 超时设置: 连接{self.connection_timeout}s/读取{self.timeout}s, 请求大小: {len(str(data))} 字符")
            # 记录请求和响应的详细信息用于调试
            logger.error(f"请求详情 - URL: {full_url}, 方法: {self.method}, 头部: {request_kwargs.get('headers', {})}")
            return False
            
        logger.info(f"准备重试请求 ({attempt+2}/{self.retry_attempts})")
        # 对于超时错误，增加等待时间
        if is_timeout_error or is_write_timeout:
            wait_time = min(2 ** attempt, 30)  # 指数退避，最大等待30秒
            logger.info(f"超时错误，等待 {wait_time} 秒后重试")
            time.sleep(wait_time)
        return True

    def _disable_model(self):
        """
        禁用模型
        """
        if not self.model_id:
            logger.warning("模型ID未设置，无法禁用模型")
            return
            
        try:
            # 通过模型管理器禁用模型
            self.model_manager.set_model_enabled(self.model_id, False)
            logger.info(f"模型 {self.model_id} 已被禁用")
        except Exception as e:
            logger.error(f"禁用模型 {self.model_id} 失败: {str(e)}")

    def _truncate_dict_values(self, data, max_length=100):
        """截断字典中过长的值，用于日志记录

        :param data: 要处理的字典数据
        :param max_length: 最大长度限制
        :return: 处理后的字典副本
        """
        if not isinstance(data, dict):
            return data
            
        result = {}
        for key, value in data.items():
            if isinstance(value, str) and len(value) > max_length:
                # 字符串值截断
                result[key] = value[:max_length] + "... (截断)"
            elif isinstance(value, dict):
                # 递归处理嵌套字典
                result[key] = self._truncate_dict_values(value, max_length)
            elif isinstance(value, list):
                # 处理列表
                if len(value) > 10:
                    # 如果列表元素过多，只保留前几个
                    result[key] = value[:5] + ["... (截断)"] + value[-5:]
                else:
                    # 递归处理列表中的每个元素
                    result[key] = []
                    for item in value:
                        if isinstance(item, dict):
                            result[key].append(self._truncate_dict_values(item, max_length))
                        elif isinstance(item, str) and len(item) > max_length:
                            result[key].append(item[:max_length] + "... (截断)")
                        else:
                            result[key].append(item)
            else:
                result[key] = value
                
        return result