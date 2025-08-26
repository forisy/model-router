"""全局日志配置

提供统一的日志配置和格式化，确保所有模块都能使用统一的request_id格式。
"""

import logging
import sys
from typing import Optional
from .request_id_manager import get_request_id


class RequestIdFormatter(logging.Formatter):
    """带request_id的日志格式化器"""
    
    def __init__(self, fmt=None, datefmt=None):
        # 默认格式包含request_id占位符
        if fmt is None:
            fmt = '%(asctime)s - [%(request_id)s] - %(name)s - %(levelname)s - %(message)s'
        super().__init__(fmt, datefmt)
    
    def format(self, record):
        # 为每个日志记录添加request_id
        # 优先使用请求级别的request_id，如果没有则使用应用级别的
        from .request_id_manager import request_id_manager
        try:
            # 尝试获取请求级别的request_id
            from flask import has_request_context, g
            if has_request_context() and hasattr(g, 'request_id'):
                record.request_id = g.request_id
            else:
                # 如果没有请求上下文或没有设置g.request_id，使用应用级别的
                record.request_id = request_id_manager.get_app_request_id()
        except ImportError:
            # 如果Flask不可用，使用应用级别的request_id
            record.request_id = request_id_manager.get_app_request_id()
        return super().format(record)


class GlobalLogger:
    """全局日志管理器"""
    
    _configured = False
    
    @classmethod
    def configure_logging(cls, level=logging.INFO, format_string=None):
        """配置全局日志
        
        Args:
            level: 日志级别
            format_string: 自定义格式字符串
        """
        if cls._configured:
            return
        
        # 创建根日志器
        root_logger = logging.getLogger()
        root_logger.setLevel(level)
        
        # 清除现有的处理器
        for handler in root_logger.handlers[:]:
            root_logger.removeHandler(handler)
        
        # 创建控制台处理器
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(level)
        
        # 设置格式化器
        formatter = RequestIdFormatter(format_string)
        console_handler.setFormatter(formatter)
        
        # 添加处理器到根日志器
        root_logger.addHandler(console_handler)
        
        # 添加文件处理器（仅在开发环境）
        import os
        flask_env = os.environ.get('FLASK_ENV', 'development')
        if flask_env == 'development':
            try:
                file_handler = logging.FileHandler('model_router.log', encoding='utf-8')
                file_handler.setLevel(level)
                file_handler.setFormatter(formatter)
                root_logger.addHandler(file_handler)
            except Exception as e:
                # 如果文件处理器创建失败，只记录到控制台
                console_handler.handle(logging.LogRecord(
                    name='global_logger',
                    level=logging.WARNING,
                    pathname='',
                    lineno=0,
                    msg=f'无法创建文件日志处理器: {e}',
                    args=(),
                    exc_info=None
                ))
        
        cls._configured = True
    
    @classmethod
    def get_logger(cls, name: str) -> logging.Logger:
        """获取配置好的日志器
        
        Args:
            name: 日志器名称
            
        Returns:
            配置好的日志器实例
        """
        # 确保全局日志已配置
        if not cls._configured:
            cls.configure_logging()
        
        return logging.getLogger(name)
    
    @classmethod
    def set_level(cls, level):
        """设置全局日志级别
        
        Args:
            level: 日志级别
        """
        root_logger = logging.getLogger()
        root_logger.setLevel(level)
        
        # 更新所有处理器的级别
        for handler in root_logger.handlers:
            handler.setLevel(level)


def get_logger(name: str) -> logging.Logger:
    """获取日志器的便捷函数
    
    Args:
        name: 日志器名称
        
    Returns:
        配置好的日志器实例
    """
    return GlobalLogger.get_logger(name)


def configure_app_logging(level=logging.INFO):
    """配置应用日志的便捷函数
    
    Args:
        level: 日志级别
    """
    GlobalLogger.configure_logging(level)