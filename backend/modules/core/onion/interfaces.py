"""洋葱架构 - 接口定义

包含仓储接口和外部服务接口，用于数据访问和外部系统集成
"""

from abc import ABC, abstractmethod
from typing import List, Optional, Dict, Any
from datetime import datetime

from .domain import (
    UserEntity, ApiKeyEntity, ModelEntity, UsageRecordEntity, ModelMetricsEntity,
    UserId, ApiKeyId, ModelId, ProviderId
)

# ============= 仓储接口 (Repository Interfaces) =============

class UserRepository(ABC):
    """用户仓储接口"""
    
    @abstractmethod
    def save(self, user: UserEntity) -> UserEntity:
        """保存用户"""
        pass
    
    @abstractmethod
    def find_by_id(self, user_id: UserId) -> Optional[UserEntity]:
        """根据ID查找用户"""
        pass
    
    @abstractmethod
    def find_by_username(self, username: str) -> Optional[UserEntity]:
        """根据用户名查找用户"""
        pass
    
    @abstractmethod
    def find_by_email(self, email: str) -> Optional[UserEntity]:
        """根据邮箱查找用户"""
        pass
    
    @abstractmethod
    def find_by_username_or_email(self, username: str, email: str) -> Optional[UserEntity]:
        """根据用户名或邮箱查找用户"""
        pass
    
    @abstractmethod
    def update(self, user: UserEntity) -> UserEntity:
        """更新用户"""
        pass
    
    @abstractmethod
    def delete(self, user_id: UserId) -> bool:
        """删除用户"""
        pass
    
    @abstractmethod
    def find_all(self) -> List[UserEntity]:
        """查找所有用户"""
        pass

class ApiKeyRepository(ABC):
    """API密钥仓储接口"""
    
    @abstractmethod
    def save(self, api_key: ApiKeyEntity) -> ApiKeyEntity:
        """保存API密钥"""
        pass
    
    @abstractmethod
    def find_by_id(self, api_key_id: ApiKeyId) -> Optional[ApiKeyEntity]:
        """根据ID查找API密钥"""
        pass
    
    @abstractmethod
    def find_by_key(self, key: str) -> Optional[ApiKeyEntity]:
        """根据密钥查找API密钥"""
        pass
    
    @abstractmethod
    def find_by_user_id(self, user_id: UserId) -> List[ApiKeyEntity]:
        """根据用户ID查找API密钥"""
        pass
    
    @abstractmethod
    def update(self, api_key: ApiKeyEntity) -> ApiKeyEntity:
        """更新API密钥"""
        pass
    
    @abstractmethod
    def delete(self, api_key_id: ApiKeyId) -> bool:
        """删除API密钥"""
        pass
    
    @abstractmethod
    def find_all(self) -> List[ApiKeyEntity]:
        """查找所有API密钥"""
        pass

class ModelRepository(ABC):
    """模型仓储接口"""
    
    @abstractmethod
    def save(self, model: ModelEntity) -> ModelEntity:
        """保存模型"""
        pass
    
    @abstractmethod
    def find_by_id(self, model_id: ModelId) -> Optional[ModelEntity]:
        """根据ID查找模型"""
        pass
    
    @abstractmethod
    def find_by_name(self, name: str) -> Optional[ModelEntity]:
        """根据名称查找模型"""
        pass
    
    @abstractmethod
    def find_by_provider_id(self, provider_id: ProviderId) -> List[ModelEntity]:
        """根据提供商ID查找模型"""
        pass
    
    @abstractmethod
    def update(self, model: ModelEntity) -> ModelEntity:
        """更新模型"""
        pass
    
    @abstractmethod
    def delete(self, model_id: ModelId) -> bool:
        """删除模型"""
        pass
    
    @abstractmethod
    def find_all(self) -> List[ModelEntity]:
        """查找所有模型"""
        pass
    
    @abstractmethod
    def find_available(self) -> List[ModelEntity]:
        """查找可用模型"""
        pass
    
    @abstractmethod
    def find_by_ids(self, model_ids: List[str], enabled_only: bool = False) -> List[ModelEntity]:
        """根据ID列表查找模型"""
        pass

class UsageRecordRepository(ABC):
    """使用记录仓储接口"""
    
    @abstractmethod
    def save(self, usage_record: UsageRecordEntity) -> UsageRecordEntity:
        """保存使用记录"""
        pass
    
    @abstractmethod
    def find_by_id(self, record_id: str) -> Optional[UsageRecordEntity]:
        """根据ID查找使用记录"""
        pass
    
    @abstractmethod
    def find_by_user_id(self, user_id: UserId, limit: Optional[int] = None) -> List[UsageRecordEntity]:
        """根据用户ID查找使用记录"""
        pass
    
    @abstractmethod
    def find_by_api_key_id(self, api_key_id: ApiKeyId, limit: Optional[int] = None) -> List[UsageRecordEntity]:
        """根据API密钥ID查找使用记录"""
        pass
    
    @abstractmethod
    def find_by_date_range(self, start_date: datetime, end_date: datetime) -> List[UsageRecordEntity]:
        """根据日期范围查找使用记录"""
        pass
    
    @abstractmethod
    def update(self, usage_record: UsageRecordEntity) -> UsageRecordEntity:
        """更新使用记录"""
        pass
    
    @abstractmethod
    def delete(self, record_id: str) -> bool:
        """删除使用记录"""
        pass
    
    @abstractmethod
    def find_all(self) -> List[UsageRecordEntity]:
        """查找所有使用记录"""
        pass
    
    @abstractmethod
    def find_by_filters(self, filters: Dict[str, Any], limit: Optional[int] = None, offset: Optional[int] = None) -> List[UsageRecordEntity]:
        """根据筛选条件查找使用记录"""
        pass
    
    @abstractmethod
    def find_by_criteria(self, start_date: Optional[datetime] = None,
                        end_date: Optional[datetime] = None,
                        model_name: Optional[str] = None,
                        virtual_model_name: Optional[str] = None,
                        provider_id: Optional[str] = None,
                        user_id: Optional[str] = None,
                        limit: Optional[int] = None,
                        offset: Optional[int] = None) -> List[UsageRecordEntity]:
        """根据多个条件查找使用记录"""
        pass
    
    @abstractmethod
    def count_by_criteria(self, start_date: Optional[datetime] = None,
                         end_date: Optional[datetime] = None,
                         model_name: Optional[str] = None,
                         virtual_model_name: Optional[str] = None,
                         provider_id: Optional[str] = None,
                         user_id: Optional[str] = None) -> int:
        """根据多个条件统计使用记录数量"""
        pass
    
    @abstractmethod
    def delete_before_date(self, cutoff_date: datetime) -> int:
        """删除指定日期之前的记录，返回删除数量"""
        pass
    
    @abstractmethod
    def delete_all(self) -> int:
        """删除所有记录，返回删除数量"""
        pass

class VirtualModelRepository(ABC):
    """虚拟模型仓储接口"""
    
    @abstractmethod
    def save(self, virtual_model: 'VirtualModelEntity') -> 'VirtualModelEntity':
        """保存虚拟模型"""
        pass
    
    @abstractmethod
    def find_by_id(self, model_id: str) -> Optional['VirtualModelEntity']:
        """根据ID查找虚拟模型"""
        pass
    
    @abstractmethod
    def find_all(self, include_disabled: bool = False) -> List['VirtualModelEntity']:
        """查找所有虚拟模型"""
        pass
    
    @abstractmethod
    def update(self, virtual_model: 'VirtualModelEntity') -> 'VirtualModelEntity':
        """更新虚拟模型"""
        pass
    
    @abstractmethod
    def delete(self, model_id: str) -> bool:
        """删除虚拟模型"""
        pass
    
    @abstractmethod
    def find_by_name(self, name: str) -> Optional['VirtualModelEntity']:
        """根据名称查找虚拟模型"""
        pass

class ModelRepository(ABC):
    """模型仓储接口"""
    
    @abstractmethod
    def save(self, model: 'ModelEntity') -> 'ModelEntity':
        """保存模型"""
        pass
    
    @abstractmethod
    def find_by_id(self, model_id: str) -> Optional['ModelEntity']:
        """根据ID查找模型"""
        pass
    
    @abstractmethod
    def find_all(self, enabled_only: bool = False) -> List['ModelEntity']:
        """查找所有模型"""
        pass
    
    @abstractmethod
    def find_by_ids(self, model_ids: List[str], enabled_only: bool = False) -> List['ModelEntity']:
        """根据ID列表查找模型"""
        pass
    
    @abstractmethod
    def update(self, model: 'ModelEntity') -> 'ModelEntity':
        """更新模型"""
        pass
    
    @abstractmethod
    def delete(self, model_id: str) -> bool:
        """删除模型"""
        pass

class ModelMetricsRepository(ABC):
    """模型指标仓储接口"""
    
    @abstractmethod
    def save(self, model_metrics: ModelMetricsEntity) -> ModelMetricsEntity:
        """保存模型指标"""
        pass
    
    @abstractmethod
    def find_by_model_id(self, model_id: str) -> Optional[ModelMetricsEntity]:
        """根据模型ID查找指标"""
        pass
    
    @abstractmethod
    def find_all(self) -> List[ModelMetricsEntity]:
        """查找所有模型指标"""
        pass
    
    @abstractmethod
    def update(self, model_metrics: ModelMetricsEntity) -> ModelMetricsEntity:
        """更新模型指标"""
        pass
    
    @abstractmethod
    def delete(self, model_id: str) -> bool:
        """删除模型指标"""
        pass

# ============= 外部服务接口 (External Service Interfaces) =============

class ProviderConfigService(ABC):
    """提供商配置服务接口"""
    
    @abstractmethod
    def load_config(self, config_name: str) -> Dict[str, Any]:
        """加载配置"""
        pass
    
    @abstractmethod
    def save_config(self, config_name: str, config_data: Dict[str, Any]) -> bool:
        """保存配置"""
        pass
    
    @abstractmethod
    def validate_config(self, config_data: Dict[str, Any]) -> bool:
        """验证配置"""
        pass
    
    @abstractmethod
    def get_all_configs(self) -> Dict[str, Dict[str, Any]]:
        """获取所有配置"""
        pass

class ModelSyncService(ABC):
    """模型同步服务接口"""
    
    @abstractmethod
    def start_sync(self) -> bool:
        """启动同步服务"""
        pass
    
    @abstractmethod
    def stop_sync(self) -> bool:
        """停止同步服务"""
        pass
    
    @abstractmethod
    def sync_models(self) -> bool:
        """同步模型"""
        pass
    
    @abstractmethod
    def is_running(self) -> bool:
        """检查服务是否运行"""
        pass

class CacheService(ABC):
    """缓存服务接口"""
    
    @abstractmethod
    def get(self, key: str) -> Optional[Any]:
        """获取缓存值"""
        pass
    
    @abstractmethod
    def set(self, key: str, value: Any, ttl: Optional[int] = None) -> bool:
        """设置缓存值"""
        pass
    
    @abstractmethod
    def delete(self, key: str) -> bool:
        """删除缓存值"""
        pass
    
    @abstractmethod
    def clear(self) -> bool:
        """清空缓存"""
        pass
    
    @abstractmethod
    def exists(self, key: str) -> bool:
        """检查键是否存在"""
        pass

class NotificationService(ABC):
    """通知服务接口"""
    
    @abstractmethod
    def send_notification(self, message: str, level: str = "info") -> bool:
        """发送通知"""
        pass
    
    @abstractmethod
    def send_error_notification(self, error: str, context: Optional[Dict[str, Any]] = None) -> bool:
        """发送错误通知"""
        pass
    
    @abstractmethod
    def send_warning_notification(self, warning: str, context: Optional[Dict[str, Any]] = None) -> bool:
        """发送警告通知"""
        pass

class MetricsService(ABC):
    """指标服务接口"""
    
    @abstractmethod
    def record_metric(self, name: str, value: float, tags: Optional[Dict[str, str]] = None) -> bool:
        """记录指标"""
        pass
    
    @abstractmethod
    def increment_counter(self, name: str, tags: Optional[Dict[str, str]] = None) -> bool:
        """增加计数器"""
        pass
    
    @abstractmethod
    def record_histogram(self, name: str, value: float, tags: Optional[Dict[str, str]] = None) -> bool:
        """记录直方图"""
        pass
    
    @abstractmethod
    def get_metrics(self, name: str) -> Optional[Dict[str, Any]]:
        """获取指标"""
        pass

class ConversationRepository(ABC):
    """对话仓储接口"""
    
    @abstractmethod
    def save(self, conversation: 'ConversationEntity') -> 'ConversationEntity':
        """保存对话"""
        pass
    
    @abstractmethod
    def get_by_id(self, conversation_id: 'ConversationId') -> Optional['ConversationEntity']:
        """根据ID获取对话"""
        pass
    
    @abstractmethod
    def get_by_user_id(self, user_id: 'UserId', limit: int = 50, offset: int = 0) -> List['ConversationEntity']:
        """根据用户ID获取对话列表"""
        pass
    
    @abstractmethod
    def delete(self, conversation_id: 'ConversationId') -> bool:
        """删除对话"""
        pass
    
    @abstractmethod
    def update(self, conversation: 'ConversationEntity') -> 'ConversationEntity':
        """更新对话"""
        pass
    
    @abstractmethod
    def find_by_title(self, user_id: 'UserId', title: str) -> Optional['ConversationEntity']:
        """根据标题查找对话"""
        pass