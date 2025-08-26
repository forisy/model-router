"""转换器工厂

根据提供商或端点风格创建相应的转换器实例。
优化版本：集成StyleManager，添加缓存机制和更智能的转换器选择。
"""

from typing import Dict, Type, Optional, Any, List

from .base_transformer import BaseTransformer
from .openai_transformer import OpenAIStyleTransformer
from .anthropic_transformer import AnthropicStyleTransformer
from .gemini_transformer import GeminiStyleTransformer
from .style_manager import style_manager
from .style_validator import ValidationResult, ValidationLevel

from modules.utils.global_logger import get_logger

logger = get_logger('models.transformers.factory')

class TransformerFactory:
    """转换器工厂类
    
    优化版本：
    - 集成StyleManager进行统一风格管理
    - 添加转换器实例缓存
    - 更智能的转换器选择逻辑
    - 支持动态注册和配置验证
    """
    
    # 风格到转换器的映射
    _style_transformers: Dict[str, Type[BaseTransformer]] = {
        "openai": OpenAIStyleTransformer,
        "anthropic": AnthropicStyleTransformer,
        "gemini": GeminiStyleTransformer
    }
    
    # 转换器实例缓存 {(provider_name, style): transformer_instance}
    _transformer_cache: Dict[tuple, BaseTransformer] = {}
    
    # 缓存大小限制
    _max_cache_size = 100
    
    @classmethod
    def create_transformer(cls, provider_name: str, endpoint_style: str = None, 
                          use_cache: bool = True, model_service=None, validate: bool = True) -> BaseTransformer:
        """创建转换器实例
        
        Args:
            provider_name: 提供商名称
            endpoint_style: 端点风格（如果指定，优先使用）
            use_cache: 是否使用缓存
            model_service: 模型服务实例（用于获取提供商配置）
            validate: 是否进行风格验证
            
        Returns:
            转换器实例
        """
        # 获取最终使用的风格
        final_style = cls._determine_style(provider_name, endpoint_style, model_service, validate)
        
        # 检查缓存
        cache_key = (provider_name, final_style)
        if use_cache and cache_key in cls._transformer_cache:
            logger.debug(f"从缓存获取转换器: {cache_key}")
            return cls._transformer_cache[cache_key]
        
        # 创建并缓存转换器实例
        transformer = cls._create_and_cache_transformer(cache_key, final_style, provider_name, use_cache)
        logger.debug(f"创建转换器: {provider_name} -> {final_style} -> {type(transformer).__name__}")
        return transformer
    
    @classmethod
    def _determine_style(cls, provider_name: str, endpoint_style: str = None, 
                        model_service=None, validate: bool = True) -> str:
        """
        确定最终使用的风格
        
        Args:
            provider_name: 提供商名称
            endpoint_style: 端点风格
            model_service: 模型服务实例
            validate: 是否验证
            
        Returns:
            最终风格字符串
        """
        # 确定最终使用的风格
        if endpoint_style:
            # 验证端点风格
            if validate:
                validation_results = cls._validate_endpoint_style(endpoint_style)
                if not cls._handle_validation_results(validation_results):
                    logger.warning(f"端点风格验证失败: {endpoint_style}，使用默认风格")
                    endpoint_style = None
        
        # 如果没有指定端点风格，从StyleManager获取提供商风格
        if not endpoint_style:
            endpoint_style = style_manager.get_provider_style(provider_name, model_service)
            
        return endpoint_style

    @classmethod
    def _cache_transformer(cls, cache_key: tuple, transformer: BaseTransformer):
        """缓存转换器实例
        
        Args:
            cache_key: 缓存键 (provider_name, style)
            transformer: 转换器实例
        """
        # 如果缓存已满，清理最旧的条目
        if len(cls._transformer_cache) >= cls._max_cache_size:
            # 简单的FIFO策略，移除第一个条目
            oldest_key = next(iter(cls._transformer_cache))
            del cls._transformer_cache[oldest_key]
            logger.debug(f"缓存已满，移除最旧条目: {oldest_key}")
        
        cls._transformer_cache[cache_key] = transformer
        logger.debug(f"缓存转换器: {cache_key}")
    
    @classmethod
    def register_style_transformer(cls, style: str, transformer_class: Type[BaseTransformer]):
        """注册风格转换器
        
        Args:
            style: 风格
            transformer_class: 转换器类
        """
        if not issubclass(transformer_class, BaseTransformer):
            raise ValueError(f"转换器类必须继承自BaseTransformer: {transformer_class}")
        
        cls._style_transformers[style] = transformer_class
        logger.info(f"注册风格转换器: {style} -> {transformer_class.__name__}")
    
    @classmethod
    def clear_cache(cls, provider_name: str = None, style: str = None):
        """清除转换器缓存
        
        Args:
            provider_name: 指定提供商名称
            style: 指定风格
        """
        if provider_name or style:
            # 清除特定条目
            keys_to_remove = []
            for key in cls._transformer_cache:
                cached_provider, cached_style = key
                if (provider_name is None or cached_provider == provider_name) and \
                   (style is None or cached_style == style):
                    keys_to_remove.append(key)
            
            for key in keys_to_remove:
                del cls._transformer_cache[key]
                logger.debug(f"清除缓存条目: {key}")
        else:
            # 清除所有缓存
            cls._transformer_cache.clear()
            logger.debug("清除所有转换器缓存")
    
    @classmethod
    def get_supported_styles(cls) -> set:
        """获取支持的风格列表
        
        Returns:
            支持的风格集合
        """
        return set(cls._style_transformers.keys())
    
    @classmethod
    def get_cache_stats(cls) -> Dict[str, Any]:
        """获取缓存统计信息
        
        Returns:
            缓存统计信息
        """
        return {
            "cache_size": len(cls._transformer_cache),
            "max_cache_size": cls._max_cache_size,
            "supported_styles": len(cls._style_transformers),
            "cached_transformers": list(cls._transformer_cache.keys())
        }
    
    @classmethod
    def validate_transformer_config(cls, endpoint_style: str = None, provider_name: str = None, 
                                   model_service=None) -> List[ValidationResult]:
        """验证转换器配置
        
        Args:
            endpoint_style: 端点风格
            provider_name: 提供商名称
            model_service: 模型服务实例
            
        Returns:
            验证结果列表
        """
        results = []
        
        if endpoint_style:
            # 验证端点风格
            endpoint_results = cls._validate_endpoint_style(endpoint_style)
            results.extend(endpoint_results)
        
        if provider_name:
            # 验证提供商风格
            provider_style = style_manager.get_provider_style(provider_name, model_service)
            provider_results = style_manager.validate_style_config(endpoint_style or provider_style, provider_name)
            results.extend(provider_results)
        
        return results
    
    @classmethod
    def _validate_endpoint_style(cls, endpoint_style: str) -> List[ValidationResult]:
        """验证端点风格"""
        from .style_validator import style_validator
        
        results = []
        
        # 基本风格验证
        basic_result = style_validator.validate_style(endpoint_style, " (端点风格)")
        results.append(basic_result)
        
        # 检查是否支持
        if endpoint_style not in cls._style_transformers:
            unsupported_result = ValidationResult(
                is_valid=False,
                level=ValidationLevel.ERROR,
                message=f"不支持的端点风格: {endpoint_style}",
                suggestion=f"支持的风格: {', '.join(cls._style_transformers.keys())}"
            )
            results.append(unsupported_result)
        
        return results
    
    @classmethod
    def _handle_validation_results(cls, results: List[ValidationResult]) -> bool:
        """处理验证结果
        
        Args:
            results: 验证结果列表
            
        Returns:
            是否通过验证（没有错误级别的问题）
        """
        has_errors = False
        
        for result in results:
            if result.level == ValidationLevel.ERROR:
                has_errors = True
                logger.error(f"转换器配置错误: {result.message}")
                if result.suggestion:
                    logger.error(f"建议: {result.suggestion}")
            elif result.level == ValidationLevel.WARNING:
                logger.warning(f"转换器配置警告: {result.message}")
                if result.suggestion:
                    logger.warning(f"建议: {result.suggestion}")
            elif result.level == ValidationLevel.INFO:
                logger.info(f"转换器配置信息: {result.message}")
        
        return not has_errors