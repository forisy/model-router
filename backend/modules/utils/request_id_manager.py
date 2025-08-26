"""全局Request ID管理器

提供全局统一的request_id管理功能，确保整个应用中的request_id一致性。
"""

import uuid
import threading
from typing import Optional
from flask import g, has_request_context


class RequestIdManager:
    """全局Request ID管理器
    
    管理应用级别的request_id，提供统一的访问接口。
    """
    
    _instance = None
    _lock = threading.Lock()
    
    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        if not hasattr(self, '_initialized'):
            self._app_request_id = self._generate_request_id()
            self._initialized = True
    
    def _generate_request_id(self) -> str:
        """生成新的request_id"""
        return str(uuid.uuid4())[:8]
    
    def get_current_request_id(self) -> str:
        """获取当前请求的request_id
        
        优先级：
        1. Flask请求上下文中的request_id
        2. 应用级别的默认request_id
        
        Returns:
            当前的request_id
        """
        # 如果在Flask请求上下文中，优先使用请求级别的request_id
        if has_request_context():
            request_id = getattr(g, 'request_id', None)
            if request_id:
                return request_id
        
        # 否则返回应用级别的request_id
        return self._app_request_id
    
    def set_request_id(self, request_id: str):
        """设置当前请求的request_id
        
        Args:
            request_id: 要设置的request_id
        """
        if has_request_context():
            g.request_id = request_id
        else:
            # 如果不在请求上下文中，更新应用级别的request_id
            self._app_request_id = request_id
    
    def generate_new_request_id(self) -> str:
        """生成并设置新的request_id
        
        Returns:
            新生成的request_id
        """
        new_id = self._generate_request_id()
        self.set_request_id(new_id)
        return new_id
    
    def get_app_request_id(self) -> str:
        """获取应用级别的request_id
        
        Returns:
            应用级别的request_id
        """
        return self._app_request_id
    
    def reset_app_request_id(self):
        """重置应用级别的request_id"""
        self._app_request_id = self._generate_request_id()


# 全局单例实例
request_id_manager = RequestIdManager()


def get_request_id() -> str:
    """获取当前request_id的便捷函数
    
    Returns:
        当前的request_id
    """
    return request_id_manager.get_current_request_id()


def set_request_id(request_id: str):
    """设置当前request_id的便捷函数
    
    Args:
        request_id: 要设置的request_id
    """
    request_id_manager.set_request_id(request_id)


def generate_request_id() -> str:
    """生成新request_id的便捷函数
    
    Returns:
        新生成的request_id
    """
    return request_id_manager.generate_new_request_id()