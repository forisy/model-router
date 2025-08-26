"""定价领域接口"""

from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
from .pricing_entities import ProviderPricing


class PricingRepository(ABC):
    """定价仓储接口"""
    
    @abstractmethod
    def load_pricing_config(self) -> Dict[str, ProviderPricing]:
        """加载定价配置"""
        pass
    
    @abstractmethod
    def save_pricing_config(self, providers: Dict[str, ProviderPricing]) -> bool:
        """保存定价配置"""
        pass
    
    @abstractmethod
    def get_provider_pricing(self, provider_id: str) -> Optional[ProviderPricing]:
        """获取提供商定价信息"""
        pass
    
    @abstractmethod
    def create_default_config(self) -> Dict[str, ProviderPricing]:
        """创建默认定价配置"""
        pass