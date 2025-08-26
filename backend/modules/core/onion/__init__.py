"""洋葱架构核心层

这个模块包含了洋葱架构的核心组件：
- Domain: 领域实体、值对象和领域服务
- Application: 应用服务接口
- Infrastructure: 仓储接口和外部服务接口
"""

# 导入领域层组件
from modules.core.onion.domain import (
    # 值对象
    UserId, ApiKeyId, ModelId, ProviderId,
    AuthenticationType, UsageMode,
    # 领域实体
    UserEntity, ApiKeyEntity, ModelEntity, UsageRecordEntity,
    # 领域服务接口
    UserDomainService, ModelDomainService, ApiKeyDomainService
)

# 导入应用层组件
from .application import (
    MiddlewareApplicationService
)

# 导入基础设施层接口（从interfaces.py文件）
from .interfaces import (
    # 仓储接口
    UserRepository, ApiKeyRepository, ModelRepository, UsageRecordRepository,
    # 外部服务接口
    ProviderConfigService, ModelSyncService, CacheService, 
    NotificationService, MetricsService
)

# 导入基础设施层实现（从infrastructure包）
try:
    from .infrastructure import (
        # 仓储实现
        SqliteUserRepository, SqliteApiKeyRepository, SqliteModelRepository, SqliteUsageRecordRepository,
        # 外部服务实现
        FileProviderConfigService, HttpModelSyncService, InMemoryCacheService, 
        LogNotificationService, DatabaseMetricsService
    )
except ImportError:
    # 如果导入失败，说明infrastructure包还没有正确设置
    pass

__all__ = [
    # Domain层 - 值对象
    'UserId', 'ApiKeyId', 'ModelId', 'ProviderId',
    'AuthenticationType', 'UsageMode',
    
    # Domain层 - 领域实体
    'UserEntity', 'ApiKeyEntity', 'ModelEntity', 'UsageRecordEntity',
    
    # Domain层 - 领域服务接口
    'UserDomainService', 'ModelDomainService', 'ApiKeyDomainService',
    
    # Application层 - 应用服务接口
    'MiddlewareApplicationService',
    
    # Infrastructure层 - 仓储接口
    'UserRepository', 'ApiKeyRepository', 'ModelRepository', 'UsageRecordRepository',
    
    # Infrastructure层 - 外部服务接口
    'ProviderConfigService', 'ModelSyncService', 'CacheService',
    'NotificationService', 'MetricsService',
]