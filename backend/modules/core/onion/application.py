"""洋葱架构 - 应用层

包含应用服务接口和实现，协调领域实体和基础设施层
"""

from abc import ABC, abstractmethod
from typing import List, Optional, Dict, Any
from datetime import datetime

from .domain import (
    UserEntity, ApiKeyEntity, ModelEntity, UsageRecordEntity,
    UserId, ApiKeyId, ModelId, ProviderId, UsageMode
)

# ============= 应用服务接口 (Application Service Interfaces) =============

class UserApplicationService(ABC):
    """用户应用服务接口"""
    
    @abstractmethod
    def create_user(self, username: str, email: str, password: str, 
                   is_admin: bool = False) -> Dict[str, Any]:
        """创建用户"""
        pass
    
    @abstractmethod
    def authenticate_user(self, username: str, password: str) -> Dict[str, Any]:
        """用户认证"""
        pass
    
    @abstractmethod
    def get_user_by_id(self, user_id: str) -> Dict[str, Any]:
        """根据ID获取用户"""
        pass
    
    @abstractmethod
    def update_user(self, user_id: str, **kwargs) -> Dict[str, Any]:
        """更新用户信息"""
        pass
    
    @abstractmethod
    def change_password(self, user_id: str, old_password: str, 
                       new_password: str) -> Dict[str, Any]:
        """修改密码"""
        pass

class ApiKeyApplicationService(ABC):
    """API密钥应用服务接口"""
    
    @abstractmethod
    def create_api_key(self, name: str, expires_at: Optional[datetime] = None) -> Dict[str, Any]:
        """创建API密钥"""
        pass
    
    @abstractmethod
    def authenticate_api_key(self, key: str) -> Dict[str, Any]:
        """API密钥认证"""
        pass
    
    @abstractmethod
    def get_api_key_by_id(self, key_id: str) -> Dict[str, Any]:
        """根据ID获取API密钥"""
        pass
    
    @abstractmethod
    def list_api_keys(self) -> List[Dict[str, Any]]:
        """获取API密钥列表"""
        pass
    
    @abstractmethod
    def update_api_key(self, key_id: str, **kwargs) -> Dict[str, Any]:
        """更新API密钥"""
        pass
    
    @abstractmethod
    def delete_api_key(self, key_id: str) -> Dict[str, Any]:
        """删除API密钥"""
        pass

class ModelApplicationService(ABC):
    """模型应用服务接口"""
    
    @abstractmethod
    def get_models_info(self, search_query: Optional[str] = None, 
                       provider: Optional[str] = None,
                       include_disabled: bool = False,
                       include_unsynced: bool = False) -> List[Dict[str, Any]]:
        """获取模型信息列表"""
        pass
    
    @abstractmethod
    def get_model_config(self, model_id: str) -> Dict[str, Any]:
        """获取模型配置"""
        pass
    
    @abstractmethod
    def add_model(self, model_data: Dict[str, Any]) -> Dict[str, Any]:
        """添加模型"""
        pass
    
    @abstractmethod
    def update_model(self, model_id: str, model_data: Dict[str, Any]) -> Dict[str, Any]:
        """更新模型"""
        pass
    
    @abstractmethod
    def delete_model(self, model_id: str) -> Dict[str, Any]:
        """删除模型"""
        pass
    
    @abstractmethod
    def set_model_enabled(self, model_id: str, enabled: bool) -> Dict[str, Any]:
        """设置模型启用状态"""
        pass
    
    @abstractmethod
    def sync_models(self, provider_ids: Optional[List[str]] = None) -> Dict[str, Any]:
        """同步模型"""
        pass

class ProviderApplicationService(ABC):
    """提供商应用服务接口"""
    
    @abstractmethod
    def get_providers(self) -> List[Dict[str, Any]]:
        """获取提供商列表"""
        pass
    
    @abstractmethod
    def get_provider_by_id(self, provider_id: str) -> Dict[str, Any]:
        """根据ID获取提供商"""
        pass
    
    @abstractmethod
    def create_provider(self, provider_data: Dict[str, Any]) -> Dict[str, Any]:
        """创建提供商"""
        pass
    
    @abstractmethod
    def update_provider(self, provider_id: str, provider_data: Dict[str, Any]) -> Dict[str, Any]:
        """更新提供商"""
        pass
    
    @abstractmethod
    def delete_provider(self, provider_id: str) -> Dict[str, Any]:
        """删除提供商"""
        pass
    
    @abstractmethod
    def get_provider_api_keys(self, provider_id: str, enabled_only: bool = True) -> List[Dict[str, Any]]:
        """获取提供商的API密钥"""
        pass
    
    @abstractmethod
    def add_provider_api_key(self, provider_id: str, api_key_data: Dict[str, Any]) -> Dict[str, Any]:
        """为提供商添加API密钥"""
        pass
    
    @abstractmethod
    def update_provider_api_key(self, key_id: str, provider_id: str, 
                               api_key_data: Dict[str, Any]) -> Dict[str, Any]:
        """更新提供商的API密钥"""
        pass
    
    @abstractmethod
    def delete_provider_api_key(self, key_id: str) -> Dict[str, Any]:
        """删除提供商的API密钥"""
        pass

class UsageApplicationService(ABC):
    """使用统计应用服务接口"""
    
    @abstractmethod
    def record_usage(self, model_name: str, provider_id: str,
                    prompt_tokens: int = 0, completion_tokens: int = 0,
                    total_tokens: int = 0, cost: float = 0.0,
                    user_id: Optional[str] = None,
                    virtual_model_name: Optional[str] = None,
                    cached_tokens: int = 0, audio_tokens: int = 0,
                    reasoning_tokens: int = 0, request_id: Optional[str] = None,
                    mode: str = "standard") -> Dict[str, Any]:
        """记录使用情况"""
        pass
    
    @abstractmethod
    def get_usage_statistics(self, start_date: Optional[datetime] = None,
                           end_date: Optional[datetime] = None,
                           model_name: Optional[str] = None,
                           provider_id: Optional[str] = None,
                           user_id: Optional[str] = None) -> Dict[str, Any]:
        """获取使用统计"""
        pass
    
    @abstractmethod
    def get_usage_records(self, limit: int = 100, offset: int = 0,
                         model_name: Optional[str] = None,
                         provider_id: Optional[str] = None,
                         user_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """获取使用记录"""
        pass

class ConversationApplicationService:
    """对话应用服务接口 - 基础接口，支持动态方法实现"""

class ConfigManagementApplicationService:
    """配置管理应用服务接口"""
    
    def reload_config(self) -> Dict[str, Any]:
        """重新加载配置"""
        pass
    
    def sync_models(self, provider_ids: Optional[List[str]] = None) -> Dict[str, Any]:
        """同步模型"""
        pass
    
    def get_providers(self) -> List[Dict[str, Any]]:
        """获取提供商列表"""
        pass
    
    def get_provider_by_id(self, provider_id: str) -> Dict[str, Any]:
        """根据ID获取提供商"""
        pass
    
    def create_provider(self, provider_data: Dict[str, Any]) -> Dict[str, Any]:
        """创建提供商"""
        pass
    
    def update_provider(self, provider_id: str, provider_data: Dict[str, Any]) -> Dict[str, Any]:
        """更新提供商"""
        pass
    
    def delete_provider(self, provider_id: str) -> Dict[str, Any]:
        """删除提供商"""
        pass

class SystemManagementApplicationService(ABC):
    """系统管理应用服务接口"""
    
    @abstractmethod
    def get_system_info(self) -> Dict[str, Any]:
        """获取系统信息"""
        pass
    
    @abstractmethod
    def get_health_status(self) -> Dict[str, Any]:
        """获取健康状态"""
        pass
    
    @abstractmethod
    def get_metrics(self) -> Dict[str, Any]:
        """获取系统指标"""
        pass