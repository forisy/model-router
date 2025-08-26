"""服务工厂模块"""

from modules.utils.global_logger import get_logger
from typing import Optional
from sqlalchemy.orm import sessionmaker
from modules.core.container import container, register_service, get_service
from modules.utils.path_manager import path_manager

logger = get_logger('core.service_factory')


class ServiceFactory:
    """服务工厂类，负责创建和配置所有服务"""
    
    def __init__(self):
        self._initialized = False
    
    def initialize_services(self, db_path: Optional[str] = None) -> None:
        """初始化所有服务"""
        if self._initialized:
            logger.warning("服务已经初始化，跳过重复初始化")
            return
        
        try:
            # 设置默认数据库路径
            if db_path is None:
                db_path = f'sqlite:///{path_manager.db_path}'
            
            # 初始化核心服务
            self._initialize_core_services(db_path)
            
            # 初始化基础设施层服务
            self._initialize_infrastructure_services()
            
            # 初始化应用服务
            self._initialize_application_services()
            
            # 初始化中间件服务
            self._initialize_middleware_services()
            
            self._initialized = True
            logger.info("所有服务初始化完成")
            
        except Exception as e:
            logger.error(f"服务初始化失败: {str(e)}")
            raise

    def _initialize_core_services(self, db_path: str):
        """初始化核心服务"""
        from modules.models import ModelManager
        
        # 创建核心服务
        model_manager = ModelManager(db_path=db_path)
        register_service('model_manager', model_manager)
        
        # 创建并注册新的定价服务（洋葱架构）
        from modules.core.infrastructure.pricing_repository import FilePricingRepository
        from modules.core.application.pricing_service import PricingApplicationService
        pricing_repository = FilePricingRepository()
        pricing_service = PricingApplicationService(pricing_repository)
        register_service('pricing_service', pricing_service)
        
        # 保持向后兼容性，注册旧的pricing_manager别名
        register_service('pricing_manager', pricing_service)

    def _initialize_infrastructure_services(self):
        """初始化基础设施层服务"""
        from sqlalchemy.orm import sessionmaker
        from modules.core.onion.infrastructure import (
            SqliteModelRepository, SqliteUsageRecordRepository,
            FileProviderConfigService, HttpModelSyncService,
            InMemoryCacheService, LogNotificationService,
            DatabaseMetricsService
        )
        from modules.core.onion.infrastructure.repositories import (
            SqliteUserRepository, SqliteApiKeyRepository, ModelMetricsRepositoryImpl
        )
        
        model_manager = get_service('model_manager')
        
        # 创建Infrastructure层实例
        model_repo = SqliteModelRepository(model_manager.engine)
        usage_repo = SqliteUsageRecordRepository(model_manager.engine)
        user_repo = SqliteUserRepository(sessionmaker(bind=model_manager.engine))
        api_key_repo = SqliteApiKeyRepository(model_manager.engine)
        model_metrics_repo = ModelMetricsRepositoryImpl(sessionmaker(bind=model_manager.engine))
        provider_config_service = FileProviderConfigService()
        model_sync_service_impl = HttpModelSyncService(provider_config_service)
        cache_service = InMemoryCacheService()
        notification_service = LogNotificationService()
        metrics_service = DatabaseMetricsService(usage_repo)
        
        # 注册Infrastructure层服务
        register_service('model_repository', model_repo)
        register_service('usage_repository', usage_repo)
        register_service('user_repository', user_repo)
        register_service('api_key_repository', api_key_repo)
        register_service('model_metrics_repository', model_metrics_repo)
        register_service('provider_config_service', provider_config_service)
        register_service('model_sync_service_impl', model_sync_service_impl)
        register_service('cache_service', cache_service)
        register_service('notification_service', notification_service)
        register_service('metrics_service', metrics_service)
        
        # 创建用量应用服务（洋葱架构）
        from modules.core.application.usage_service import UsageApplicationService
        usage_app_service = UsageApplicationService(usage_repo)
        register_service('usage_application_service', usage_app_service)

    def _initialize_application_services(self):
        """初始化应用服务"""
        from modules.models import ModelService, ModelSyncService
        from modules.core.application.conversation_service import ConversationApplicationService as ConversationServiceImpl
        from modules.core.application.config_management_service import ConfigManagementApplicationService as ConfigServiceImpl
        from modules.core.application.system_management_service import SystemManagementApplicationService
        from modules.core.application.user_service import UserApplicationService
        from modules.core.application.api_key_service import ApiKeyApplicationService
        
        model_manager = get_service('model_manager')
        model_repo = get_service('model_repository')
        usage_repo = get_service('usage_repository')
        provider_config_service = get_service('provider_config_service')
        model_sync_service_impl = get_service('model_sync_service_impl')
        user_repo = get_service('user_repository')
        api_key_repo = get_service('api_key_repository')
        
        # 创建 ModelService 和其他服务
        model_service = ModelService(model_manager)
        model_sync_service = ModelSyncService(model_manager)
        
        # 注册核心服务
        register_service('model_service', model_service)
        register_service('model_sync_service', model_sync_service)
        
        # 创建应用服务
        conversation_app_service = ConversationServiceImpl(
            model_repository=model_repo,
            usage_repository=usage_repo,
            provider_config_service=provider_config_service,
            model_service=model_service
        )
        config_app_service = ConfigServiceImpl(
            model_repository=model_repo,
            provider_config_service=provider_config_service,
            model_sync_service_interface=model_sync_service_impl,
            model_manager=model_manager,
            model_sync_service=model_sync_service
        )
        system_app_service = SystemManagementApplicationService(model_manager)
        
        # 创建用户和API密钥应用服务
        user_app_service = UserApplicationService(user_repo)
        api_key_app_service = ApiKeyApplicationService(api_key_repo, user_repo)
        
        # 注册应用服务
        register_service('conversation_app_service', conversation_app_service)
        register_service('config_app_service', config_app_service)
        register_service('system_app_service', system_app_service)
        register_service('user_application_service', user_app_service)
        register_service('api_key_application_service', api_key_app_service)

    def _initialize_middleware_services(self):
        """初始化中间件服务"""
        from modules.core.onion.application.middleware_service import MiddlewareApplicationService
        from modules.core.onion.infrastructure.middleware_services import (
            CompositeAuthenticationService, RateLimitAuthorizationService, StructuredLoggingService
        )
        from modules.core.onion.infrastructure.middleware_handlers import (
            AuthenticationMiddlewareHandler, AuthorizationMiddlewareHandler, LoggingMiddlewareHandler
        )
        
        # 创建中间件基础设施服务
        auth_service = CompositeAuthenticationService()
        authz_service = RateLimitAuthorizationService()
        logging_service = StructuredLoggingService()
        
        # 创建中间件处理器
        auth_handler = AuthenticationMiddlewareHandler()
        authz_handler = AuthorizationMiddlewareHandler()
        logging_handler = LoggingMiddlewareHandler()
        
        # 创建中间件应用服务
        middleware_app_service = MiddlewareApplicationService(
            authentication_service=auth_service,
            authorization_service=authz_service,
            logging_service=logging_service
        )
        middleware_app_service.register_handler(auth_handler)
        middleware_app_service.register_handler(authz_handler)
        middleware_app_service.register_handler(logging_handler)
        
        # 注册中间件服务
        register_service('auth_service', auth_service)
        register_service('authz_service', authz_service)
        register_service('logging_service', logging_service)
        register_service('auth_handler', auth_handler)
        register_service('authz_handler', authz_handler)
        register_service('logging_handler', logging_handler)
        register_service('middleware_app_service', middleware_app_service)
    
    def get_model_manager(self):
        """获取模型管理器"""
        return get_service('model_manager')
    
    def get_model_service(self):
        """获取模型服务"""
        return get_service('model_service')
    
    def get_model_sync_service(self):
        """获取模型同步服务"""
        return get_service('model_sync_service')
    
    def get_conversation_service(self):
        """获取对话应用服务"""
        return get_service('conversation_app_service')
    
    def get_config_service(self):
        """获取配置管理服务"""
        return get_service('config_app_service')
    
    def get_system_service(self):
        """获取系统管理服务"""
        return get_service('system_app_service')
    
    def get_pricing_service(self):
        """获取定价服务"""
        return get_service('pricing_service')
    
    def get_pricing_manager(self):
        """获取定价管理器（向后兼容）"""
        return get_service('pricing_manager')
    
    def is_initialized(self) -> bool:
        """检查服务是否已初始化"""
        return self._initialized
    
    def shutdown(self) -> None:
        """关闭所有服务"""
        try:
            if container.has('model_sync_service'):
                model_sync_service = get_service('model_sync_service')
                model_sync_service.stop()
            
            container.clear()
            self._initialized = False
            logger.info("所有服务已关闭")
            
        except Exception as e:
            logger.error(f"服务关闭失败: {str(e)}")


# 全局服务工厂实例
service_factory = ServiceFactory()