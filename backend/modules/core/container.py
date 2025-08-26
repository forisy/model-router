"""依赖注入容器"""

from modules.utils.global_logger import get_logger
import inspect
from typing import Dict, Any, Type, Optional, Callable, TypeVar, get_type_hints
from threading import Lock
from enum import Enum

logger = get_logger('core.container')

T = TypeVar('T')

class ServiceLifetime(Enum):
    """服务生命周期枚举"""
    SINGLETON = "singleton"
    TRANSIENT = "transient"
    SCOPED = "scoped"


class ServiceDescriptor:
    """服务描述符"""
    def __init__(self, service_type: Type, factory: Optional[Callable] = None, 
                 lifetime: ServiceLifetime = ServiceLifetime.SINGLETON,
                 dependencies: Optional[Dict[str, str]] = None):
        self.service_type = service_type
        self.factory = factory
        self.lifetime = lifetime
        self.dependencies = dependencies or {}
        self.instance = None


class ServiceContainer:
    """高级依赖注入容器"""
    
    def __init__(self):
        self._services: Dict[str, Any] = {}
        self._factories: Dict[str, Callable] = {}
        self._singletons: Dict[str, Any] = {}
        self._descriptors: Dict[str, ServiceDescriptor] = {}
        self._types: Dict[Type, str] = {}  # 类型到服务名的映射
        self._lock = Lock()
        self._resolving: set = set()  # 防止循环依赖
    
    def register_singleton(self, name: str, instance: Any) -> None:
        """注册单例服务实例"""
        with self._lock:
            self._singletons[name] = instance
            logger.debug(f"注册单例服务: {name}")
    
    def register_factory(self, name: str, factory: Callable) -> None:
        """注册服务工厂函数"""
        with self._lock:
            self._factories[name] = factory
            logger.debug(f"注册服务工厂: {name}")
    
    def register_type(self, service_type: Type[T], name: Optional[str] = None, 
                     lifetime: ServiceLifetime = ServiceLifetime.SINGLETON,
                     factory: Optional[Callable] = None) -> None:
        """注册服务类型"""
        service_name = name or service_type.__name__
        
        with self._lock:
            descriptor = ServiceDescriptor(
                service_type=service_type,
                factory=factory,
                lifetime=lifetime
            )
            self._descriptors[service_name] = descriptor
            self._types[service_type] = service_name
            logger.debug(f"注册服务类型: {service_name} -> {service_type}")
    
    def register_instance(self, service_type: Type[T], instance: T, name: Optional[str] = None) -> None:
        """注册服务实例"""
        service_name = name or service_type.__name__
        
        with self._lock:
            descriptor = ServiceDescriptor(
                service_type=service_type,
                lifetime=ServiceLifetime.SINGLETON
            )
            descriptor.instance = instance
            self._descriptors[service_name] = descriptor
            self._types[service_type] = service_name
            self._singletons[service_name] = instance
            logger.debug(f"注册服务实例: {service_name}")
    
    def get(self, name: str) -> Any:
        """获取服务实例"""
        # 防止循环依赖
        if name in self._resolving:
            raise ValueError(f"检测到循环依赖: {name}")
        
        # 首先检查单例
        if name in self._singletons:
            return self._singletons[name]
        
        # 检查服务描述符
        if name in self._descriptors:
            return self._resolve_service(name)
        
        # 然后检查工厂
        if name in self._factories:
            with self._lock:
                # 双重检查锁定模式
                if name not in self._singletons:
                    instance = self._factories[name]()
                    self._singletons[name] = instance
                    logger.debug(f"通过工厂创建服务实例: {name}")
                return self._singletons[name]
        
        raise ValueError(f"服务未注册: {name}")
    
    def get_by_type(self, service_type: Type[T]) -> T:
        """根据类型获取服务实例"""
        if service_type in self._types:
            service_name = self._types[service_type]
            return self.get(service_name)
        raise ValueError(f"服务类型未注册: {service_type}")
    
    def _resolve_service(self, name: str) -> Any:
        """解析服务实例"""
        descriptor = self._descriptors[name]
        
        # 如果是单例且已创建，直接返回
        if descriptor.lifetime == ServiceLifetime.SINGLETON and descriptor.instance is not None:
            return descriptor.instance
        
        # 标记正在解析，防止循环依赖
        self._resolving.add(name)
        
        try:
            # 创建实例
            if descriptor.factory:
                # 使用自定义工厂
                instance = self._create_with_factory(descriptor.factory)
            else:
                # 使用构造函数自动注入
                instance = self._create_with_constructor(descriptor.service_type)
            
            # 根据生命周期处理实例
            if descriptor.lifetime == ServiceLifetime.SINGLETON:
                descriptor.instance = instance
                self._singletons[name] = instance
            
            logger.debug(f"创建服务实例: {name}")
            return instance
            
        finally:
            self._resolving.discard(name)
    
    def _create_with_factory(self, factory: Callable) -> Any:
        """使用工厂函数创建实例"""
        # 获取工厂函数的参数
        sig = inspect.signature(factory)
        kwargs = {}
        
        for param_name, param in sig.parameters.items():
            if param.annotation != inspect.Parameter.empty:
                # 尝试根据类型解析依赖
                try:
                    kwargs[param_name] = self.get_by_type(param.annotation)
                except ValueError:
                    # 如果类型解析失败，尝试根据参数名解析
                    try:
                        kwargs[param_name] = self.get(param_name)
                    except ValueError:
                        if param.default == inspect.Parameter.empty:
                            raise ValueError(f"无法解析依赖: {param_name}")
        
        return factory(**kwargs)
    
    def _create_with_constructor(self, service_type: Type) -> Any:
        """使用构造函数自动注入创建实例"""
        # 获取构造函数签名
        sig = inspect.signature(service_type.__init__)
        kwargs = {}
        
        for param_name, param in sig.parameters.items():
            if param_name == 'self':
                continue
                
            if param.annotation != inspect.Parameter.empty:
                # 尝试根据类型解析依赖
                try:
                    kwargs[param_name] = self.get_by_type(param.annotation)
                except ValueError:
                    # 如果类型解析失败，尝试根据参数名解析
                    try:
                        kwargs[param_name] = self.get(param_name)
                    except ValueError:
                        if param.default == inspect.Parameter.empty:
                            raise ValueError(f"无法解析依赖: {param_name} for {service_type}")
        
        return service_type(**kwargs)
    
    def has(self, name: str) -> bool:
        """检查服务是否已注册"""
        return name in self._singletons or name in self._factories or name in self._descriptors
    
    def clear(self) -> None:
        """清空容器"""
        with self._lock:
            self._services.clear()
            self._factories.clear()
            self._singletons.clear()
            self._descriptors.clear()
            self._types.clear()
            self._resolving.clear()
            logger.debug("容器已清空")


# 全局容器实例
container = ServiceContainer()


def get_service(name: str) -> Any:
    """获取服务的便捷函数"""
    return container.get(name)


def register_service(name: str, instance: Any) -> None:
    """注册服务的便捷函数"""
    container.register_singleton(name, instance)


def register_factory(name: str, factory: Callable) -> None:
    """注册工厂的便捷函数"""
    container.register_factory(name, factory)


def register_type(service_type: Type[T], name: Optional[str] = None, 
                 lifetime: ServiceLifetime = ServiceLifetime.SINGLETON,
                 factory: Optional[Callable] = None) -> None:
    """注册服务类型的便捷函数"""
    container.register_type(service_type, name, lifetime, factory)


def register_instance(service_type: Type[T], instance: T, name: Optional[str] = None) -> None:
    """注册服务实例的便捷函数"""
    container.register_instance(service_type, instance, name)


def get_by_type(service_type: Type[T]) -> T:
    """根据类型获取服务的便捷函数"""
    return container.get_by_type(service_type)