from typing import Dict, Any, Union, Tuple, Generator, Optional, List
import requests
from flask import Response

from .response_classifier import ResponseClassifier, ResponseType
from .response_handlers import ResponseHandlerFactory, ResponseHandlerResult
from .transformers.style_manager import style_manager
from .transformers.style_validator import ValidationResult, ValidationLevel
from modules.utils.performance_monitor import PerformanceMonitor
from modules.core.container import get_service

from modules.utils.global_logger import get_logger

logger = get_logger('models.response_processor')

class ProcessResult:
    """处理结果封装类"""
    def __init__(self, response: Response, usage_data: Optional[Dict[str, Any]] = None):
        self.response = response
        self.usage_data = usage_data

class ResponseProcessor:
    """响应处理器，专门负责处理ModelAdapter返回的原始响应"""
    
    def __init__(self):
        self._usage_service = None  # 延迟初始化
        self.classifier = ResponseClassifier()
        self.handler_factory = ResponseHandlerFactory()
    
    @property
    def usage_service(self):
        """延迟加载usage服务"""
        if self._usage_service is None:
            self._usage_service = get_service('usage_application_service')
        return self._usage_service
    
    @PerformanceMonitor.monitor_function
    def process(self, result: Union[requests.Response, Tuple[Generator[bytes, None, None], str], Dict[str, Any]], 
                model_name: str = None, provider_name: str = None, request_data: Dict[str, Any] = None,
                original_model_name: str = None, validate: bool = True) -> ProcessResult:
        """
        处理响应并返回封装的结果
        
        Args:
            result: ModelAdapter返回的原始响应
            model_name: 模型名称
            provider_name: 提供商名称
            request_data: 请求数据
            original_model_name: 原始模型名称（用于虚拟模型追踪）
            
        Returns:
            ProcessResult: 包含Flask Response和用量数据的封装结果
        """
        try:
            # 分类响应类型
            response_type = self.classifier.classify(result)
            logger.debug(f"响应类型分类: {response_type.value}")
            
            # 使用StyleManager获取风格信息（带缓存）
            endpoint_style, provider_style = style_manager.get_styles(
                provider_name, request_data
            )
            
            # 验证风格配置（仅在需要时，避免重复验证）
            if validate:
                # 合并风格获取和验证步骤，减少重复调用
                validation_results = style_manager.validate_style_config(
                    endpoint_style, provider_name, 
                    getattr(self, '_provider_settings_cache', {}).get(provider_name)
                )
                self._handle_validation_results(validation_results)
            
            # 获取对应的处理器并处理响应
            handler = self.handler_factory.get_handler(
                response_type, provider_name, model_name, endpoint_style, provider_style
            )
            
            # 提取模式信息并处理响应
            mode = self._detect_mode_from_request(request_data)
            handler_result = handler.handle(result, model_name, provider_name, mode, original_model_name)
            
            return ProcessResult(handler_result.response, handler_result.usage_data)
                
        except Exception as e:
            logger.error(f'处理响应时发生错误: {str(e)}')
            from flask import jsonify
            response = jsonify({
                'error': '响应处理失败',
                'detail': str(e)
            }), 500
            return ProcessResult(response)
    
    def _detect_mode_from_request(self, request_data: Dict[str, Any]) -> str:
        """
        通过分析请求参数自动识别模式
        :param request_data: 请求数据
        :return: 识别出的模式 ("standard" 或 "thinking")
        """
        from modules.utils.endpoint_utils import ModeDetectionUtils
        return ModeDetectionUtils.detect_mode_from_request(request_data)
    
    def record_usage(self, usage_data: Dict[str, Any], model_name: str, provider_name: str, mode: str, original_model_name: str = None):
        """记录用量数据"""
        if not usage_data or not model_name or not provider_name:
            return
            
        # 检查是否为虚拟模型请求
        if original_model_name and original_model_name.startswith("virtual/") and original_model_name != model_name:
            virtual_model_name = original_model_name
            actual_model_name = model_name
            logger.info(f"记录虚拟模型用量: 虚拟模型={virtual_model_name}, 实际模型={actual_model_name}")
            self.usage_service.record_usage(
                model_name=actual_model_name,
                virtual_model_name=virtual_model_name,
                provider_id=provider_name,
                usage_data=usage_data,
                mode=mode
            )
    
    def validate_response_config(self, request_data: Dict[str, Any], provider_name: str, 
                                response_type: str = "dict") -> List[ValidationResult]:
        """验证响应处理配置
        
        Args:
            request_data: 请求数据
            provider_name: 提供商名称
            response_type: 响应类型
            
        Returns:
            验证结果列表
        """
        # 获取风格信息
        endpoint_style, provider_style = style_manager.get_styles(
            provider_name, request_data
        )
        
        return self._validate_response_config(endpoint_style, provider_style, provider_name, response_type)
    
    def _validate_response_config(self, endpoint_style: str, provider_style: str, 
                                 provider_name: str, response_type: str) -> List[ValidationResult]:
        """验证响应配置"""
        results = []
        
        # 验证风格配置
        style_results = style_manager.validate_style_config(endpoint_style, provider_name)
        results.extend(style_results)
        
        # 验证响应类型
        response_type_result = self._validate_response_type(response_type)
        results.append(response_type_result)
        
        return results
    
    def _validate_response_type(self, response_type: str) -> ValidationResult:
        """验证响应类型"""
        valid_types = {"dict", "stream", "http", "DICT", "STREAM", "HTTP"}
        
        if response_type not in valid_types:
            return ValidationResult(
                is_valid=False,
                level=ValidationLevel.ERROR,
                message=f"不支持的响应类型: {response_type}",
                field="response_type",
                suggestion=f"支持的响应类型: {', '.join(valid_types)}"
            )
        
        return ValidationResult(
            is_valid=True,
            level=ValidationLevel.INFO,
            message=f"响应类型验证通过: {response_type}"
        )
    
    def _validate_and_log_config(self, endpoint_style: str, provider_style: str, 
                                provider_name: str, response_type: str):
        """
        验证并记录配置信息
        
        Args:
            endpoint_style: 端点风格
            provider_style: 提供商风格
            provider_name: 提供商名称
            response_type: 响应类型
        """
        # 验证风格配置
        validation_results = self._validate_response_config(
            endpoint_style, provider_style, provider_name, response_type
        )
        
        # 处理验证结果
        for result in validation_results:
            if result.level == ValidationLevel.ERROR:
                logger.error(f"响应处理配置错误: {result.message}")
                if result.suggestion:
                    logger.error(f"建议: {result.suggestion}")
            elif result.level == ValidationLevel.WARNING:
                logger.warning(f"响应处理配置警告: {result.message}")
                if result.suggestion:
                    logger.warning(f"建议: {result.suggestion}")
            elif result.level == ValidationLevel.INFO and result.suggestion:
                logger.info(f"{result.message} {result.suggestion}")

    def _handle_validation_results(self, results: List[ValidationResult]):
        """处理验证结果"""
        for result in results:
            if result.level == ValidationLevel.ERROR:
                logger.error(f"响应处理配置错误: {result.message}")
                if result.suggestion:
                    logger.error(f"建议: {result.suggestion}")
            elif result.level == ValidationLevel.WARNING:
                logger.warning(f"响应处理配置警告: {result.message}")
                if result.suggestion:
                    logger.warning(f"建议: {result.suggestion}")
            elif result.level == ValidationLevel.INFO and result.suggestion:
                logger.info(f"{result.message} {result.suggestion}")