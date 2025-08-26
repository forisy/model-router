"""洋葱架构 - 领域层

包含领域实体、值对象和领域服务
基于实际的数据库模型结构设计
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Optional, Dict, Any, List
from enum import Enum

# ============= 值对象 (Value Objects) =============

@dataclass(frozen=True)
class UserId:
    """用户ID值对象"""
    value: str
    
    def __post_init__(self):
        if not self.value or not isinstance(self.value, str):
            raise ValueError("用户ID不能为空且必须为字符串")

@dataclass(frozen=True)
class ApiKeyId:
    """API密钥ID值对象"""
    value: str
    
    def __post_init__(self):
        if not self.value or not isinstance(self.value, str):
            raise ValueError("API密钥ID不能为空且必须为字符串")

@dataclass(frozen=True)
class ModelId:
    """模型ID值对象"""
    value: str
    
    def __post_init__(self):
        if not self.value or not isinstance(self.value, str):
            raise ValueError("模型ID不能为空且必须为字符串")

@dataclass(frozen=True)
class ProviderId:
    """提供商ID值对象"""
    value: str
    
    def __post_init__(self):
        if not self.value or not isinstance(self.value, str):
            raise ValueError("提供商ID不能为空且必须为字符串")

@dataclass(frozen=True)
class ModelMetricsId:
    """模型指标ID值对象"""
    value: str
    
    def __post_init__(self):
        if not self.value or not isinstance(self.value, str):
            raise ValueError("模型指标ID不能为空且必须为字符串")

@dataclass(frozen=True)
class UsageRecordId:
    """使用记录ID值对象"""
    value: int
    
    def __post_init__(self):
        if not isinstance(self.value, int) or self.value <= 0:
            raise ValueError("使用记录ID必须为正整数")

class AuthenticationType(Enum):
    """认证类型枚举"""
    BEARER = "bearer"
    API_KEY = "apikey"
    NONE = "none"

class UsageMode(Enum):
    """使用模式枚举"""
    STANDARD = "standard"
    STREAMING = "streaming"
    BATCH = "batch"
    THINKING = "thinking"

# ============= 领域实体 (Domain Entities) =============

class UserEntity:
    """用户领域实体"""
    
    def __init__(self, id: UserId, username: str, email: str, 
                 password_hash: str, password_salt: str, is_active: bool = True, 
                 is_admin: bool = False, created_at: Optional[datetime] = None,
                 updated_at: Optional[datetime] = None,
                 last_login: Optional[datetime] = None):
        self.id = id
        self.username = username
        self.email = email
        self.password_hash = password_hash
        self.password_salt = password_salt
        self.is_active = is_active
        self.is_admin = is_admin
        self.created_at = created_at or datetime.utcnow()
        self.updated_at = updated_at or datetime.utcnow()
        self.last_login = last_login
    
    def activate(self):
        """激活用户"""
        self.is_active = True
        self.updated_at = datetime.utcnow()
    
    def deactivate(self):
        """停用用户"""
        self.is_active = False
        self.updated_at = datetime.utcnow()
    
    def update_last_login(self):
        """更新最后登录时间"""
        self.last_login = datetime.utcnow()
        self.updated_at = datetime.utcnow()
    
    def is_authenticated(self) -> bool:
        """检查用户是否已认证"""
        return self.is_active

class ApiKeyEntity:
    """API密钥领域实体"""
    
    def __init__(self, id: ApiKeyId, user_id: Optional[UserId], name: str,
                 key: str, is_active: bool = True,
                 created_at: Optional[datetime] = None,
                 updated_at: Optional[datetime] = None,
                 last_used_at: Optional[datetime] = None,
                 expires_at: Optional[datetime] = None):
        self.id = id
        self.user_id = user_id
        self.name = name
        self.key = key
        self.is_active = is_active
        self.created_at = created_at or datetime.utcnow()
        self.updated_at = updated_at or datetime.utcnow()
        self.last_used_at = last_used_at
        self.expires_at = expires_at
    
    def activate(self):
        """激活API密钥"""
        self.is_active = True
        self.updated_at = datetime.utcnow()
    
    def deactivate(self):
        """停用API密钥"""
        self.is_active = False
        self.updated_at = datetime.utcnow()
    
    def update_last_used(self):
        """更新最后使用时间"""
        self.last_used_at = datetime.utcnow()
    
    def is_expired(self) -> bool:
        """检查是否已过期"""
        if self.expires_at is None:
            return False
        return datetime.utcnow() > self.expires_at
    
    def is_usable(self) -> bool:
        """检查是否可用"""
        return self.is_active and not self.is_expired()

class ModelEntity:
    """模型领域实体"""
    
    def __init__(self, model_id: ModelId, config_json: str, 
                 enabled: bool = True, synced: bool = True,
                 display_name: Optional[str] = None, description: Optional[str] = None,
                 capabilities: Optional[str] = None, pricing_info: Optional[str] = None,
                 created_at: Optional[datetime] = None, updated_at: Optional[datetime] = None):
        self.id = model_id
        self.config_json = config_json
        self.enabled = enabled
        self.synced = synced
        self.display_name = display_name
        self.description = description
        self.capabilities = capabilities
        self.pricing_info = pricing_info
        self.created_at = created_at or datetime.utcnow()
        self.updated_at = updated_at or datetime.utcnow()
        self._config_dict = None
    
    @property
    def config(self) -> Dict[str, Any]:
        """获取配置字典"""
        if self._config_dict is None:
            import json
            self._config_dict = json.loads(self.config_json)
        return self._config_dict
    
    @property
    def provider_id(self) -> ProviderId:
        """获取提供商ID"""
        return ProviderId(self.config.get('provider', ''))
    
    @property
    def name(self) -> str:
        """获取模型名称"""
        return self.config.get('name', self.id.value)
    
    def enable(self):
        """启用模型"""
        self.enabled = True
    
    def disable(self):
        """禁用模型"""
        self.enabled = False
    
    def mark_synced(self):
        """标记为已同步"""
        self.synced = True
    
    def mark_unsynced(self):
        """标记为未同步"""
        self.synced = False
    
    def update_config(self, new_config: Dict[str, Any]):
        """更新配置"""
        import json
        self.config_json = json.dumps(new_config)
        self._config_dict = new_config
        self.mark_unsynced()

class UsageRecordEntity:
    """使用记录领域实体"""
    
    def __init__(self, model_name: str, provider_id: ProviderId,
                 prompt_tokens: int = 0, completion_tokens: int = 0,
                 total_tokens: int = 0, cost: float = 0.0,
                 user_id: Optional[UserId] = None,
                 virtual_model_name: Optional[str] = None,
                 cached_tokens: int = 0, audio_tokens: int = 0,
                 reasoning_tokens: int = 0, request_id: Optional[str] = None,
                 mode: UsageMode = UsageMode.STANDARD,
                 timestamp: Optional[datetime] = None,
                 record_id: Optional[int] = None):
        self.id = record_id
        self.model_name = model_name
        self.virtual_model_name = virtual_model_name
        self.provider_id = provider_id
        self.user_id = user_id
        self.prompt_tokens = prompt_tokens
        self.completion_tokens = completion_tokens
        self.total_tokens = total_tokens
        self.cached_tokens = cached_tokens
        self.audio_tokens = audio_tokens
        self.reasoning_tokens = reasoning_tokens
        self.cost = cost
        self.timestamp = timestamp or datetime.now(timezone.utc).replace(tzinfo=None)
        self.request_id = request_id
        self.mode = mode
    
    def calculate_total_tokens(self) -> int:
        """计算总token数"""
        return (self.prompt_tokens + self.completion_tokens + 
                self.cached_tokens + self.audio_tokens + self.reasoning_tokens)
    
    def update_cost(self, new_cost: float):
        """更新成本"""
        self.cost = new_cost

class ModelMetricsEntity:
    """模型指标领域实体"""
    
    def __init__(self, model_id: ModelId,
                 capabilities: Optional[Dict[str, Any]] = None,
                 performance: Optional[Dict[str, Any]] = None,
                 quality: Optional[Dict[str, Any]] = None,
                 cost: Optional[Dict[str, Any]] = None,
                 special_features: Optional[List[str]] = None):
        self.model_id = model_id
        self.capabilities = capabilities or {}
        self.performance = performance or {}
        self.quality = quality or {}
        self.cost = cost or {}
        self.special_features = special_features or []
    
    def update_capabilities(self, capabilities: Dict[str, Any]):
        """更新能力指标"""
        self.capabilities.update(capabilities)
    
    def update_performance(self, performance: Dict[str, Any]):
        """更新性能指标"""
        self.performance.update(performance)
    
    def update_quality(self, quality: Dict[str, Any]):
        """更新质量指标"""
        self.quality.update(quality)
    
    def update_cost_metrics(self, cost: Dict[str, Any]):
        """更新成本指标"""
        self.cost.update(cost)
    
    def add_special_feature(self, feature: str):
        """添加特殊功能"""
        if feature not in self.special_features:
            self.special_features.append(feature)
    
    def remove_special_feature(self, feature: str):
        """移除特殊功能"""
        if feature in self.special_features:
            self.special_features.remove(feature)
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            'capabilities': self.capabilities,
            'performance': self.performance,
            'quality': self.quality,
            'cost': self.cost,
            'special_features': self.special_features
        }

# 对话相关值对象和实体
class ConversationId:
    """对话ID值对象"""
    
    def __init__(self, value: str):
        if not value or not isinstance(value, str):
            raise ValueError("对话ID必须是非空字符串")
        self.value = value
    
    def __str__(self):
        return self.value
    
    def __eq__(self, other):
        return isinstance(other, ConversationId) and self.value == other.value
    
    def __hash__(self):
        return hash(self.value)

class ConversationEntity:
    """对话领域实体"""
    
    def __init__(self, id: ConversationId, user_id: UserId, title: str,
                 created_at, updated_at, messages: List[Dict[str, Any]] = None,
                 metadata: Dict[str, Any] = None):
        self.id = id
        self.user_id = user_id
        self.title = title
        self.created_at = created_at
        self.updated_at = updated_at
        self.messages = messages or []
        self.metadata = metadata or {}
    
    def add_message(self, role: str, content: str, metadata: Dict[str, Any] = None):
        """添加消息"""
        from datetime import datetime
        message = {
            "role": role,
            "content": content,
            "timestamp": datetime.now().isoformat(),
            "metadata": metadata or {}
        }
        self.messages.append(message)
        self.updated_at = datetime.now()
    
    def update_title(self, new_title: str):
        """更新标题"""
        self.title = new_title
        from datetime import datetime
        self.updated_at = datetime.now()
    
    def get_message_count(self) -> int:
        """获取消息数量"""
        return len(self.messages)
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            'id': self.id.value,
            'user_id': self.user_id.value,
            'title': self.title,
            'created_at': self.created_at.isoformat() if hasattr(self.created_at, 'isoformat') else str(self.created_at),
            'updated_at': self.updated_at.isoformat() if hasattr(self.updated_at, 'isoformat') else str(self.updated_at),
            'messages': self.messages,
            'metadata': self.metadata,
            'message_count': self.get_message_count()
        }

# ============= 领域服务接口 (Domain Service Interfaces) =============

class UserDomainService(ABC):
    """用户领域服务接口"""
    
    @abstractmethod
    def authenticate_user(self, username: str, password: str) -> Optional[UserEntity]:
        """用户认证"""
        pass
    
    @abstractmethod
    def is_username_available(self, username: str) -> bool:
        """检查用户名是否可用"""
        pass

# ============= 虚拟模型领域 (Virtual Model Domain) =============

@dataclass
class VirtualModelId:
    """虚拟模型ID值对象"""
    value: str
    
    def __post_init__(self):
        if not self.value or not isinstance(self.value, str):
            raise ValueError("虚拟模型ID不能为空")
    
    @classmethod
    def generate(cls) -> 'VirtualModelId':
        """生成新的虚拟模型ID"""
        import uuid
        return cls(str(uuid.uuid4()))

class VirtualModelStrategy(Enum):
    """虚拟模型路由策略"""
    ROUND_ROBIN = "round_robin"
    RANDOM = "random"
    WEIGHTED = "weighted"
    FAILOVER = "failover"

@dataclass
class VirtualModelEntity:
    """虚拟模型实体"""
    id: VirtualModelId
    name: str
    description: Optional[str]
    model_ids: List[str]
    enabled: bool
    strategy: VirtualModelStrategy
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    
    def __post_init__(self):
        if not self.name:
            raise ValueError("虚拟模型名称不能为空")
        if not self.model_ids:
            raise ValueError("虚拟模型必须包含至少一个模型")
        if self.created_at is None:
            self.created_at = datetime.utcnow()
        if self.updated_at is None:
            self.updated_at = datetime.utcnow()
    
    def add_model(self, model_id: str):
        """添加模型"""
        if model_id not in self.model_ids:
            self.model_ids.append(model_id)
            self.updated_at = datetime.utcnow()
    
    def remove_model(self, model_id: str):
        """移除模型"""
        if model_id in self.model_ids:
            self.model_ids.remove(model_id)
            self.updated_at = datetime.utcnow()
            if not self.model_ids:
                raise ValueError("虚拟模型必须包含至少一个模型")
    
    def enable(self):
        """启用虚拟模型"""
        self.enabled = True
        self.updated_at = datetime.utcnow()
    
    def disable(self):
        """禁用虚拟模型"""
        self.enabled = False
        self.updated_at = datetime.utcnow()
    
    def update_strategy(self, strategy: VirtualModelStrategy):
        """更新路由策略"""
        self.strategy = strategy
        self.updated_at = datetime.utcnow()
    
    @abstractmethod
    def is_email_available(self, email: str) -> bool:
        """检查邮箱是否可用"""
        pass

class ModelDomainService(ABC):
    """模型领域服务接口"""
    
    @abstractmethod
    def is_model_available(self, model_id: ModelId, provider_id: ProviderId) -> bool:
        """检查模型是否可用"""
        pass
    
    @abstractmethod
    def get_model_pricing(self, model_id: ModelId) -> Dict[str, float]:
        """获取模型定价信息"""
        pass
    
    @abstractmethod
    def calculate_usage_cost(self, usage_record: UsageRecordEntity) -> float:
        """计算使用成本"""
        pass

class ApiKeyDomainService(ABC):
    """API密钥领域服务接口"""
    
    @abstractmethod
    def select_api_key(self, provider_id: ProviderId) -> Optional[ApiKeyEntity]:
        """选择可用的API密钥"""
        pass
    
    @abstractmethod
    def validate_api_key_format(self, api_key: str, provider_id: ProviderId) -> bool:
        """验证API密钥格式"""
        pass