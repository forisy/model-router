"""定价基础设施层 - 仓储实现"""

import json
from modules.utils.global_logger import get_logger
from pathlib import Path
from typing import Dict, Any, List, Optional
from ..domain.pricing_interfaces import PricingRepository
from ..domain.pricing_entities import ProviderPricing, ModelPricing, TokenTypePricing, PricingTier
from modules.utils.path_manager import path_manager

logger = get_logger('core.pricing_repository')


class FilePricingRepository(PricingRepository):
    """基于文件的定价仓储实现"""
    
    def __init__(self):
        self.pricing_config_path = path_manager.pricing_config
    
    def load_pricing_config(self) -> Dict[str, ProviderPricing]:
        """加载定价配置"""
        providers = {}
        
        try:
            if Path(self.pricing_config_path).exists():
                with open(self.pricing_config_path, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                
                # 解析提供商定价
                for provider_id, provider_data in config.get("providers", {}).items():
                    providers[provider_id] = self._parse_provider_pricing(provider_id, provider_data)
                
                logger.info(f"成功从文件加载定价配置: {self.pricing_config_path}")
            else:
                logger.warning(f"定价配置文件不存在: {self.pricing_config_path}")
                providers = self.create_default_config()
        except Exception as e:
            logger.error(f"加载定价配置失败: {str(e)}")
            providers = self.create_default_config()
        
        return providers
    
    def save_pricing_config(self, providers: Dict[str, ProviderPricing]) -> bool:
        """保存定价配置"""
        try:
            config = {
                "providers": {}
            }
            
            for provider_id, provider_pricing in providers.items():
                config["providers"][provider_id] = provider_pricing.to_dict()
            
            with open(self.pricing_config_path, 'w', encoding='utf-8') as f:
                json.dump(config, f, indent=2, ensure_ascii=False)
            
            logger.info(f"成功保存定价配置到文件: {self.pricing_config_path}")
            return True
        except Exception as e:
            logger.error(f"保存定价配置失败: {str(e)}")
            return False
    
    def get_provider_pricing(self, provider_id: str) -> Optional[ProviderPricing]:
        """获取提供商定价信息"""
        providers = self.load_pricing_config()
        return providers.get(provider_id)
    
    def create_default_config(self) -> Dict[str, ProviderPricing]:
        """创建默认定价配置"""
        default_tiers = [
            PricingTier(limit=-1, price_per_1k=0.00)
        ]
        
        default_token_pricing = {
            "prompt": TokenTypePricing("prompt", default_tiers),
            "completion": TokenTypePricing("completion", default_tiers),
            "cached": TokenTypePricing("cached", default_tiers),
            "audio": TokenTypePricing("audio", default_tiers)
        }
        
        default_models = {
            "default:standard": ModelPricing("默认模型组", ["default"], "standard", default_token_pricing.copy()),
            "default:thinking": ModelPricing("默认模型组", ["default"], "thinking", default_token_pricing.copy())
        }
        
        providers = {
            "default": ProviderPricing("default", default_models)
        }
        
        # 保存默认配置到文件
        try:
            self.save_pricing_config(providers)
            logger.info(f"创建默认定价配置文件: {self.pricing_config_path}")
        except Exception as e:
            logger.error(f"创建默认定价配置文件失败: {str(e)}")
        
        return providers
    
    def _parse_provider_pricing(self, provider_id: str, provider_data: Dict[str, Any]) -> ProviderPricing:
        """解析提供商定价数据"""
        models = {}
        
        for model_data in provider_data.get("models", []):
            group_name = model_data["group_name"]
            model_names = model_data["model_names"]
            mode = model_data.get("mode", "standard")
            model_key = f"{group_name}:{mode}"
            
            # 解析token定价
            token_pricing = {}
            for pricing_data in model_data["token_pricing"]:
                token_type = pricing_data["token_type"]
                tiers = []
                for tier_data in pricing_data["tiers"]:
                    tiers.append(PricingTier(
                        limit=tier_data["limit"],
                        price_per_1k=tier_data["price_per_1k"]
                    ))
                token_pricing[token_type] = TokenTypePricing(token_type, tiers)
            
            models[model_key] = ModelPricing(group_name, model_names, mode, token_pricing)
        
        return ProviderPricing(provider_id, models)