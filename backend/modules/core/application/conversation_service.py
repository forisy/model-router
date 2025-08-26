"""对话应用服务实现

重构为符合洋葱架构的应用服务，保持动态转发机制但遵循依赖注入原则
"""

from typing import Dict, Any, Union, Tuple
from flask import Response
from modules.core.onion.application.interfaces import ConversationApplicationService as ConversationApplicationServiceInterface
from modules.core.onion.interfaces import ModelRepository, UsageRecordRepository, ProviderConfigService
from modules.models.service import ModelService
from modules.utils.global_logger import get_logger

logger = get_logger('core.conversation_service')


class ConversationApplicationService(ConversationApplicationServiceInterface):
    """对话应用服务 - 符合洋葱架构的动态转发实现"""
    
    def __init__(self, model_repository: ModelRepository, 
                 usage_repository: UsageRecordRepository,
                 provider_config_service: ProviderConfigService,
                 model_service: ModelService):
        """初始化应用服务，注入必要的依赖"""
        self.model_repository = model_repository
        self.usage_repository = usage_repository
        self.provider_config_service = provider_config_service
        self.model_service = model_service
    
    def __getattr__(self, method_name: str):
        """动态获取方法，临时保留向后兼容性"""
        if self.model_service and hasattr(self.model_service, method_name):
            def dynamic_method(model_name: str, request_data: Dict[str, Any]) -> Union[Response, Tuple[Dict, int]]:
                # 直接调用model_service的同名方法
                model_service_method = getattr(self.model_service, method_name)
                return model_service_method(model_name, request_data)
            return dynamic_method
        else:
            raise AttributeError(f"'{self.__class__.__name__}' object has no attribute '{method_name}'")