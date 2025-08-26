"""定价应用服务"""

import json
import logging
import time
from typing import Dict, Any, Optional
from ..domain.pricing_interfaces import PricingRepository
from ..domain.pricing_entities import ProviderPricing, ModelPricing, TokenTypePricing, PricingTier

from modules.utils.global_logger import get_logger

logger = get_logger('core.pricing_service')


class PricingApplicationService:
    """定价应用服务"""
    
    def __init__(self, pricing_repository: PricingRepository):
        self.pricing_repository = pricing_repository
        self.providers = {}
        self._cache = {}  # 添加缓存字典
        self._cache_ttl = 60  # 缓存有效期60秒
        self._load_pricing_config()
    
    def _load_pricing_config(self):
        """加载定价配置"""
        try:
            self.providers = self.pricing_repository.load_pricing_config()
            logger.info(f"成功加载成本策略配置，包含 {len(self.providers)} 个提供商")
        except Exception as e:
            logger.error(f"加载成本策略配置失败: {str(e)}")
            # 创建默认配置
            self.providers = self.pricing_repository.create_default_config()
    
    def calculate_cost(self, provider_id: str, model_name: str, token_usage: Dict[str, int], 
                      mode: str = "standard") -> float:
        """
        计算使用成本
        
        :param provider_id: 提供商ID
        :param model_name: 模型名称
        :param token_usage: token使用情况，如 {"prompt": 100, "completion": 200, "image": 1}
        :param mode: 模式（standard, thinking, fast等）
        :return: 成本金额
        """
        try:
            # 生成缓存键
            cache_key = f"{provider_id}:{model_name}:{mode}:{json.dumps(token_usage, sort_keys=True)}"
            
            # 检查缓存
            cached_cost = self._get_cached_cost(cache_key)
            if cached_cost is not None:
                logger.debug(f"从缓存获取成本计算结果: 提供商={provider_id}, 模型={model_name}, 模式={mode}")
                return cached_cost
            
            # 计算成本
            cost = self._compute_cost(provider_id, model_name, token_usage, mode)
            
            # 缓存结果
            self._cache_result(cache_key, cost)
            
            return cost
        except Exception as e:
            logger.error(f"计算成本失败: {str(e)}")
            return 0.0

    def _get_cached_cost(self, cache_key: str) -> Optional[float]:
        """获取缓存的成本"""
        if cache_key in self._cache:
            cached_result = self._cache[cache_key]
            # 检查缓存是否过期
            if time.time() - cached_result['timestamp'] < self._cache_ttl:
                return cached_result['cost']
        return None

    def _compute_cost(self, provider_id: str, model_name: str, token_usage: Dict[str, int], mode: str) -> float:
        """计算成本"""
        # 获取提供商定价
        provider_pricing = self.providers.get(provider_id)
        if not provider_pricing:
            # 如果找不到提供商定价，使用默认定价
            provider_pricing = self.providers.get("default")
        
        if not provider_pricing:
            logger.warning(f"未找到提供商 {provider_id} 或默认成本策略")
            return 0.0
        
        # 获取模型定价
        model_pricing = provider_pricing.get_model_pricing(model_name, mode)
        if not model_pricing:
            # 如果找不到模型定价，尝试使用默认模型定价
            model_pricing = provider_pricing.get_model_pricing("default", mode)
        
        if not model_pricing:
            logger.warning(f"未找到模型 {model_name} 的成本策略")
            return 0.0
        
        # 计算成本
        cost = model_pricing.calculate_cost(token_usage)
        logger.debug(f"计算成本: 提供商={provider_id}, 模型={model_name}, 模式={mode}, "
                    f"模型组={model_pricing.group_name}, 用量={token_usage}, 成本=${cost}")
        
        return cost

    def _cache_result(self, cache_key: str, cost: float):
        """缓存结果"""
        self._cache[cache_key] = {
            'cost': cost,
            'timestamp': time.time()
        }
    
    def get_provider_pricing(self, provider_id: str) -> Optional[ProviderPricing]:
        """获取提供商定价信息"""
        return self.providers.get(provider_id)
    
    def update_config(self, config: Dict[str, Any]) -> bool:
        """更新定价配置"""
        try:
            # 解析配置数据
            providers = {}
            for provider_id, provider_data in config.get("providers", {}).items():
                providers[provider_id] = self._parse_provider_pricing(provider_id, provider_data)
            
            # 保存配置到文件
            success = self.pricing_repository.save_pricing_config(providers)
            if success:
                logger.info("成本策略配置更新成功")
                # 更新内存中的配置
                self.providers = providers
                # 清空缓存
                self._cache = {}
            else:
                logger.error("保存成本策略配置失败")
            
            return success
        except Exception as e:
            logger.error(f"更新成本策略配置失败: {str(e)}")
            return False
    
    def reload_config(self):
        """重新加载定价配置"""
        self.providers = {}
        self._cache = {}  # 清空缓存
        self._load_pricing_config()
        logger.info("重新加载成本策略配置完成")
    
    def get_all_providers(self) -> Dict[str, ProviderPricing]:
        """获取所有提供商定价信息"""
        return self.providers.copy()
    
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