from modules.utils.global_logger import get_logger
from typing import Dict, Any, Optional
from modules.utils.env import resolve_env
from .base import AuthenticationStrategy
from modules.auth.factories.authentication_strategy_factory import AuthenticationStrategyFactory

logger = get_logger('auth.strategies.query_key')

@AuthenticationStrategyFactory.register_strategy("query_key")
class QueryKeyAuthStrategy(AuthenticationStrategy):
    def __init__(self, config, model_manager):
        self.config = config
        self.model_manager = model_manager

    def apply_authentication(self, request_kwargs: Dict[str, Any], provider_id: Optional[str] = None) -> Dict[str, Any]:
        # 获取查询参数配置
        query_param_name = self.config.get("query_param", "key")
        
        # 获取要使用的密钥，并解析环境变量
        key_to_use = resolve_env(self.config.get("key", ""))
        
        # 如果提供了 provider_id，尝试从 API Key 池中选择一个密钥
        if provider_id:
            api_keys = self.model_manager.get_api_keys_by_provider(provider_id, enabled_only=True)
            if api_keys:
                # 选择第一个可用的密钥
                selected_key = api_keys[0]
                key_to_use = selected_key.get('api_key', '')
                logger.info(f"为 Provider {provider_id} 选择了 API 密钥: {key_to_use[:8]}...")
            else:
                logger.warning(f"Provider {provider_id} 的 API 密钥池为空或不存在，将使用默认 key。")
        
        if not key_to_use:
            raise ValueError(f"Query key for provider {provider_id} is empty or not found.")
        
        # 添加查询参数
        if 'params' not in request_kwargs:
            request_kwargs['params'] = {}
        request_kwargs['params'][query_param_name] = key_to_use
        
        logger.info(f"应用 Query Key 认证: 参数名={query_param_name}, Provider={provider_id}")
        return request_kwargs