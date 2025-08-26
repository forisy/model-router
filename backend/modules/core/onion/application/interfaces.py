"""洋葱架构 - 应用服务接口定义

定义所有应用服务的抽象接口
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional
from modules.core.onion.domain import UserEntity, ApiKeyEntity, ConversationEntity


class UserApplicationService(ABC):
    """用户应用服务接口"""
    
    @abstractmethod
    def create_user(self, username: str, email: str, password_hash: str, role: str = "user") -> UserEntity:
        """创建用户"""
        pass
    
    @abstractmethod
    def get_user(self, user_id: str) -> Optional[UserEntity]:
        """获取用户"""
        pass
    
    @abstractmethod
    def get_user_by_username(self, username: str) -> Optional[UserEntity]:
        """根据用户名获取用户"""
        pass
    
    @abstractmethod
    def get_user_by_email(self, email: str) -> Optional[UserEntity]:
        """根据邮箱获取用户"""
        pass
    
    @abstractmethod
    def update_user(self, user_id: str, **kwargs) -> bool:
        """更新用户信息"""
        pass
    
    @abstractmethod
    def delete_user(self, user_id: str) -> bool:
        """删除用户"""
        pass
    
    @abstractmethod
    def authenticate_user(self, username: str, password: str) -> Optional[UserEntity]:
        """用户认证"""
        pass
    
    @abstractmethod
    def change_password(self, user_id: str, old_password: str, new_password: str) -> bool:
        """修改密码"""
        pass
    
    @abstractmethod
    def get_all_users(self, limit: int = 100, offset: int = 0) -> Dict[str, Any]:
        """获取所有用户"""
        pass


class ApiKeyApplicationService(ABC):
    """API密钥应用服务接口"""
    
    @abstractmethod
    def create_api_key(self, user_id: str, name: str, permissions: List[str] = None) -> ApiKeyEntity:
        """创建API密钥"""
        pass
    
    @abstractmethod
    def get_api_key(self, api_key_id: str) -> Optional[ApiKeyEntity]:
        """获取API密钥"""
        pass
    
    @abstractmethod
    def get_api_key_by_key(self, key: str) -> Optional[ApiKeyEntity]:
        """根据密钥获取API密钥"""
        pass
    
    @abstractmethod
    def get_user_api_keys(self, user_id: str) -> List[ApiKeyEntity]:
        """获取用户的所有API密钥"""
        pass
    
    @abstractmethod
    def update_api_key(self, api_key_id: str, **kwargs) -> bool:
        """更新API密钥"""
        pass
    
    @abstractmethod
    def delete_api_key(self, api_key_id: str) -> bool:
        """删除API密钥"""
        pass
    
    @abstractmethod
    def validate_api_key(self, key: str) -> bool:
        """验证API密钥"""
        pass
    
    @abstractmethod
    def revoke_api_key(self, api_key_id: str) -> bool:
        """撤销API密钥"""
        pass


class ConversationApplicationService(ABC):
    """对话应用服务接口"""


class ConfigManagementApplicationService(ABC):
    """配置管理应用服务接口"""
    
    @abstractmethod
    def get_config(self, config_type: str) -> Optional[Dict[str, Any]]:
        """获取配置"""
        pass
    
    @abstractmethod
    def update_config(self, config_type: str, config_data: Dict[str, Any]) -> bool:
        """更新配置"""
        pass
    
    @abstractmethod
    def validate_config(self, config_type: str, config_data: Dict[str, Any]) -> bool:
        """验证配置"""
        pass
    
    @abstractmethod
    def get_all_configs(self) -> Dict[str, Dict[str, Any]]:
        """获取所有配置"""
        pass