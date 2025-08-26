import time
from .global_logger import get_logger
from functools import wraps
from typing import Callable, Any

logger = get_logger('utils.performance_monitor')

class PerformanceMonitor:
    """性能监控器"""
    
    @staticmethod
    def monitor_function(func: Callable) -> Callable:
        """
        装饰器：监控函数执行时间
        
        :param func: 要监控的函数
        :return: 装饰后的函数
        """
        @wraps(func)
        def wrapper(*args, **kwargs) -> Any:
            start_time = time.time()
            try:
                result = func(*args, **kwargs)
                execution_time = time.time() - start_time
                logger.debug(f"函数 {func.__name__} 执行时间: {execution_time:.4f}秒")
                return result
            except Exception as e:
                execution_time = time.time() - start_time
                logger.error(f"函数 {func.__name__} 执行失败，耗时: {execution_time:.4f}秒，错误: {str(e)}")
                raise
        return wrapper
    
    @staticmethod
    def monitor_db_operation(operation_name: str):
        """
        上下文管理器：监控数据库操作
        
        :param operation_name: 操作名称
        :return: 上下文管理器
        """
        class DBMonitorContext:
            def __init__(self, name):
                self.name = name
                self.start_time = None
                
            def __enter__(self):
                self.start_time = time.time()
                logger.debug(f"开始数据库操作: {self.name}")
                return self
                
            def __exit__(self, exc_type, exc_val, exc_tb):
                execution_time = time.time() - self.start_time
                if exc_type is None:
                    logger.debug(f"数据库操作 {self.name} 完成，耗时: {execution_time:.4f}秒")
                else:
                    logger.error(f"数据库操作 {self.name} 失败，耗时: {execution_time:.4f}秒，错误: {str(exc_val)}")
                    
        return DBMonitorContext(operation_name)