"""洋葱架构 - Infrastructure层

Infrastructure层包含所有外部依赖的具体实现：
- 数据库访问（仓储实现）
- 外部API调用
- 文件系统操作
- 缓存服务
- 通知服务
- 指标收集

这一层实现了Domain和Application层定义的接口，
是整个洋葱架构中最外层的实现层。
"""

# 仓储实现
from .repositories import (
    SqliteUserRepository,
    SqliteApiKeyRepository, 
    SqliteModelRepository,
    SqliteUsageRecordRepository,
    SqliteVirtualModelRepository,
    ModelMetricsRepositoryImpl
)

# 外部服务实现
from .services import (
    FileProviderConfigService,
    HttpModelSyncService,
    InMemoryCacheService,
    LogNotificationService,
    DatabaseMetricsService
)

# 中间件服务
from .middleware_services import (
    CompositeAuthenticationService,
    RateLimitAuthorizationService,
    StructuredLoggingService
)

from .middleware_handlers import (
    AuthenticationMiddlewareHandler,
    AuthorizationMiddlewareHandler,
    LoggingMiddlewareHandler,
    MiddlewareChain
)

__all__ = [
    # 仓储实现
    'SqliteUserRepository',
    'SqliteApiKeyRepository',
    'SqliteModelRepository', 
    'SqliteUsageRecordRepository',
    'SqliteVirtualModelRepository',
    'ModelMetricsRepositoryImpl',
    
    # 外部服务实现
    'FileProviderConfigService',
    'HttpModelSyncService',
    'InMemoryCacheService',
    'LogNotificationService',
    'DatabaseMetricsService',
    
    # 中间件服务
    'CompositeAuthenticationService',
    'RateLimitAuthorizationService',
    'StructuredLoggingService',
    'AuthenticationMiddlewareHandler',
    'AuthorizationMiddlewareHandler',
    'LoggingMiddlewareHandler',
    'MiddlewareChain'
]