"""风格验证器

提供API风格配置的验证和错误处理机制。
"""

from typing import Dict, Any, List, Optional, Set
import logging
from modules.utils.global_logger import get_logger
from dataclasses import dataclass
from enum import Enum

logger = get_logger('models.transformers.style_validator')

class ValidationLevel(Enum):
    """验证级别"""
    ERROR = "error"      # 错误级别，会阻止操作
    WARNING = "warning"  # 警告级别，记录但不阻止操作
    INFO = "info"        # 信息级别，仅记录

@dataclass
class ValidationResult:
    """验证结果"""
    is_valid: bool
    level: ValidationLevel
    message: str
    field: Optional[str] = None
    suggestion: Optional[str] = None

class StyleValidator:
    """API风格验证器
    
    负责验证风格配置的正确性，提供详细的错误信息和修复建议。
    """
    
    def __init__(self):
        self.supported_styles = {"openai", "anthropic", "gemini"}
        self.style_aliases = {
            "gpt": "openai",
            "claude": "anthropic",
            "google": "gemini",
            "bard": "gemini"
        }
        self.validation_rules = self._init_validation_rules()
    
    def _init_validation_rules(self) -> Dict[str, Any]:
        """初始化验证规则"""
        return {
            "style_format": {
                "pattern": r"^[a-z][a-z0-9_]*$",
                "message": "风格名称应该是小写字母开头，只包含小写字母、数字和下划线"
            },
            "max_style_length": {
                "limit": 50,
                "message": "风格名称长度不应超过50个字符"
            }
        }
    
    def validate_style(self, style: str, context: str = "") -> ValidationResult:
        """验证单个风格
        
        Args:
            style: 要验证的风格
            context: 验证上下文（用于错误消息）
            
        Returns:
            验证结果
        """
        if not style:
            return ValidationResult(
                is_valid=False,
                level=ValidationLevel.ERROR,
                message=f"风格不能为空{context}",
                suggestion="请提供有效的风格名称"
            )
        
        if not isinstance(style, str):
            return ValidationResult(
                is_valid=False,
                level=ValidationLevel.ERROR,
                message=f"风格必须是字符串类型{context}，当前类型: {type(style).__name__}",
                suggestion="请确保风格是字符串类型"
            )
        
        # 检查是否是别名
        normalized_style = self.normalize_style(style)
        
        if normalized_style not in self.supported_styles:
            return ValidationResult(
                is_valid=False,
                level=ValidationLevel.ERROR,
                message=f"不支持的风格: {style}{context}",
                suggestion=f"支持的风格: {', '.join(self.supported_styles)}。如果使用了别名，支持的别名: {', '.join(self.style_aliases.keys())}"
            )
        
        # 如果使用了别名，给出信息提示
        if style != normalized_style:
            return ValidationResult(
                is_valid=True,
                level=ValidationLevel.INFO,
                message=f"使用别名 '{style}' -> '{normalized_style}'{context}",
                suggestion=f"建议直接使用标准名称 '{normalized_style}'"
            )
        
        return ValidationResult(
            is_valid=True,
            level=ValidationLevel.INFO,
            message=f"风格验证通过: {style}{context}"
        )
    
    def validate_style_pair(self, endpoint_style: str, provider_style: str, 
                           provider_name: str = "") -> List[ValidationResult]:
        """验证风格对
        
        Args:
            endpoint_style: 端点风格
            provider_style: 提供商风格
            provider_name: 提供商名称（用于上下文）
            
        Returns:
            验证结果列表
        """
        results = []
        context = f" (提供商: {provider_name})" if provider_name else ""
        
        # 验证端点风格
        endpoint_result = self.validate_style(endpoint_style, f" (端点风格){context}")
        results.append(endpoint_result)
        
        # 验证提供商风格
        provider_result = self.validate_style(provider_style, f" (提供商风格){context}")
        results.append(provider_result)
        
        # 如果两个风格都有效，检查兼容性
        if endpoint_result.is_valid and provider_result.is_valid:
            compatibility_result = self._check_style_compatibility(
                self.normalize_style(endpoint_style),
                self.normalize_style(provider_style),
                provider_name
            )
            results.append(compatibility_result)
        
        return results
    
    def _check_style_compatibility(self, endpoint_style: str, provider_style: str, 
                                  provider_name: str = "") -> ValidationResult:
        """检查风格兼容性"""
        context = f" (提供商: {provider_name})" if provider_name else ""
        
        if endpoint_style == provider_style:
            return ValidationResult(
                is_valid=True,
                level=ValidationLevel.INFO,
                message=f"风格匹配，无需转换: {endpoint_style}{context}"
            )
        else:
            return ValidationResult(
                is_valid=True,
                level=ValidationLevel.INFO,
                message=f"风格不匹配，需要转换: {endpoint_style} -> {provider_style}{context}",
                suggestion="确保转换器正确配置"
            )
    
    def validate_provider_config(self, provider_config: Dict[str, Any], 
                                provider_name: str = "") -> List[ValidationResult]:
        """验证提供商配置
        
        Args:
            provider_config: 提供商配置
            provider_name: 提供商名称
            
        Returns:
            验证结果列表
        """
        results = []
        context = f" (提供商: {provider_name})" if provider_name else ""
        
        # 检查api_style字段
        if 'api_style' not in provider_config:
            results.append(ValidationResult(
                is_valid=False,
                level=ValidationLevel.WARNING,
                message=f"缺少api_style配置{context}",
                field="api_style",
                suggestion="建议添加api_style字段以明确指定API风格"
            ))
        else:
            api_style = provider_config['api_style']
            style_result = self.validate_style(api_style, f" (api_style){context}")
            results.append(style_result)
        
        return results
    
    def normalize_style(self, style: str) -> str:
        """标准化风格名称
        
        Args:
            style: 原始风格名称
            
        Returns:
            标准化后的风格名称
        """
        if not style:
            return "openai"  # 默认风格
        
        style_lower = style.lower().strip()
        return self.style_aliases.get(style_lower, style_lower)
    
    def get_style_suggestions(self, invalid_style: str) -> List[str]:
        """获取风格建议
        
        Args:
            invalid_style: 无效的风格名称
            
        Returns:
            建议的风格列表
        """
        suggestions = []
        invalid_lower = invalid_style.lower()
        
        # 检查是否是拼写错误
        for style in self.supported_styles:
            if self._calculate_similarity(invalid_lower, style) > 0.6:
                suggestions.append(style)
        
        # 检查别名
        for alias, standard in self.style_aliases.items():
            if self._calculate_similarity(invalid_lower, alias) > 0.6:
                suggestions.append(f"{alias} (别名，标准名称: {standard})")
        
        return suggestions[:3]  # 最多返回3个建议
    
    def _calculate_similarity(self, str1: str, str2: str) -> float:
        """计算字符串相似度（简单的Levenshtein距离）"""
        if len(str1) == 0:
            return 0.0 if len(str2) == 0 else 1.0
        if len(str2) == 0:
            return 1.0
        
        # 简化的相似度计算
        common_chars = set(str1) & set(str2)
        total_chars = set(str1) | set(str2)
        
        return len(common_chars) / len(total_chars) if total_chars else 0.0
    
    def log_validation_results(self, results: List[ValidationResult], 
                              logger_instance: logging.Logger = None):
        """记录验证结果
        
        Args:
            results: 验证结果列表
            logger_instance: 日志记录器实例
        """
        if not logger_instance:
            logger_instance = logger
        
        for result in results:
            message = result.message
            if result.suggestion:
                message += f" 建议: {result.suggestion}"
            
            if result.level == ValidationLevel.ERROR:
                logger_instance.error(message)
            elif result.level == ValidationLevel.WARNING:
                logger_instance.warning(message)
            else:
                logger_instance.info(message)

# 创建全局实例
style_validator = StyleValidator()