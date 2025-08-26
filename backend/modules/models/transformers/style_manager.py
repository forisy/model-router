"""风格管理器

统一管理API风格的获取、判断和转换逻辑，避免代码重复和逻辑分散。
"""

from typing import Dict, Any, Optional, Tuple, List
from modules.utils.global_logger import get_logger
from functools import lru_cache
from .style_validator import style_validator, ValidationResult, ValidationLevel

logger = get_logger('models.transformers.style_manager')

class StyleManager:
    """API风格管理器
    
    负责统一处理endpoint_style和provider_style的获取、判断和缓存。
    """
    
    def __init__(self):
        self._provider_style_cache = {}
        self._default_endpoint_style = "openai"
        self._default_provider_style = "openai"
    
    def get_endpoint_style(self, request_data: Dict[str, Any] = None, 
                          endpoint_path: str = None, 
                          endpoint_styles: Dict[str, str] = None) -> str:
        """获取端点风格
        
        Args:
            request_data: 请求数据
            endpoint_path: 端点路径
            endpoint_styles: 端点风格映射
            
        Returns:
            端点风格字符串
        """
        # 优先级1: 从请求数据中获取
        if request_data and '_endpoint_style' in request_data:
            style = request_data['_endpoint_style']
            logger.debug(f"从请求数据获取端点风格: {style}")
            return style
        
        # 优先级2: 从端点路径检测
        if endpoint_path and endpoint_styles:
            try:
                from modules.utils.endpoint_utils import EndpointUtils
                style = EndpointUtils.detect_endpoint_style(endpoint_path, endpoint_styles)
                logger.debug(f"从端点路径检测风格: {endpoint_path} -> {style}")
                return style
            except Exception as e:
                logger.warning(f"端点风格检测失败: {e}")
        
        # 优先级3: 默认风格
        logger.debug(f"使用默认端点风格: {self._default_endpoint_style}")
        return self._default_endpoint_style
    
    def get_provider_style(self, provider_name: str, 
                          model_service=None, 
                          use_cache: bool = True,
                          validate: bool = True) -> str:
        """获取提供商风格
        
        Args:
            provider_name: 提供商名称
            model_service: 模型服务实例（可选）
            use_cache: 是否使用缓存
            validate: 是否进行验证
            
        Returns:
            提供商风格字符串
        """
        if not provider_name:
            return self._default_provider_style
        
        # 检查缓存
        if use_cache and provider_name in self._provider_style_cache:
            style = self._provider_style_cache[provider_name]
            logger.debug(f"从缓存获取提供商风格: {provider_name} -> {style}")
        else:
            # 从模型服务获取
            style = self._fetch_provider_style_from_service(provider_name, model_service)
            
            # 缓存结果
            if use_cache:
                self._provider_style_cache[provider_name] = style
        
        # 验证风格
        if validate:
            self._validate_provider_style(style, provider_name)
        
        logger.debug(f"获取提供商风格: {provider_name} -> {style}")
        return style
    
    def _fetch_provider_style_from_service(self, provider_name: str, 
                                          model_service=None) -> str:
        """从模型服务获取提供商风格"""
        try:
            # 如果没有传入model_service，尝试从容器获取
            if not model_service:
                from modules.core.container import get_service
                model_service = get_service('model_service')
            
            if model_service and hasattr(model_service, 'model_manager'):
                provider_settings = model_service.model_manager.providers.get(provider_name)
                if provider_settings:
                    style = provider_settings.get('api_style', self._default_provider_style)
                    logger.debug(f"从模型管理器获取提供商风格: {provider_name} -> {style}")
                    return style
        except Exception as e:
            logger.warning(f"从模型服务获取提供商风格失败: {provider_name}, 错误: {e}")
        
        return self._default_provider_style
    
    def get_styles(self, provider_name: str, 
                   request_data: Dict[str, Any] = None,
                   endpoint_path: str = None,
                   endpoint_styles: Dict[str, str] = None,
                   model_service=None) -> Tuple[str, str]:
        """同时获取端点风格和提供商风格
        
        Args:
            provider_name: 提供商名称
            request_data: 请求数据
            endpoint_path: 端点路径
            endpoint_styles: 端点风格映射
            model_service: 模型服务实例
            
        Returns:
            (endpoint_style, provider_style) 元组
        """
        endpoint_style = self.get_endpoint_style(request_data, endpoint_path, endpoint_styles)
        provider_style = self.get_provider_style(provider_name, model_service)
        
        logger.debug(f"获取风格对: {provider_name} -> endpoint:{endpoint_style}, provider:{provider_style}")
        return endpoint_style, provider_style
    
    def should_transform(self, endpoint_style: str, provider_style: str,
                        validate: bool = True) -> bool:
        """判断是否需要进行风格转换
        
        Args:
            endpoint_style: 端点风格
            provider_style: 提供商风格
            validate: 是否进行验证
            
        Returns:
            是否需要转换
        """
        # 验证风格对
        if validate:
            self._validate_style_pair(endpoint_style, provider_style)
        
        # 标准化风格名称后比较
        normalized_endpoint = style_validator.normalize_style(endpoint_style)
        normalized_provider = style_validator.normalize_style(provider_style)
        
        need_transform = normalized_endpoint != normalized_provider
        logger.debug(f"风格转换判断: {endpoint_style} != {provider_style} -> {need_transform}")
        return need_transform
    
    def clear_cache(self, provider_name: str = None):
        """清除缓存
        
        Args:
            provider_name: 指定提供商名称，如果为None则清除所有缓存
        """
        if provider_name:
            self._provider_style_cache.pop(provider_name, None)
            logger.debug(f"清除提供商风格缓存: {provider_name}")
        else:
            self._provider_style_cache.clear()
            logger.debug("清除所有提供商风格缓存")
    
    def validate_style(self, style: str, valid_styles: set = None) -> bool:
        """验证风格是否有效
        
        Args:
            style: 要验证的风格
            valid_styles: 有效风格集合，如果为None则使用默认集合
            
        Returns:
            是否有效
        """
        if valid_styles is None:
            valid_styles = {"openai", "anthropic", "gemini"}
        
        is_valid = style in valid_styles
        if not is_valid:
            logger.warning(f"无效的API风格: {style}, 有效风格: {valid_styles}")
        
        return is_valid
    
    def get_supported_styles(self) -> set:
        """获取支持的风格列表"""
        return {"openai", "anthropic", "gemini"}
    
    def validate_style_config(self, endpoint_style: str, provider_name: str, 
                             provider_settings: Optional[Dict[str, Any]] = None) -> List[ValidationResult]:
        """验证风格配置
        
        Args:
            endpoint_style: 端点风格
            provider_name: 提供商名称
            provider_settings: 提供商设置
            
        Returns:
            验证结果列表
        """
        # 验证端点和提供商风格
        endpoint_result = style_validator.validate_style(endpoint_style, " (端点风格)")
        provider_style = self.get_provider_style(provider_name, validate=False)
        provider_result = style_validator.validate_style(provider_style, f" (提供商风格: {provider_name})")
        
        # 验证提供商配置（如果提供）
        config_results = []
        if provider_settings:
            config_results = style_validator.validate_provider_config(provider_settings, provider_name)
        
        # 验证风格对兼容性（仅在两个风格都有效时）
        pair_results = []
        if endpoint_result.is_valid and provider_result.is_valid:
            pair_results = style_validator.validate_style_pair(endpoint_style, provider_style, provider_name)
        
        # 合并所有结果
        return [endpoint_result, provider_result] + config_results + pair_results
    
    def _validate_provider_style(self, provider_style: str, provider_name: str):
        """验证提供商风格"""
        result = style_validator.validate_style(provider_style, f" (提供商: {provider_name})")
        
        if not result.is_valid:
            logger.error(f"提供商风格验证失败: {result.message}")
            if result.suggestion:
                logger.error(f"建议: {result.suggestion}")
        elif result.level == ValidationLevel.WARNING:
            logger.warning(result.message)
        elif result.level == ValidationLevel.INFO and result.suggestion:
            logger.info(f"{result.message} {result.suggestion}")
    
    def _validate_style_pair(self, endpoint_style: str, provider_style: str):
        """验证风格对"""
        results = style_validator.validate_style_pair(endpoint_style, provider_style)
        
        for result in results:
            if not result.is_valid:
                logger.error(f"风格对验证失败: {result.message}")
                if result.suggestion:
                    logger.error(f"建议: {result.suggestion}")
            elif result.level == ValidationLevel.WARNING:
                logger.warning(result.message)
            elif result.level == ValidationLevel.INFO and "转换" in result.message:
                logger.debug(result.message)  # 转换信息使用debug级别

# 创建全局实例
style_manager = StyleManager()