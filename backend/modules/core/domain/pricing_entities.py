"""定价领域实体"""

from typing import Dict, Any, List, Optional
from dataclasses import dataclass


@dataclass
class PricingTier:
    """价格阶梯实体"""
    limit: int  # 阶梯上限（1K token数）
    price_per_1k: float  # 每1K token的价格（人民币）

    def to_dict(self) -> Dict[str, Any]:
        return {
            "limit": self.limit,
            "price_per_1k": self.price_per_1k
        }


@dataclass
class TokenTypePricing:
    """Token类型定价实体"""
    token_type: str
    tiers: List[PricingTier]
    
    def calculate_cost(self, token_count: int, token_type: str = None, all_token_usage: Dict[str, int] = None) -> float:
        """计算指定token数的成本
        :param token_count: token数量
        :param token_type: token类型（用于特殊处理）
        :param all_token_usage: 所有token使用情况（用于特殊处理）
        """
        if token_count <= 0:
            return 0.0
            
        # 特殊处理prompt类型，需要减去cached和audio tokens
        if token_type == "prompt" and all_token_usage:
            # 从prompt_tokens中减去cached_tokens和audio_tokens
            adjusted_count = token_count
            cached_tokens = all_token_usage.get("cached", 0)
            audio_tokens = all_token_usage.get("audio", 0)
            adjusted_count = max(0, adjusted_count - cached_tokens - audio_tokens)
            token_count = adjusted_count
            
        total_cost = 0.0
        remaining_tokens = token_count
        processed_tokens = 0  # 以1K token为单位
        
        for tier in self.tiers:
            # 计算当前阶梯的1K token数
            if tier.limit == -1:  # -1表示无限大
                tier_tokens_k = remaining_tokens / 1000.0
            else:
                # 将限额从1K单位转换为实际token数进行比较
                tier_limit_tokens = tier.limit * 1000
                if tier_limit_tokens > processed_tokens * 1000:
                    tier_tokens_k = min(remaining_tokens / 1000.0, tier.limit - processed_tokens)
                else:
                    tier_tokens_k = 0
            
            # 计算当前阶梯的成本（价格已经是每1K token的价格）
            tier_cost = tier_tokens_k * tier.price_per_1k
            total_cost += tier_cost
            
            # 更新剩余token数和已处理的1K token数
            tokens_used = tier_tokens_k * 1000
            remaining_tokens -= tokens_used
            processed_tokens += tier_tokens_k
            
            # 如果没有剩余token，结束计算
            if remaining_tokens <= 0:
                break
                
            # 如果是无限大阶梯，处理完所有剩余token
            if tier.limit == -1:
                break
        
        return round(total_cost, 6)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "token_type": self.token_type,
            "tiers": [tier.to_dict() for tier in self.tiers]
        }


@dataclass
class ModelPricing:
    """模型组定价实体"""
    group_name: str
    model_names: List[str]
    mode: str
    token_pricing: Dict[str, TokenTypePricing]
    
    def calculate_cost(self, token_usage: Dict[str, int]) -> float:
        """根据token使用情况计算总成本"""
        total_cost = 0.0
        for token_type, count in token_usage.items():
            # reasoning token不参与成本计算
            if token_type == "reasoning":
                continue
                
            if token_type in self.token_pricing:
                cost = self.token_pricing[token_type].calculate_cost(count, token_type, token_usage)
                total_cost += cost
        return round(total_cost, 6)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "group_name": self.group_name,
            "model_names": self.model_names,
            "mode": self.mode,
            "token_pricing": [pricing.to_dict() for pricing in self.token_pricing.values()]
        }


@dataclass
class ProviderPricing:
    """提供商定价实体"""
    provider_id: str
    models: Dict[str, ModelPricing]
    
    def get_model_pricing(self, model_name: str, mode: str = "standard") -> Optional[ModelPricing]:
        """获取指定模型和模式的定价"""
        # 限制只支持 standard 和 thinking 模式
        if mode not in ["standard", "thinking"]:
            mode = "standard"
            
        # 遍历所有模型组，查找包含指定模型名称的组
        for model_key, model_pricing in self.models.items():
            # 检查模式是否匹配
            if model_pricing.mode == mode:
                # 检查模型名称是否在模型组中
                if model_name in model_pricing.model_names:
                    return model_pricing
        
        # 如果没有找到匹配的模型组，尝试查找标准模式的匹配
        if mode != "standard":
            return self.get_model_pricing(model_name, "standard")
            
        return None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "provider_id": self.provider_id,
            "models": [model.to_dict() for model in self.models.values()]
        }