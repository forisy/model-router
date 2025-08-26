import random
from modules.utils.global_logger import get_logger
from typing import Dict, Any, Optional
from modules.utils.env import resolve_env

from modules.auth.factories.authentication_strategy_factory import AuthenticationStrategyFactory
from .base import AuthenticationStrategy
from modules.models.manager import ModelManager

logger = get_logger('auth.strategies.bearer')

@AuthenticationStrategyFactory.register_strategy("bearer")
class BearerAuthStrategy(AuthenticationStrategy):
    def __init__(self, config, model_manager):
        self.config = config
        self.model_manager = model_manager

    def apply_authentication(self, request_kwargs: Dict[str, Any], provider_id: Optional[str] = None) -> Dict[str, Any]:
        header_name = self.config.get("header", "Authorization")

        # 从配置中获取 token，并解析环境变量
        token_to_use = resolve_env(self.config.get("token", ""))

        if provider_id:
            # 尝试从 API Key 池中获取密钥
            api_keys = self.model_manager.get_api_keys_by_provider(provider_id, enabled_only=True)
            if api_keys:
                # 随机选择一个启用的 API 密钥
                selected_key = random.choice(api_keys)
                token_to_use = selected_key.get('api_key', '')
                logger.info(f"为 Provider {provider_id} 选择了 API 密钥: {token_to_use[:8]}...")  # 只显示前8位
            else:
                logger.warning(f"Provider {provider_id} 的 API 密钥池为空或不存在，将使用默认 token。")
        
        # 检查 token 是否为空
        if not token_to_use:
            raise ValueError(f"Bearer token for provider {provider_id} is empty or not found.")
        
        # 应用 Bearer 认证
        request_kwargs["headers"][header_name] = f"Bearer {token_to_use}"
        logger.debug(f"应用 Bearer 认证: Header={header_name}, Token长度={len(token_to_use)}")

        return request_kwargs