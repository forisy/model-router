from flask import Response, jsonify, stream_with_context
from typing import Union, Tuple, Dict, Any, Generator, Optional
import requests
import json

import sys
import os

# 添加项目根目录到Python路径
project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
if project_root not in sys.path:
    sys.path.append(project_root)

from .adapter import ModelAdapter
from .manager import ModelManager
from .response_processor import ResponseProcessor
from .model_metrics import ModelMetricsManager
# UsageService现在通过依赖注入容器获取，无需直接导入
from modules.utils.performance_monitor import PerformanceMonitor

# 获取日志记录器
from modules.utils.global_logger import get_logger

logger = get_logger('models.service')

# 移除全局变量，改为实例变量管理


class ModelService:
    """
    业务服务层：负责模型调用的路由、参数过滤、响应封装。
    不直接处理 HTTP 请求，交给 ModelAdapter。
    """

    def __init__(self, model_manager: ModelManager):
        self.model_manager = model_manager
        # 从容器中获取已注册的用量服务（洋葱架构）
        from modules.core.container import get_service
        self.usage_service = get_service('usage_application_service')
        # 初始化响应处理器
        self.response_processor = ResponseProcessor()
        # 初始化模型指标管理器
        self.metrics_manager = ModelMetricsManager(model_manager.engine)
        self.__init_dynamic_methods()
    
    def list_models(self, provider=None, model_type=None, active_only=False, search_query=None, page=1, per_page=20, include_virtual=False):
        """获取模型列表"""
        try:
            # 调用模型管理器的get_models_info方法
            include_disabled = not active_only
            models_info = self.model_manager.get_models_info(
                provider=provider,
                search_query=search_query,
                include_disabled=include_disabled,
                include_virtual=include_virtual
            )
            
            # 处理分页
            all_models = models_info.get("data", [])
            
            # 如果指定了模型类型，进行过滤
            if model_type:
                all_models = [model for model in all_models if model.get("type") == model_type]
            
            # 计算分页信息
            total = len(all_models)
            start_index = (page - 1) * per_page
            end_index = start_index + per_page
            paginated_models = all_models[start_index:end_index]
            
            return {
                "data": paginated_models,
                "pagination": {
                    "page": page,
                    "per_page": per_page,
                    "total": total,
                    "pages": (total + per_page - 1) // per_page
                }
            }
        except Exception as e:
            logger.error(f"获取模型列表失败: {str(e)}")
            raise
    
    def list_provider_models(self, provider_name: str, active_only=False, page=1, per_page=20):
        """获取指定提供商的模型列表"""
        return self.list_models(
            provider=provider_name,
            active_only=active_only,
            page=page,
            per_page=per_page
        )

    def get_model(self, model_id: str):
        """获取模型信息"""
        try:
            return self.model_manager.get_model_config(model_id)
        except Exception as e:
            logger.error(f"获取模型 {model_id} 失败: {str(e)}")
            return None
    
    def add_model(self, model_data: dict):
        """添加模型"""
        try:
            self.model_manager.add_model_to_db(model_data)
            # 重新加载配置以包含新模型
            self.model_manager.reload()
            return self.model_manager.get_model_config(model_data['id'])
        except Exception as e:
            logger.error(f"添加模型失败: {str(e)}")
            raise
    
    def update_model(self, model_id: str, model_data: dict):
        """更新模型信息"""
        try:
            # 更新数据库中的模型信息
            self.model_manager.update_model_in_db(model_id, model_data)
            # 重新加载配置以应用更新
            self.model_manager.reload()
            return self.model_manager.get_model_config(model_id)
        except Exception as e:
            logger.error(f"更新模型 {model_id} 失败: {str(e)}")
            raise
    
    def delete_model(self, model_id: str):
        """删除模型"""
        try:
            result = self.model_manager.delete_model_from_db(model_id)
            if result:
                # 重新加载配置以移除已删除的模型
                self.model_manager.reload()
            return result
        except Exception as e:
            logger.error(f"删除模型 {model_id} 失败: {str(e)}")
            return False
    
    def toggle_model_status(self, model_id: str, enabled: bool):
        """切换模型启用状态"""
        try:
            from modules.core.onion.domain import ModelId
            model_entity = self.model_manager.model_repository.find_by_id(ModelId(model_id))
            if not model_entity:
                return False
            
            model_entity.enabled = enabled
            self.model_manager.model_repository.update(model_entity)
            # 重新加载配置以应用状态变更
            self.model_manager.reload()
            return True
        except Exception as e:
            logger.error(f"切换模型 {model_id} 状态失败: {str(e)}")
            return False
    
    def update_model_metrics(self, model_id: str, metrics_data: dict):
        """更新模型指标"""
        try:
            result = self.metrics_manager.update_model_metrics(model_id, metrics_data)
            if result:
                return self.metrics_manager.get_model_metrics(model_id)
            return None
        except Exception as e:
            logger.error(f"更新模型 {model_id} 指标失败: {str(e)}")
            return None

    def _get_model_and_provider_setting(self, model_name: str):
        logger.info(f"开始获取模型配置: {model_name}")
        try:
            model_config = self.model_manager.get_model_config(model_name)
            if not model_config:
                logger.error(f"模型未找到: {model_config.get('id')}")
                return None, None, f"Model '{model_name}' not found"
            logger.info(f"获取到模型配置: {model_config.get('id')}")
        except Exception as e:
            logger.error(f"获取模型配置失败: {str(e)}")
            return None, None, str(e)

        provider_name = model_config.get("provider")
        logger.info(f"使用提供商: {provider_name}")
        provider_settings = self.model_manager.providers.get(provider_name)
        if not provider_settings:
            logger.error(f"提供商未找到: {provider_name}")
            return None, None, f"Provider '{provider_name}' not found"

        if not provider_settings.get('enabled'):
            logger.info(f"提供商 {provider_name} 已禁用")
            return None, None, f"Provider '{provider_name}' is disabled"

        return model_config, provider_settings, None

    def _process_model_request(self, model_name: str, adapter_method_name: str, model_config: Dict[str, Any], provider_settings: Dict[str, Any], request_data: Dict[str, Any], log_prefix: str) -> Union[Any, Tuple[Dict, int]]:
        logger.info(f"开始处理{log_prefix}请求: {model_name}")

        adapter_config = self._build_adapter_config(adapter_method_name, model_config, provider_settings, request_data)
        logger.info(f"构建适配器配置: api_base={adapter_config['api_base']}, endpoint_url=={adapter_config['endpoint_url']}")

        adapter = ModelAdapter(adapter_config, {
            **provider_settings,
            "id": model_config.get("provider")
        }, self.model_manager)
        logger.info("适配器实例化完成")

        input_data = request_data.copy()
        input_data['model'] = model_name.removeprefix(f"{model_config.get('provider')}/")

        # 计算请求大小并进行优化
        request_size = len(str(input_data))
        logger.info(f"{log_prefix}请求数据准备完成，数据大小: {request_size} 字符")

        # 对于大请求，动态调整超时设置
        adapter = self._optimize_adapter_for_large_request(adapter, adapter_config, provider_settings, model_config, request_size, log_prefix)

        return self._send_adapter_request(adapter, input_data, adapter_method_name, log_prefix)

    def _send_adapter_request(self, adapter: ModelAdapter, input_data: Dict[str, Any], adapter_method_name: str, log_prefix: str) -> Union[Any, Tuple[Dict, int]]:
        """发送适配器请求的专门方法"""
        try:
            logger.info(f"开始发送{log_prefix}请求到模型服务")
            # 判断是否需要流式响应
            is_streaming = input_data.get('stream', False)
            result = adapter.send_request(input_data, is_streaming=is_streaming, endpoint_name=adapter_method_name)
            logger.info(f"{log_prefix}请求成功，响应类型: {type(result).__name__}")
            return result
        except requests.RequestException as e:
            logger.error(f"{log_prefix}请求失败 (网络错误): {str(e)}")
            return {"error": f"Network error: {str(e)}"}, 503
        except Exception as e:
            logger.error(f"{log_prefix}请求处理失败: {str(e)}", exc_info=True)
            return {"error": f"Request failed: {str(e)}"}, 500

    def _optimize_adapter_for_large_request(self, adapter, adapter_config, provider_settings, model_config, request_size, log_prefix):
        """
        为大请求优化适配器配置
        
        :param adapter: 当前适配器实例
        :param adapter_config: 适配器配置
        :param provider_settings: 提供商设置
        :param model_config: 模型配置
        :param request_size: 请求大小
        :param log_prefix: 日志前缀
        :return: 优化后的适配器实例
        """
        # 对于超大请求（10MB以上），应用特殊超时设置
        if request_size > 10 * 1024 * 1024:
            logger.info(f"检测到超大请求 ({request_size} 字符)，应用特殊超时设置")
            adapter_config["timeout"] = 300  # 5分钟
            adapter_config["connection_timeout"] = 60  # 1分钟
            adapter_config["retry_attempts"] = 3
            
            # 重新创建适配器以应用新的超时设置
            adapter = ModelAdapter(adapter_config, {
                **provider_settings,
                "id": model_config.get("provider")
            }, self.model_manager)
            logger.info(f"适配器已重新配置（超大请求），超时时间: {adapter_config['timeout']}秒，连接超时: {adapter_config['connection_timeout']}秒，重试次数: {adapter_config['retry_attempts']}")
        # 对于大请求（5MB以上），动态调整超时设置
        elif request_size > 5 * 1024 * 1024:
            logger.info(f"检测到大请求 ({request_size} 字符)，优化超时设置")
            # 根据请求大小动态增加超时时间
            size_factor = min(request_size / (5 * 1024 * 1024), 9)  # 最多增加9倍
            adapter_config["timeout"] = max(adapter_config.get("timeout", 60), int(60 * (1 + size_factor)))
            adapter_config["connection_timeout"] = max(adapter_config.get("connection_timeout", 10), int(20 * (1 + size_factor/3)))
            # 增加重试次数
            adapter_config["retry_attempts"] = 3
            
            # 重新创建适配器以应用新的超时设置
            adapter = ModelAdapter(adapter_config, {
                **provider_settings,
                "id": model_config.get("provider")
            }, self.model_manager)
            logger.info(f"适配器已重新配置，超时时间: {adapter_config['timeout']}秒，连接超时: {adapter_config['connection_timeout']}秒，重试次数: {adapter_config['retry_attempts']}")
            
        return adapter

    def _adjust_adapter_for_large_request(self, adapter, adapter_config, provider_settings, model_config, request_data, request_size, log_prefix):
        """
        根据请求大小调整适配器配置
        
        :param adapter: 当前适配器实例
        :param adapter_config: 适配器配置
        :param provider_settings: 提供商设置
        :param model_config: 模型配置
        :param request_data: 请求数据
        :param request_size: 请求大小
        :param log_prefix: 日志前缀
        :return: 调整后的适配器实例
        """
        # 对于超大请求（10MB以上），应用特殊超时设置
        if request_size > 10 * 1024 * 1024:
            logger.info(f"检测到超大请求 ({request_size} 字符)，应用特殊超时设置")
            adapter_config["timeout"] = 300  # 5分钟
            adapter_config["connection_timeout"] = 60  # 1分钟
            adapter_config["retry_attempts"] = 3
            
            # 重新创建适配器以应用新的超时设置
            adapter = ModelAdapter(adapter_config, {
                **provider_settings,
                "id": model_config.get("provider")
            }, self.model_manager)
            logger.info(f"适配器已重新配置（超大请求），超时时间: {adapter_config['timeout']}秒，连接超时: {adapter_config['connection_timeout']}秒，重试次数: {adapter_config['retry_attempts']}")
        # 对于大请求（5MB以上），动态调整超时设置
        elif request_size > 5 * 1024 * 1024:
            logger.info(f"检测到大请求 ({request_size} 字符)，优化超时设置")
            # 根据请求大小动态增加超时时间
            size_factor = min(request_size / (5 * 1024 * 1024), 9)  # 最多增加9倍
            adapter_config["timeout"] = max(adapter_config.get("timeout", 60), int(60 * (1 + size_factor)))
            adapter_config["connection_timeout"] = max(adapter_config.get("connection_timeout", 10), int(20 * (1 + size_factor/3)))
            # 增加重试次数
            adapter_config["retry_attempts"] = 3
            
            # 重新创建适配器以应用新的超时设置
            adapter = ModelAdapter(adapter_config, {
                **provider_settings,
                "id": model_config.get("provider")
            }, self.model_manager)
            logger.info(f"适配器已重新配置，超时时间: {adapter_config['timeout']}秒，连接超时: {adapter_config['connection_timeout']}秒，重试次数: {adapter_config['retry_attempts']}")
            
        return adapter

    def _handle_model_request_and_format_response(self, model_name: str, adapter_method_name: str, request_data: Dict[str, Any], log_prefix: str) -> Union[Response, Tuple[Dict, int]]:
        """处理模型请求并格式化响应"""
        # 保存原始模型名称用于追踪虚拟模型
        original_model_name = model_name
        model_config, provider_settings, error_message = self._get_model_and_provider_setting(model_name)
        if not model_config or not provider_settings:
            return {"error": error_message}, 503

        model_name = model_config.get("id")

        # 发送请求到模型适配器
        result = self._process_model_request(model_name, adapter_method_name, model_config, provider_settings, request_data, log_prefix)
        if isinstance(result, tuple) and len(result) == 2 and isinstance(result[0], dict) and isinstance(result[1], int):
            return result # 返回错误响应
        
        # 格式化响应，传递请求数据以提取模式信息
        # 传递原始模型名称用于虚拟模型追踪
        response = self._format_response(result, model_name, model_config.get("provider"), request_data, original_model_name=original_model_name)
        logger.info("响应格式化完成，准备返回")
        return response

    def __init_dynamic_methods(self):
        """初始化动态方法"""
        from modules.utils.path_manager import path_manager
        try:
            with open(path_manager.endpoints_config, 'r', encoding='utf-8') as f:
                endpoints_config = json.load(f)
                
            for capability, config in endpoints_config['capabilities'].items():
                method_name = config['method']
                description = config['description']

                if config.get('not_route', None):
                    continue
                
                # 使用默认参数解决闭包问题
                def create_method(adapter_method_name=method_name, desc=description):
                    @PerformanceMonitor.monitor_function
                    def method(self, model_name: str, request_data: Dict[str, Any]) -> Union[Response, Tuple[Dict, int]]:
                        logger.info(f"开始处理请求，模型: {model_name}, 方法: {adapter_method_name}, 数据: {request_data}")
                        return self._handle_model_request_and_format_response(model_name, adapter_method_name, request_data, desc)
                    return method
                
                # 为每个能力创建对应的方法
                setattr(self.__class__, method_name, create_method())
                
        except Exception as e:
            logger.error(f"加载端点配置失败: {str(e)}")
            raise e

    def _build_adapter_config(self, adapter_method_name: str, model_config: Dict[str, Any], provider_settings: Dict[str, Any], request_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        构建 ModelAdapter 所需的配置。
        """
        # 获取基础URL并确保格式正确
        base_url = provider_settings["api_base"].rstrip("/")
        endpoints = provider_settings.get('endpoints', {})
        
        # 从请求数据中获取端点 URL
        endpoint_url = endpoints.get(adapter_method_name, None) or request_data.get('_endpoint_url', None)
        endpoint_style = request_data.get('_endpoint_style', None)
        
        # 使用StyleManager获取风格信息
        from .transformers.style_manager import style_manager
        provider_style = style_manager.get_provider_style(provider_settings.get('id'), model_service=self)
        
        if endpoint_url:
            endpoint_url = endpoint_url.lstrip('/')
            logger.info(f"从请求数据中获取端点 URL: {endpoint_url}, 端点风格: {endpoint_style}, 提供商风格: {provider_style}")
        
        # 构建完整 URL
        if not endpoint_url.startswith("/"):
            endpoint_url = f"/{endpoint_url}"

        # 替换路径中的模型占位符
        model_name = request_data.get("model", "")
        if model_name and "{model}" in endpoint_url:
            # 从模型名称中提取实际的模型ID（去除提供商前缀）
            actual_model_name = model_name.split("/", 1)[1] if "/" in model_name else model_name
            endpoint_url = endpoint_url.replace("{model}", actual_model_name)
            logger.info(f"替换模型占位符: {endpoint_url}")
        
        # 构建完整配置
        config = {
            "api_base": base_url,
            "endpoint_url": endpoint_url,
            "method": model_config.get("method", "POST"),
            "timeout": model_config.get("timeout", 60),  # 增加默认超时时间
            "connection_timeout": model_config.get("connection_timeout", 10),  # 连接超时时间
            "retry_attempts": model_config.get("retry_attempts", 3),
            "authentication": provider_settings.get("authentication"),
            "model_id": model_config.get("id"),  # 添加模型ID到配置中
            "endpoint_style": endpoint_style,    # 添加端点风格到配置中
            "provider_style": provider_style     # 添加提供商风格到配置中
        }
        
        logger.info(f"适配器配置构建完成: 方法={config['method']}, 超时={config['timeout']}秒, 重试次数={config['retry_attempts']}, 端点风格={endpoint_style}, 提供商风格={provider_style}")
        return config

    def _format_response(self, result: Union[requests.Response, Tuple[Generator[bytes, None, None], str], Dict[str, Any]], 
                         model_name: str = None, provider_name: str = None, request_data: Dict[str, Any] = None,
                         original_model_name: str = None) -> Response:
        """将 ModelAdapter 返回的结果包装为 Flask Response。
        支持以下类型的响应：
        1. Tuple[Generator, str] - 用于流式响应
        2. requests.Response - 用于非流式HTTP响应
        3. Dict - 用于JSON响应
        
        Args:
            result: 响应结果
            model_name: 模型名称（用于用量统计）
            provider_name: 提供商名称（用于用量统计）
            request_data: 请求数据（用于提取模式信息）
            
        Returns:
            Flask Response 对象
        """
        # 从请求数据中提取模式信息
        mode = self._detect_mode_from_request(request_data)
        
        # 直接使用已初始化的响应处理器，避免重复创建
        # 处理响应
        process_result = self.response_processor.process(
            result, model_name, provider_name, request_data, original_model_name
        )
        
        # 记录用量数据
        if process_result.usage_data:
            self.response_processor.record_usage(
                process_result.usage_data, model_name, provider_name, mode, original_model_name
            )
        
        return process_result.response

    def _detect_mode_from_request(self, request_data: Dict[str, Any]) -> str:
        """
        通过分析请求参数自动识别模式
        :param request_data: 请求数据
        :return: 识别出的模式 ("standard" 或 "thinking")
        """
        from modules.utils.endpoint_utils import ModeDetectionUtils
        return ModeDetectionUtils.detect_mode_from_request(request_data)

    def _wrap_stream_generator(self, generator_obj: Generator, model_name: str, provider_name: str, mode: str, original_model_name: str = None) -> Generator[bytes, None, None]:
        """
        包装流式生成器以提取用量数据
        
        :param generator_obj: 原始生成器
        :param model_name: 实际模型名称
        :param provider_name: 提供商名称
        :param mode: 使用模式
        :param original_model_name: 原始模型名称（用于虚拟模型追踪）
        :return: 包装后的生成器
        """
        # 对于新的架构，流式生成器的包装已经在ResponseHandler中完成
        # 这里直接返回原始生成器
        return generator_obj