"""用户应用服务实现

重构为符合洋葱架构的应用服务，实现UserApplicationService接口
"""

import hashlib
import secrets
import uuid
from typing import Dict, Any, Optional
from datetime import datetime
from modules.core.onion.application.interfaces import UserApplicationService as UserApplicationServiceInterface
from modules.core.onion.interfaces import UserRepository
from modules.core.onion.domain import UserEntity, UserId
import logging

from modules.utils.global_logger import get_logger

logger = get_logger('core.user_service')


class UserApplicationService(UserApplicationServiceInterface):
    """用户应用服务 - 符合洋葱架构的实现"""
    
    def __init__(self, user_repository: UserRepository):
        """初始化用户应用服务，注入必要的依赖"""
        self.user_repository = user_repository
    
    def create_user(self, username: str, email: str, password: str, 
                   is_admin: bool = False) -> Dict[str, Any]:
        """创建用户"""
        try:
            # 检查用户名和邮箱是否已存在
            existing_user = self.user_repository.find_by_username_or_email(username, email)
            if existing_user:
                if existing_user.username == username:
                    raise ValueError("用户名已存在")
                if existing_user.email == email:
                    raise ValueError("邮箱已存在")
            
            # 生成密码哈希
            salt = secrets.token_hex(16)
            password_hash = hashlib.sha256((password + salt).encode()).hexdigest()
            
            # 创建用户实体
            user_entity = UserEntity(
                id=UserId(str(uuid.uuid4())),
                username=username,
                email=email,
                password_hash=password_hash,
                password_salt=salt,
                is_admin=is_admin,
                is_active=True,
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow()
            )
            
            # 保存用户
            saved_user = self.user_repository.save(user_entity)
            
            logger.info(f"用户创建成功: {username}")
            
            return {
                "id": saved_user.id.value,
                "username": saved_user.username,
                "email": saved_user.email,
                "is_admin": saved_user.is_admin,
                "is_active": saved_user.is_active,
                "created_at": saved_user.created_at.isoformat() if saved_user.created_at else None
            }
            
        except ValueError as e:
            logger.warning(f"用户创建失败: {str(e)}")
            raise
        except Exception as e:
            logger.error(f"用户创建异常: {str(e)}")
            raise
    
    def authenticate_user(self, username: str, password: str) -> Dict[str, Any]:
        """用户认证"""
        try:
            # 查找用户（支持用户名或邮箱）
            user = self.user_repository.find_by_username(username)
            if not user:
                # 如果没找到，尝试根据邮箱查找
                user = self.user_repository.find_by_email(username)
            
            # 如果用户不存在或未激活，返回None
            if not user or not user.is_active:
                return None
            
            # 验证密码
            password_hash = hashlib.sha256((password + user.password_salt).encode()).hexdigest()
            if password_hash != user.password_hash:
                return None
            
            logger.info(f"用户认证成功: {username}")
            
            return {
                "id": user.id.value,
                "username": user.username,
                "email": user.email,
                "is_admin": user.is_admin,
                "is_active": user.is_active
            }
            
        except Exception as e:
            logger.error(f"用户认证异常: {str(e)}")
            return None
    
    def get_user_by_id(self, user_id: str) -> Dict[str, Any]:
        """根据ID获取用户"""
        try:
            user = self.user_repository.find_by_id(UserId(user_id))
            if not user:
                return None
            
            return {
                "id": user.id.value,
                "username": user.username,
                "email": user.email,
                "is_admin": user.is_admin,
                "is_active": user.is_active,
                "created_at": user.created_at.isoformat() if user.created_at else None,
                "updated_at": user.updated_at.isoformat() if user.updated_at else None
            }
            
        except Exception as e:
            logger.error(f"获取用户异常: {str(e)}")
            return None
    
    def update_user(self, user_id: str, **kwargs) -> Dict[str, Any]:
        """更新用户信息"""
        try:
            user = self.user_repository.find_by_id(UserId(user_id))
            if not user:
                raise ValueError("用户不存在")
            
            # 更新允许的字段
            if 'email' in kwargs:
                # 检查邮箱是否已被其他用户使用
                existing_user = self.user_repository.find_by_email(kwargs['email'])
                if existing_user and existing_user.id.value != user_id:
                    raise ValueError("邮箱已被其他用户使用")
                user.email = kwargs['email']
            
            if 'is_active' in kwargs:
                user.is_active = kwargs['is_active']
            
            user.updated_at = datetime.utcnow()
            
            # 保存更新
            updated_user = self.user_repository.update(user)
            
            logger.info(f"用户更新成功: {user.username}")
            
            return {
                "id": updated_user.id.value,
                "username": updated_user.username,
                "email": updated_user.email,
                "is_admin": updated_user.is_admin,
                "is_active": updated_user.is_active,
                "updated_at": updated_user.updated_at.isoformat() if updated_user.updated_at else None
            }
            
        except ValueError as e:
            logger.warning(f"用户更新失败: {str(e)}")
            raise
        except Exception as e:
            logger.error(f"用户更新异常: {str(e)}")
            raise
    
    def change_password(self, user_id: str, old_password: str, 
                       new_password: str) -> Dict[str, Any]:
        """修改密码"""
        try:
            user = self.user_repository.find_by_id(UserId(user_id))
            if not user:
                raise ValueError("用户不存在")
            
            # 验证旧密码
            old_password_hash = hashlib.sha256((old_password + user.password_salt).encode()).hexdigest()
            if old_password_hash != user.password_hash:
                raise ValueError("旧密码错误")
            
            # 生成新密码哈希
            new_salt = secrets.token_hex(16)
            new_password_hash = hashlib.sha256((new_password + new_salt).encode()).hexdigest()
            
            # 更新密码
            user.password_hash = new_password_hash
            user.password_salt = new_salt
            user.updated_at = datetime.utcnow()
            
            # 保存更新
            self.user_repository.update(user)
            
            logger.info(f"用户密码修改成功: {user.username}")
            
            return True
            
        except ValueError as e:
            logger.warning(f"密码修改失败: {str(e)}")
            raise
        except Exception as e:
            logger.error(f"密码修改异常: {str(e)}")
            raise
    
    # 实现缺失的抽象方法
    def get_user(self, user_id: str) -> Optional[UserEntity]:
        """获取用户"""
        try:
            return self.user_repository.find_by_id(UserId(user_id))
        except Exception as e:
            logger.error(f"获取用户异常: {str(e)}")
            return None
    
    def get_user_by_username(self, username: str) -> Optional[UserEntity]:
        """根据用户名获取用户"""
        try:
            return self.user_repository.find_by_username(username)
        except Exception as e:
            logger.error(f"根据用户名获取用户异常: {str(e)}")
            return None
    
    def get_user_by_email(self, email: str) -> Optional[UserEntity]:
        """根据邮箱获取用户"""
        try:
            return self.user_repository.find_by_email(email)
        except Exception as e:
            logger.error(f"根据邮箱获取用户异常: {str(e)}")
            return None
    
    def delete_user(self, user_id: str) -> bool:
        """删除用户"""
        try:
            user = self.user_repository.find_by_id(UserId(user_id))
            if not user:
                return False
            
            self.user_repository.delete(user)
            logger.info(f"用户删除成功: {user.username}")
            return True
        except Exception as e:
            logger.error(f"删除用户异常: {str(e)}")
            return False
    
    def get_all_users(self, limit: int = 100, offset: int = 0) -> Dict[str, Any]:
        """获取所有用户"""
        try:
            users = self.user_repository.find_all(limit=limit, offset=offset)
            user_list = []
            for user in users:
                user_list.append({
                    "id": user.id.value,
                    "username": user.username,
                    "email": user.email,
                    "is_admin": user.is_admin,
                    "is_active": user.is_active,
                    "created_at": user.created_at.isoformat() if user.created_at else None,
                    "updated_at": user.updated_at.isoformat() if user.updated_at else None
                })
            
            return {
                "users": user_list,
                "total": len(user_list),
                "limit": limit,
                "offset": offset
            }
        except Exception as e:
            logger.error(f"获取所有用户异常: {str(e)}")
            return {"users": [], "total": 0, "limit": limit, "offset": offset}