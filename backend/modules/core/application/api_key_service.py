"""API密钥应用服务实现

重构为符合洋葱架构的应用服务，实现ApiKeyApplicationService接口
"""

import secrets
import uuid
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from modules.core.onion.application.interfaces import ApiKeyApplicationService as ApiKeyApplicationServiceInterface
from modules.core.onion.interfaces import ApiKeyRepository, UserRepository
from modules.core.onion.domain import ApiKeyEntity, ApiKeyId, UserId
import logging

from modules.utils.global_logger import get_logger

logger = get_logger('core.api_key_service')


class ApiKeyApplicationService(ApiKeyApplicationServiceInterface):
    """API密钥应用服务 - 符合洋葱架构的实现"""
    
    def __init__(self, api_key_repository: ApiKeyRepository, user_repository: UserRepository):
        """初始化API密钥应用服务，注入必要的依赖"""
        self.api_key_repository = api_key_repository
        self.user_repository = user_repository
    
    def create_api_key(self, user_id: str, name: str, 
                      expires_at: Optional[datetime] = None) -> Dict[str, Any]:
        """创建API密钥"""
        try:
            # 验证用户是否存在
            user = self.user_repository.find_by_id(UserId(user_id))
            if not user:
                raise ValueError("用户不存在")
            
            # 生成API密钥
            api_key = secrets.token_urlsafe(32)
            
            # 创建API密钥实体
            api_key_entity = ApiKeyEntity(
                id=ApiKeyId(str(uuid.uuid4())),
                user_id=UserId(user_id),
                name=name,
                key=api_key,
                is_active=True,
                expires_at=expires_at,
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow(),
                last_used_at=None
            )
            
            # 保存API密钥
            saved_api_key = self.api_key_repository.save(api_key_entity)
            
            logger.info(f"API密钥创建成功: {name} for user {user_id}")
            
            return {
                "id": saved_api_key.id.value,
                "name": saved_api_key.name,
                "key": saved_api_key.key,
                "is_active": saved_api_key.is_active,
                "expires_at": saved_api_key.expires_at.isoformat() if saved_api_key.expires_at else None,
                "created_at": saved_api_key.created_at.isoformat() if saved_api_key.created_at else None
            }
            
        except ValueError as e:
            logger.warning(f"API密钥创建失败: {str(e)}")
            raise
        except Exception as e:
            logger.error(f"API密钥创建异常: {str(e)}")
            raise
    
    def list_api_keys(self, user_id: str) -> List[Dict[str, Any]]:
        """获取用户的API密钥列表"""
        try:
            # 验证用户是否存在
            user = self.user_repository.find_by_id(UserId(user_id))
            if not user:
                raise ValueError("用户不存在")
            
            # 获取用户的API密钥
            api_keys = self.api_key_repository.find_by_user_id(UserId(user_id))
            
            result = []
            for api_key in api_keys:
                result.append({
                    "id": api_key.id.value,
                    "name": api_key.name,
                    "key": api_key.key[:8] + "...",  # 只显示前8位
                    "is_active": api_key.is_active,
                    "expires_at": api_key.expires_at.isoformat() if api_key.expires_at else None,
                    "created_at": api_key.created_at.isoformat() if api_key.created_at else None,
                    "last_used_at": api_key.last_used_at.isoformat() if api_key.last_used_at else None
                })
            
            return result
            
        except ValueError as e:
            logger.warning(f"获取API密钥列表失败: {str(e)}")
            raise
        except Exception as e:
            logger.error(f"获取API密钥列表异常: {str(e)}")
            raise
    
    def get_api_key(self, api_key_id: str) -> Optional[Dict[str, Any]]:
        """根据ID获取API密钥"""
        try:
            api_key = self.api_key_repository.find_by_id(ApiKeyId(api_key_id))
            if not api_key:
                return None
            
            return {
                "id": api_key.id.value,
                "name": api_key.name,
                "key": api_key.key,
                "is_active": api_key.is_active,
                "expires_at": api_key.expires_at.isoformat() if api_key.expires_at else None,
                "created_at": api_key.created_at.isoformat() if api_key.created_at else None,
                "updated_at": api_key.updated_at.isoformat() if api_key.updated_at else None,
                "last_used_at": api_key.last_used_at.isoformat() if api_key.last_used_at else None
            }
            
        except Exception as e:
            logger.error(f"获取API密钥异常: {str(e)}")
            return None
    
    def get_api_key_by_key(self, key: str) -> Optional[Dict[str, Any]]:
        """根据密钥获取API密钥信息"""
        try:
            api_key = self.api_key_repository.find_by_key(key)
            if not api_key:
                return None
            
            return {
                "id": api_key.id.value,
                "name": api_key.name,
                "key": api_key.key,
                "is_active": api_key.is_active,
                "expires_at": api_key.expires_at.isoformat() if api_key.expires_at else None,
                "created_at": api_key.created_at.isoformat() if api_key.created_at else None,
                "updated_at": api_key.updated_at.isoformat() if api_key.updated_at else None,
                "last_used_at": api_key.last_used_at.isoformat() if api_key.last_used_at else None
            }
            
        except Exception as e:
            logger.error(f"根据密钥获取API密钥异常: {str(e)}")
            return None
    
    def get_user_api_keys(self, user_id: str) -> List[Dict[str, Any]]:
        """获取用户的所有API密钥"""
        try:
            api_keys = self.api_key_repository.find_by_user_id(UserId(user_id))
            
            result = []
            for api_key in api_keys:
                result.append({
                    "id": api_key.id.value,
                    "name": api_key.name,
                    "key": api_key.key[:8] + "...",  # 只显示前8位
                    "is_active": api_key.is_active,
                    "expires_at": api_key.expires_at.isoformat() if api_key.expires_at else None,
                    "created_at": api_key.created_at.isoformat() if api_key.created_at else None,
                    "last_used_at": api_key.last_used_at.isoformat() if api_key.last_used_at else None
                })
            
            return result
            
        except Exception as e:
            logger.error(f"获取用户API密钥列表异常: {str(e)}")
            return []
    
    def revoke_api_key(self, api_key_id: str) -> bool:
        """撤销API密钥"""
        try:
            api_key = self.api_key_repository.find_by_id(ApiKeyId(api_key_id))
            if not api_key:
                return False
            
            # 设置为非激活状态
            api_key.is_active = False
            api_key.updated_at = datetime.utcnow()
            
            # 保存更新
            self.api_key_repository.update(api_key)
            
            logger.info(f"API密钥撤销成功: {api_key.name}")
            return True
            
        except Exception as e:
            logger.error(f"撤销API密钥异常: {str(e)}")
            return False
    
    def get_api_key_by_id(self, api_key_id: str, user_id: str = None) -> Optional[Dict[str, Any]]:
        """根据ID获取API密钥"""
        try:
            api_key = self.api_key_repository.find_by_id(ApiKeyId(api_key_id))
            if not api_key:
                return None
            
            return {
                "id": api_key.id.value,
                "name": api_key.name,
                "key": api_key.key,
                "is_active": api_key.is_active,
                "expires_at": api_key.expires_at.isoformat() if api_key.expires_at else None,
                "created_at": api_key.created_at.isoformat() if api_key.created_at else None,
                "updated_at": api_key.updated_at.isoformat() if api_key.updated_at else None,
                "last_used_at": api_key.last_used_at.isoformat() if api_key.last_used_at else None
            }
            
        except Exception as e:
            logger.error(f"获取API密钥异常: {str(e)}")
            return None
    
    def update_api_key(self, api_key_id: str, user_id: str = None, **kwargs) -> Dict[str, Any]:
        """更新API密钥"""
        try:
            api_key = self.api_key_repository.find_by_id(ApiKeyId(api_key_id))
            if not api_key:
                raise ValueError("API密钥不存在")
            
            # 移除用户权限验证
            
            # 更新允许的字段
            if 'name' in kwargs:
                api_key.name = kwargs['name']
            
            if 'is_active' in kwargs:
                api_key.is_active = kwargs['is_active']
            
            if 'expires_at' in kwargs:
                api_key.expires_at = kwargs['expires_at']
            
            api_key.updated_at = datetime.utcnow()
            
            # 保存更新
            updated_api_key = self.api_key_repository.update(api_key)
            
            logger.info(f"API密钥更新成功: {api_key.name}")
            
            return {
                "id": updated_api_key.id.value,
                "name": updated_api_key.name,
                "is_active": updated_api_key.is_active,
                "expires_at": updated_api_key.expires_at.isoformat() if updated_api_key.expires_at else None,
                "updated_at": updated_api_key.updated_at.isoformat() if updated_api_key.updated_at else None
            }
            
        except ValueError as e:
            logger.warning(f"API密钥更新失败: {str(e)}")
            raise
        except Exception as e:
            logger.error(f"API密钥更新异常: {str(e)}")
            raise
    
    def delete_api_key(self, api_key_id: str, user_id: str = None) -> bool:
        """删除API密钥"""
        try:
            api_key = self.api_key_repository.find_by_id(ApiKeyId(api_key_id))
            if not api_key:
                raise ValueError("API密钥不存在")
            
            # 移除用户权限验证
            
            # 删除API密钥
            self.api_key_repository.delete(ApiKeyId(api_key_id))
            
            logger.info(f"API密钥删除成功: {api_key.name}")
            
            return True
            
        except ValueError as e:
            logger.warning(f"API密钥删除失败: {str(e)}")
            raise
        except Exception as e:
            logger.error(f"API密钥删除异常: {str(e)}")
            raise
    
    def authenticate_api_key(self, key: str) -> Dict[str, Any]:
        """API密钥认证"""
        try:
            # 复用验证逻辑
            validation_result = self._validate_and_update_api_key(key)
            
            # 如果验证失败，返回认证失败信息
            if not validation_result["valid"]:
                return {"success": False, "message": validation_result["message"]}
            
            # 认证成功，返回详细信息
            api_key_entity = validation_result["api_key_entity"]
            user = validation_result["user"]
            
            return {
                "success": True,
                "api_key_id": api_key_entity.id.value,
                "user_id": user.id.value if user else None,
                "username": user.username if user else None,
                "is_admin": user.is_admin if user else False
            }
            
        except Exception as e:
            logger.error(f"API密钥认证异常: {str(e)}")
            return {"success": False, "message": "认证过程中发生错误"}
    
    def validate_api_key(self, api_key: str) -> Optional[Dict[str, Any]]:
        """验证API密钥"""
        try:
            # 复用验证逻辑
            validation_result = self._validate_and_update_api_key(api_key)
            
            # 如果验证失败，返回None
            if not validation_result["valid"]:
                return None
            
            # 验证成功，返回详细信息
            api_key_entity = validation_result["api_key_entity"]
            user = validation_result["user"]
            
            return {
                "api_key_id": api_key_entity.id.value,
                "user_id": user.id.value if user else None,
                "username": user.username if user else None,
                "is_admin": user.is_admin if user else False
            }
            
        except Exception as e:
            logger.error(f"API密钥验证异常: {str(e)}")
            return None
    
    def _validate_and_update_api_key(self, key: str) -> Dict[str, Any]:
        """验证API密钥并更新使用时间"""
        # 查找API密钥
        api_key_entity = self.api_key_repository.find_by_key(key)
        if not api_key_entity:
            return {"valid": False, "message": "API密钥不存在"}
        
        # 检查API密钥是否激活
        if not api_key_entity.is_active:
            return {"valid": False, "message": "API密钥已停用"}
        
        # 检查API密钥是否过期
        if api_key_entity.expires_at and api_key_entity.expires_at < datetime.utcnow():
            return {"valid": False, "message": "API密钥已过期"}
        
        # 更新最后使用时间
        api_key_entity.last_used_at = datetime.utcnow()
        self.api_key_repository.update(api_key_entity)
        
        # 获取用户信息
        user = None
        if api_key_entity.user_id:
            user = self.user_repository.find_by_id(api_key_entity.user_id)
        
        # 如果API密钥有关联用户，检查用户是否有效
        if api_key_entity.user_id and (not user or not user.is_active):
            return {"valid": False, "message": "关联用户不存在或已停用"}
        
        return {
            "valid": True,
            "api_key_entity": api_key_entity,
            "user": user
        }
            
    def revoke_api_key(self, api_key_id: str) -> bool:
        """撤销API密钥"""
        return self.update_api_key(api_key_id, is_active=False)
    
    def get_all_api_keys(self, limit: int = 100, offset: int = 0) -> List[ApiKeyEntity]:
        """获取所有API密钥"""
        # 获取所有API密钥然后进行分页
        all_keys = self.api_key_repository.find_all()
        # 应用分页
        return all_keys[offset:offset + limit]