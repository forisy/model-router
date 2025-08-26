"""洋葱架构 - 仓储实现

基于SQLite的仓储实现，将现有的数据访问代码迁移到Infrastructure层
"""

import json
import logging
from datetime import datetime, timezone
from typing import List, Optional, Dict, Any
from sqlalchemy import Column, String, Text, Boolean, Integer, Float, DateTime
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from abc import ABC, abstractmethod

from ..domain import UserEntity, ApiKeyEntity, ModelEntity, UsageRecordEntity, ModelId, ApiKeyId, UserId, ProviderId, ModelMetricsEntity
from ..interfaces import UserRepository, ApiKeyRepository, ModelRepository, UsageRecordRepository, VirtualModelRepository, ModelMetricsRepository

from modules.utils.global_logger import get_logger

logger = get_logger('core.infrastructure.repositories')

# SQLAlchemy模型定义
Base = declarative_base()

class UserModel(Base):
    """用户数据模型"""
    __tablename__ = 'users'
    
    id = Column(String, primary_key=True)
    username = Column(String, unique=True, nullable=False)
    email = Column(String, unique=True, nullable=False)
    password_hash = Column(String, nullable=False)
    salt = Column(String, nullable=False)
    is_active = Column(Boolean, default=True)
    is_admin = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    last_login = Column(DateTime, nullable=True)

class ApiKeyModel(Base):
    """API密钥数据模型"""
    __tablename__ = 'api_keys_auth'
    
    id = Column(String, primary_key=True)
    user_id = Column(String, nullable=True)  # 关联的用户ID
    name = Column(String, nullable=False)
    key_hash = Column(String, nullable=False)
    key_salt = Column(String, nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    last_used = Column(DateTime, nullable=True)
    expires_at = Column(DateTime, nullable=True)

class ModelModel(Base):
    """模型数据模型"""
    __tablename__ = 'models'
    
    id = Column(String, primary_key=True)
    name = Column(String, nullable=False)
    provider_id = Column(String, nullable=False)
    display_name = Column(String, nullable=True)
    description = Column(Text, nullable=True)
    is_enabled = Column(Boolean, default=True)
    is_synced = Column(Boolean, default=False)
    capabilities = Column(Text, nullable=True)  # JSON string
    pricing_info = Column(Text, nullable=True)  # JSON string
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow)

class UsageRecordModel(Base):
    """使用记录数据模型"""
    __tablename__ = 'usage_records'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    request_id = Column(String, nullable=True)
    user_id = Column(String, nullable=True)
    model_name = Column(String, nullable=False)
    virtual_model_name = Column(String, nullable=True)
    provider_id = Column(String, nullable=False)
    prompt_tokens = Column(Integer, default=0)
    completion_tokens = Column(Integer, default=0)
    total_tokens = Column(Integer, default=0)
    cached_tokens = Column(Integer, default=0)
    audio_tokens = Column(Integer, default=0)
    reasoning_tokens = Column(Integer, default=0)
    cost = Column(Float, default=0.0)
    mode = Column(String, default='standard')
    timestamp = Column(DateTime, default=lambda: datetime.now(timezone.utc).replace(tzinfo=None))  # 使用UTC时间

# ============= 仓储实现 =============

class SqliteUserRepository(UserRepository):
    """基于SQLite的用户仓储实现"""
    
    def __init__(self, engine):
        self.engine = engine
        Base.metadata.create_all(engine)
        self.Session = sessionmaker(bind=engine)
        logger.info("SQLite用户仓储初始化完成")
    
    def save(self, user: UserEntity) -> UserEntity:
        """保存用户"""
        session = self.Session()
        try:
            # 检查是否已存在
            existing = session.query(UserModel).filter_by(id=user.id.value).first()
            
            if existing:
                # 更新现有用户
                existing.username = user.username
                existing.email = user.email
                existing.password_hash = user.password_hash
                existing.salt = user.password_salt
                existing.is_active = user.is_active
                existing.is_admin = user.is_admin
                existing.last_login = user.last_login
            else:
                # 创建新用户
                user_model = UserModel(
                    id=user.id.value,
                    username=user.username,
                    email=user.email,
                    password_hash=user.password_hash,
                    salt=user.password_salt,
                    is_active=user.is_active,
                    is_admin=user.is_admin,
                    created_at=user.created_at,
                    last_login=user.last_login
                )
                session.add(user_model)
            
            session.commit()
            logger.info(f"用户保存成功: {user.username}")
            return user
        except Exception as e:
            session.rollback()
            logger.error(f"保存用户失败: {str(e)}")
            raise
        finally:
            session.close()


class SqliteModelRepository(ModelRepository):
    """SQLite模型仓储实现"""
    
    def __init__(self, session_factory):
        self.Session = session_factory
    
    def save(self, model: 'ModelEntity') -> 'ModelEntity':
        """保存模型"""
        session = self.Session()
        try:
            from ....models.manager import ModelConfigDB
            
            # 检查模型是否已存在
            existing_model = session.query(ModelConfigDB).filter_by(id=model.id.value).first()
            if existing_model:
                # 更新现有模型
                existing_model.config_json = model.config_json
                existing_model.enabled = model.enabled
                existing_model.synced = model.synced
            else:
                # 创建新模型
                new_model = ModelConfigDB(
                    id=model.id.value,
                    config_json=model.config_json,
                    enabled=model.enabled,
                    synced=model.synced
                )
                session.add(new_model)
            
            session.commit()
            logger.info(f"模型保存成功: {model.id.value}")
            return model
        except Exception as e:
            session.rollback()
            logger.error(f"保存模型失败: {str(e)}")
            raise
        finally:
            session.close()
    
    def find_by_id(self, model_id: str) -> Optional['ModelEntity']:
        """根据ID查找模型"""
        session = self.Session()
        try:
            from ....models.manager import ModelConfigDB
            model = session.query(ModelConfigDB).filter_by(id=model_id).first()
            if model:
                return self._to_entity(model)
            return None
        finally:
            session.close()
    
    def find_all(self, enabled_only: bool = False) -> List['ModelEntity']:
        """查找所有模型"""
        session = self.Session()
        try:
            from ....models.manager import ModelConfigDB
            query = session.query(ModelConfigDB)
            if enabled_only:
                query = query.filter_by(enabled=True)
            
            models = query.all()
            return [self._to_entity(model) for model in models]
        finally:
            session.close()
    
    def find_by_ids(self, model_ids: List[str], enabled_only: bool = False) -> List['ModelEntity']:
        """根据ID列表查找模型"""
        session = self.Session()
        try:
            from ....models.manager import ModelConfigDB
            query = session.query(ModelConfigDB).filter(ModelConfigDB.id.in_(model_ids))
            if enabled_only:
                query = query.filter_by(enabled=True)
            
            models = query.all()
            return [self._to_entity(model) for model in models]
        finally:
            session.close()
    
    def update(self, model: 'ModelEntity') -> 'ModelEntity':
        """更新模型"""
        session = self.Session()
        try:
            from ....models.manager import ModelConfigDB
            
            db_model = session.query(ModelConfigDB).filter_by(id=model.id.value).first()
            if not db_model:
                raise ValueError(f"模型 {model.id.value} 不存在")
            
            db_model.config_json = model.config_json
            db_model.enabled = model.enabled
            db_model.synced = model.synced
            
            session.commit()
            logger.info(f"模型更新成功: {model.id.value}")
            return model
        except Exception as e:
            session.rollback()
            logger.error(f"更新模型失败: {str(e)}")
            raise
        finally:
            session.close()
    
    def delete(self, model_id: ModelId) -> bool:
        """删除模型"""
        session = self.Session()
        try:
            from ....models.manager import ModelConfigDB
            
            model = session.query(ModelConfigDB).filter_by(id=model_id.value).first()
            if model:
                session.delete(model)
                session.commit()
                logger.info(f"模型删除成功: {model_id.value}")
                return True
            else:
                logger.warning(f"尝试删除的模型不存在: {model_id.value}")
                return False
        except Exception as e:
            session.rollback()
            logger.error(f"删除模型失败: {str(e)}")
            raise
        finally:
            session.close()
    
    def _to_entity(self, db_model) -> 'ModelEntity':
        """将数据库模型转换为领域实体"""
        from ..domain import ModelEntity, ModelId
        
        return ModelEntity(
            model_id=ModelId(db_model.id),
            config_json=db_model.config_json,
            enabled=db_model.enabled,
            synced=db_model.synced
        )


class SqliteUserRepository(UserRepository):
    """SQLite用户仓储实现"""
    
    def __init__(self, session_factory):
        self.Session = session_factory
    
    def find_by_id(self, user_id: UserId) -> Optional[UserEntity]:
        """根据ID查找用户"""
        session = self.Session()
        try:
            user_model = session.query(UserModel).filter_by(id=user_id.value).first()
            if user_model:
                return self._to_entity(user_model)
            return None
        finally:
            session.close()
    
    def find_by_username(self, username: str) -> Optional[UserEntity]:
        """根据用户名查找用户"""
        session = self.Session()
        try:
            user_model = session.query(UserModel).filter_by(username=username).first()
            if user_model:
                return self._to_entity(user_model)
            return None
        finally:
            session.close()
    
    def find_by_email(self, email: str) -> Optional[UserEntity]:
        """根据邮箱查找用户"""
        session = self.Session()
        try:
            user_model = session.query(UserModel).filter_by(email=email).first()
            if user_model:
                return self._to_entity(user_model)
            return None
        finally:
            session.close()
    
    def find_by_username_or_email(self, username: str, email: str) -> Optional[UserEntity]:
        """根据用户名或邮箱查找用户"""
        session = self.Session()
        try:
            user_model = session.query(UserModel).filter(
                (UserModel.username == username) | (UserModel.email == email)
            ).first()
            if user_model:
                return self._to_entity(user_model)
            return None
        finally:
            session.close()
    
    def save(self, user: UserEntity) -> UserEntity:
        """保存用户"""
        session = self.Session()
        try:
            user_model = session.query(UserModel).filter_by(id=user.id.value).first()
            if user_model:
                # 更新现有用户
                user_model.username = user.username
                user_model.email = user.email
                user_model.password_hash = user.password_hash
                user_model.salt = user.password_salt
                user_model.is_active = user.is_active
                user_model.is_admin = user.is_admin
                user_model.last_login = user.last_login
            else:
                # 创建新用户
                user_model = UserModel(
                    id=user.id.value,
                    username=user.username,
                    email=user.email,
                    password_hash=user.password_hash,
                    salt=user.password_salt,
                    is_active=user.is_active,
                    is_admin=user.is_admin,
                    created_at=user.created_at,
                    last_login=user.last_login
                )
                session.add(user_model)
            
            session.commit()
            return self._to_entity(user_model)
        except Exception as e:
            session.rollback()
            logger.error(f"保存用户失败: {str(e)}")
            raise
        finally:
            session.close()
    
    def update(self, user: UserEntity) -> UserEntity:
        """更新用户"""
        return self.save(user)
    
    def delete(self, user_id: UserId) -> bool:
        """删除用户"""
        session = self.Session()
        try:
            result = session.query(UserModel).filter_by(id=user_id.value).delete()
            session.commit()
            return result > 0
        except Exception as e:
            session.rollback()
            logger.error(f"删除用户失败: {str(e)}")
            return False
        finally:
            session.close()
    
    def find_all(self, limit: Optional[int] = None, offset: Optional[int] = None) -> List[UserEntity]:
        """查找所有用户"""
        session = self.Session()
        try:
            query = session.query(UserModel)
            if offset is not None:
                query = query.offset(offset)
            if limit is not None:
                query = query.limit(limit)
            user_models = query.all()
            return [self._to_entity(user_model) for user_model in user_models]
        finally:
            session.close()
    
    def exists_by_username(self, username: str) -> bool:
        """检查用户名是否存在"""
        session = self.Session()
        try:
            return session.query(UserModel).filter_by(username=username).first() is not None
        finally:
            session.close()
    
    def exists_by_email(self, email: str) -> bool:
        """检查邮箱是否存在"""
        session = self.Session()
        try:
            return session.query(UserModel).filter_by(email=email).first() is not None
        finally:
            session.close()
    
    def _to_entity(self, user_model: UserModel) -> UserEntity:
        """将数据模型转换为领域实体"""
        return UserEntity(
            id=UserId(user_model.id),
            username=user_model.username,
            email=user_model.email,
            password_hash=user_model.password_hash,
            password_salt=user_model.salt,
            is_active=user_model.is_active,
            is_admin=user_model.is_admin,
            created_at=user_model.created_at,
            updated_at=user_model.created_at,  # 使用created_at作为初始updated_at
            last_login=user_model.last_login
        )

class SqliteApiKeyRepository(ApiKeyRepository):
    """基于SQLite的API密钥仓储实现"""
    
    def __init__(self, engine):
        self.engine = engine
        # 检查并更新表结构
        self._update_table_structure(engine)
        self.Session = sessionmaker(bind=engine)
        logger.info("SQLite API密钥仓储初始化完成")
    
    def _update_table_structure(self, engine):
        """检查并更新表结构，确保有user_id字段"""
        import sqlite3
        from sqlalchemy import text
        
        # 先创建表
        Base.metadata.create_all(engine)
        
        # 检查api_keys_auth表是否有user_id字段
        try:
            conn = sqlite3.connect(engine.url.database)
            cursor = conn.cursor()
            cursor.execute("PRAGMA table_info(api_keys_auth)")
            columns = cursor.fetchall()
            column_names = [col[1] for col in columns]
            
            if 'user_id' not in column_names:
                # 添加user_id字段
                cursor.execute("ALTER TABLE api_keys_auth ADD COLUMN user_id VARCHAR")
                logger.info("为api_keys_auth表添加了user_id字段")
            
            conn.commit()
            conn.close()
        except Exception as e:
            logger.warning(f"检查或更新api_keys_auth表结构时出错: {e}")
    
    def save(self, api_key: ApiKeyEntity) -> ApiKeyEntity:
        """保存API密钥"""
        session = self.Session()
        try:
            existing = session.query(ApiKeyModel).filter_by(id=api_key.id.value).first()
            
            if existing:
                existing.user_id = api_key.user_id.value if api_key.user_id else None
                existing.name = api_key.name
                existing.key_hash = api_key.key  # key属性存储为key_hash
                existing.is_active = api_key.is_active
                existing.last_used = api_key.last_used_at
                existing.expires_at = api_key.expires_at
            else:
                # 为新API密钥生成盐值和哈希
                import secrets
                key_salt = secrets.token_hex(16)
                key_hash = hashlib.sha256((api_key.key + key_salt).encode()).hexdigest()
                
                api_key_model = ApiKeyModel(
                    id=api_key.id.value,
                    user_id=api_key.user_id.value if api_key.user_id else None,
                    name=api_key.name,
                    key_hash=key_hash,
                    key_salt=key_salt,
                    is_active=api_key.is_active,
                    created_at=api_key.created_at,
                    last_used=api_key.last_used_at,
                    expires_at=api_key.expires_at
                )
                session.add(api_key_model)
            
            session.commit()
            logger.info(f"API密钥保存成功: {api_key.name}")
            return api_key
        except Exception as e:
            session.rollback()
            logger.error(f"保存API密钥失败: {str(e)}")
            raise
        finally:
            session.close()
    
    def find_by_id(self, key_id: ApiKeyId) -> Optional[ApiKeyEntity]:
        """根据ID查找API密钥"""
        session = self.Session()
        try:
            key_model = session.query(ApiKeyModel).filter_by(id=key_id.value).first()
            if key_model:
                return self._to_entity(key_model)
            return None
        finally:
            session.close()
    
    def find_by_key_hash(self, key_hash: str) -> Optional[ApiKeyEntity]:
        """根据密钥哈希查找API密钥"""
        session = self.Session()
        try:
            key_model = session.query(ApiKeyModel).filter_by(key_hash=key_hash).first()
            if key_model:
                return self._to_entity(key_model)
            return None
        finally:
            session.close()
    
    def find_by_key(self, key: str) -> Optional[ApiKeyEntity]:
        """根据密钥查找API密钥"""
        # 对密钥进行哈希处理，然后查找
        import hashlib
        session = self.Session()
        try:
            # 遍历所有API密钥，验证密钥
            key_models = session.query(ApiKeyModel).all()
            for key_model in key_models:
                # 使用存储的盐值重新计算哈希
                key_hash = hashlib.sha256((key + key_model.key_salt).encode()).hexdigest()
                if key_hash == key_model.key_hash:
                    return self._to_entity(key_model)
            return None
        finally:
            session.close()
    
    def find_by_user_id(self, user_id: UserId) -> List[ApiKeyEntity]:
        """根据用户ID查找API密钥"""
        session = self.Session()
        try:
            key_models = session.query(ApiKeyModel).filter_by(user_id=user_id.value).all()
            return [self._to_entity(model) for model in key_models]
        finally:
            session.close()
    
    def find_by_provider(self, provider_id: ProviderId, enabled_only: bool = True) -> List[ApiKeyEntity]:
        """根据提供商查找API密钥"""
        # 注意：当前实现中API密钥没有直接关联提供商，这里返回空列表
        # 在实际应用中可能需要扩展数据模型来支持这个功能
        return []
    
    def find_all(self) -> List[ApiKeyEntity]:
        """查找所有API密钥"""
        session = self.Session()
        try:
            key_models = session.query(ApiKeyModel).all()
            return [self._to_entity(model) for model in key_models]
        finally:
            session.close()
    
    def update(self, api_key: ApiKeyEntity) -> ApiKeyEntity:
        """更新API密钥"""
        return self.save(api_key)
    
    def delete(self, key_id: ApiKeyId) -> bool:
        """删除API密钥"""
        session = self.Session()
        try:
            result = session.query(ApiKeyModel).filter_by(id=key_id.value).delete()
            session.commit()
            return result > 0
        except Exception as e:
            session.rollback()
            logger.error(f"删除API密钥失败: {str(e)}")
            return False
        finally:
            session.close()
    
    def delete_by_provider(self, provider_id: ProviderId) -> int:
        """根据提供商删除API密钥"""
        # 当前实现中API密钥没有直接关联提供商，返回0
        return 0
    
    def _to_entity(self, key_model: ApiKeyModel) -> ApiKeyEntity:
        """将数据模型转换为领域实体"""
        return ApiKeyEntity(
            id=ApiKeyId(key_model.id),
            user_id=UserId(key_model.user_id) if key_model.user_id else None,
            name=key_model.name,
            key=key_model.key_hash,  # 使用key_hash作为key
            is_active=key_model.is_active,
            created_at=key_model.created_at,
            last_used_at=key_model.last_used,
            expires_at=key_model.expires_at
        )

class SqliteModelRepository(ModelRepository):
    """基于SQLite的模型仓储实现"""
    
    def __init__(self, engine):
        self.engine = engine
        Base.metadata.create_all(engine)
        self.Session = sessionmaker(bind=engine)
        logger.info("SQLite模型仓储初始化完成")
    
    def save(self, model: ModelEntity) -> ModelEntity:
        """保存模型"""
        session = self.Session()
        try:
            existing = session.query(ModelModel).filter_by(id=model.id.value).first()
            
            if existing:
                existing.name = model.name
                existing.provider_id = model.provider_id.value
                existing.display_name = model.display_name
                existing.description = model.description
                existing.is_enabled = model.enabled
                existing.is_synced = model.synced
                existing.capabilities = model.capabilities
                existing.pricing_info = model.pricing_info
                existing.updated_at = datetime.utcnow()
            else:
                model_model = ModelModel(
                    id=model.id.value,
                    name=model.name,
                    provider_id=model.provider_id.value,
                    display_name=model.display_name,
                    description=model.description,
                    is_enabled=model.enabled,
                    is_synced=model.synced,
                    capabilities=model.capabilities,
                    pricing_info=model.pricing_info,
                    created_at=model.created_at,
                    updated_at=model.updated_at
                )
                session.add(model_model)
            
            session.commit()
            logger.info(f"模型保存成功: {model.name}")
            return model
        except Exception as e:
            session.rollback()
            logger.error(f"保存模型失败: {str(e)}")
            raise
        finally:
            session.close()
    
    def find_by_id(self, model_id: ModelId) -> Optional[ModelEntity]:
        """根据ID查找模型"""
        session = self.Session()
        try:
            model_model = session.query(ModelModel).filter_by(id=model_id.value).first()
            if model_model:
                return self._to_entity(model_model)
            return None
        finally:
            session.close()
    
    def find_by_provider(self, provider_id: ProviderId, 
                        enabled_only: bool = True,
                        synced_only: bool = True) -> List[ModelEntity]:
        """根据提供商查找模型"""
        session = self.Session()
        try:
            query = session.query(ModelModel).filter_by(provider_id=provider_id.value)
            
            if enabled_only:
                query = query.filter_by(is_enabled=True)
            if synced_only:
                query = query.filter_by(is_synced=True)
            
            model_models = query.all()
            return [self._to_entity(model) for model in model_models]
        finally:
            session.close()
    
    def find_all(self, search_query: Optional[str] = None,
                provider: Optional[str] = None,
                include_disabled: bool = False,
                include_unsynced: bool = False) -> List[ModelEntity]:
        """查找所有模型"""
        session = self.Session()
        try:
            query = session.query(ModelModel)
            
            if search_query:
                query = query.filter(
                    (ModelModel.name.contains(search_query)) |
                    (ModelModel.display_name.contains(search_query))
                )
            
            if provider:
                query = query.filter_by(provider_id=provider)
            
            if not include_disabled:
                query = query.filter_by(is_enabled=True)
            
            if not include_unsynced:
                query = query.filter_by(is_synced=True)
            
            model_models = query.all()
            return [self._to_entity(model) for model in model_models]
        finally:
            session.close()
    
    def find_by_name(self, name: str) -> Optional[ModelEntity]:
        """根据名称查找模型"""
        session = self.Session()
        try:
            model = session.query(ModelModel).filter(ModelModel.name == name).first()
            return self._to_entity(model) if model else None
        finally:
            session.close()
    
    def find_by_provider_id(self, provider_id: ProviderId) -> List[ModelEntity]:
        """根据提供商ID查找模型"""
        session = self.Session()
        try:
            models = session.query(ModelModel).filter(ModelModel.provider_id == provider_id.value).all()
            return [self._to_entity(model) for model in models]
        finally:
            session.close()
    
    def find_available(self) -> List[ModelEntity]:
        """查找可用模型"""
        session = self.Session()
        try:
            models = session.query(ModelModel).filter(ModelModel.is_enabled == True).all()
            return [self._to_entity(model) for model in models]
        finally:
            session.close()
    
    def find_by_ids(self, model_ids: List[str], enabled_only: bool = False) -> List[ModelEntity]:
        """根据ID列表查找模型"""
        session = self.Session()
        try:
            query = session.query(ModelModel).filter(ModelModel.id.in_(model_ids))
            if enabled_only:
                query = query.filter(ModelModel.is_enabled == True)
            models = query.all()
            return [self._to_entity(model) for model in models]
        finally:
            session.close()
    
    def update(self, model: ModelEntity) -> ModelEntity:
        """更新模型"""
        return self.save(model)
    
    def delete(self, model_id: ModelId) -> bool:
        """删除模型"""
        session = self.Session()
        try:
            result = session.query(ModelModel).filter_by(id=model_id.value).delete()
            session.commit()
            return result > 0
        except Exception as e:
            session.rollback()
            logger.error(f"删除模型失败: {str(e)}")
            return False
        finally:
            session.close()
    
    def exists(self, model_id: ModelId) -> bool:
        """检查模型是否存在"""
        session = self.Session()
        try:
            return session.query(ModelModel).filter_by(id=model_id.value).first() is not None
        finally:
            session.close()
    
    def batch_save(self, models: List[ModelEntity]) -> List[ModelEntity]:
        """批量保存模型"""
        session = self.Session()
        try:
            for model in models:
                existing = session.query(ModelModel).filter_by(id=model.id.value).first()
                
                if existing:
                    existing.name = model.name
                    existing.provider_id = model.provider_id.value
                    existing.display_name = model.display_name
                    existing.description = model.description
                    existing.is_enabled = model.is_enabled
                    existing.is_synced = model.is_synced
                    existing.capabilities = model.capabilities
                    existing.pricing_info = model.pricing_info
                    existing.updated_at = datetime.utcnow()
                else:
                    model_model = ModelModel(
                        id=model.id.value,
                        name=model.name,
                        provider_id=model.provider_id.value,
                        display_name=model.display_name,
                        description=model.description,
                        is_enabled=model.is_enabled,
                        is_synced=model.is_synced,
                        capabilities=model.capabilities,
                        pricing_info=model.pricing_info,
                        created_at=model.created_at,
                        updated_at=model.updated_at
                    )
                    session.add(model_model)
            
            session.commit()
            logger.info(f"批量保存模型成功: {len(models)}个")
            return models
        except Exception as e:
            session.rollback()
            logger.error(f"批量保存模型失败: {str(e)}")
            raise
        finally:
            session.close()
    
    def _to_entity(self, model_model: ModelModel) -> ModelEntity:
        """将数据模型转换为领域实体"""
        return ModelEntity(
            model_id=ModelId(model_model.id),
            config_json=json.dumps({
                "id": model_model.id,
                "name": model_model.name,
                "provider": model_model.provider_id,
                "display_name": model_model.display_name,
                "description": model_model.description,
                "capabilities": model_model.capabilities,
                "pricing_info": model_model.pricing_info
            }),
            enabled=model_model.is_enabled,
            synced=model_model.is_synced,
            display_name=model_model.display_name,
            description=model_model.description,
            capabilities=model_model.capabilities,
            pricing_info=model_model.pricing_info,
            created_at=model_model.created_at,
            updated_at=model_model.updated_at
        )

class SqliteUsageRecordRepository(UsageRecordRepository):
    """基于SQLite的使用记录仓储实现"""
    
    def __init__(self, engine):
        self.engine = engine
        Base.metadata.create_all(engine)
        self.Session = sessionmaker(bind=engine)
        logger.info("SQLite使用记录仓储初始化完成")
    
    def save(self, usage_record: UsageRecordEntity) -> UsageRecordEntity:
        """保存使用记录"""
        session = self.Session()
        try:
            usage_model = UsageRecordModel(
                request_id=usage_record.request_id,
                user_id=usage_record.user_id.value if usage_record.user_id else None,
                model_name=usage_record.model_name,
                virtual_model_name=usage_record.virtual_model_name,
                provider_id=usage_record.provider_id.value,
                prompt_tokens=usage_record.prompt_tokens,
                completion_tokens=usage_record.completion_tokens,
                total_tokens=usage_record.total_tokens,
                cached_tokens=usage_record.cached_tokens,
                audio_tokens=usage_record.audio_tokens,
                reasoning_tokens=usage_record.reasoning_tokens,
                cost=usage_record.cost,
                mode=usage_record.mode.value,
                timestamp=usage_record.timestamp
            )
            
            session.add(usage_model)
            session.commit()
            
            # 更新实体的ID
            usage_record.id = usage_model.id
            
            logger.info(f"使用记录保存成功: {usage_record.request_id}")
            return usage_record
        except Exception as e:
            session.rollback()
            logger.error(f"保存使用记录失败: {str(e)}")
            raise
        finally:
            session.close()
    
    def find_by_id(self, record_id: int) -> Optional[UsageRecordEntity]:
        """根据ID查找使用记录"""
        session = self.Session()
        try:
            usage_model = session.query(UsageRecordModel).filter_by(id=record_id).first()
            if usage_model:
                return self._to_entity(usage_model)
            return None
        finally:
            session.close()
    
    def find_by_request_id(self, request_id: str) -> Optional[UsageRecordEntity]:
        """根据请求ID查找使用记录"""
        session = self.Session()
        try:
            usage_model = session.query(UsageRecordModel).filter_by(request_id=request_id).first()
            if usage_model:
                return self._to_entity(usage_model)
            return None
        finally:
            session.close()
    
    def find_by_criteria(self, start_date: Optional[datetime] = None,
                        end_date: Optional[datetime] = None,
                        model_name: Optional[str] = None,
                        virtual_model_name: Optional[str] = None,
                        provider_id: Optional[ProviderId] = None,
                        user_id: Optional[UserId] = None,
                        limit: Optional[int] = None,
                        offset: Optional[int] = None) -> List[UsageRecordEntity]:
        """根据条件查找使用记录"""
        session = self.Session()
        try:
            query = session.query(UsageRecordModel)
            
            if start_date:
                query = query.filter(UsageRecordModel.timestamp >= start_date)
            if end_date:
                query = query.filter(UsageRecordModel.timestamp <= end_date)
            if model_name:
                query = query.filter_by(model_name=model_name)
            if virtual_model_name:
                query = query.filter_by(virtual_model_name=virtual_model_name)
            if provider_id:
                query = query.filter_by(provider_id=provider_id.value)
            if user_id:
                query = query.filter_by(user_id=user_id.value)
            
            # 按时间戳降序排列，最新记录在前
            query = query.order_by(UsageRecordModel.timestamp.desc())
            
            if offset is not None:
                query = query.offset(offset)
            if limit is not None:
                query = query.limit(limit)
                
            usage_models = query.all()
            return [self._to_entity(model) for model in usage_models]
        finally:
            session.close()
    
    def count_by_criteria(self, start_date: Optional[datetime] = None,
                         end_date: Optional[datetime] = None,
                         model_name: Optional[str] = None,
                         virtual_model_name: Optional[str] = None,
                         provider_id: Optional[ProviderId] = None,
                         user_id: Optional[UserId] = None) -> int:
        """根据条件统计使用记录数量"""
        session = self.Session()
        try:
            query = session.query(UsageRecordModel)
            
            if start_date:
                query = query.filter(UsageRecordModel.timestamp >= start_date)
            if end_date:
                query = query.filter(UsageRecordModel.timestamp <= end_date)
            if model_name:
                query = query.filter_by(model_name=model_name)
            if virtual_model_name:
                query = query.filter_by(virtual_model_name=virtual_model_name)
            if provider_id:
                query = query.filter_by(provider_id=provider_id.value)
            if user_id:
                query = query.filter_by(user_id=user_id.value)
            
            return query.count()
        finally:
            session.close()
    
    def get_statistics(self, start_date: Optional[datetime] = None,
                      end_date: Optional[datetime] = None,
                      model_name: Optional[str] = None,
                      provider_id: Optional[ProviderId] = None,
                      user_id: Optional[UserId] = None) -> Dict[str, Any]:
        """获取使用统计"""
        session = self.Session()
        try:
            query = session.query(UsageRecordModel)
            
            if start_date:
                query = query.filter(UsageRecordModel.timestamp >= start_date)
            if end_date:
                query = query.filter(UsageRecordModel.timestamp <= end_date)
            if model_name:
                query = query.filter_by(model_name=model_name)
            if provider_id:
                query = query.filter_by(provider_id=provider_id.value)
            if user_id:
                query = query.filter_by(user_id=user_id.value)
            
            # 计算统计信息
            total_records = query.count()
            total_cost = query.with_entities(func.sum(UsageRecordModel.cost)).scalar() or 0
            total_tokens = query.with_entities(func.sum(UsageRecordModel.total_tokens)).scalar() or 0
            
            return {
                'total_records': total_records,
                'total_cost': float(total_cost),
                'total_tokens': int(total_tokens)
            }
        finally:
            session.close()
    
    def delete_old_records(self, before_date: datetime) -> int:
        """删除旧记录"""
        session = self.Session()
        try:
            result = session.query(UsageRecordModel).filter(
                UsageRecordModel.timestamp < before_date
            ).delete()
            session.commit()
            logger.info(f"删除旧记录成功: {result}条")
            return result
        except Exception as e:
            session.rollback()
            logger.error(f"删除旧记录失败: {str(e)}")
            return 0
        finally:
            session.close()
    
    def find_by_user_id(self, user_id: UserId, limit: Optional[int] = None) -> List[UsageRecordEntity]:
        """根据用户ID查找使用记录"""
        session = self.Session()
        try:
            query = session.query(UsageRecordModel).filter_by(user_id=user_id.value)
            if limit:
                query = query.limit(limit)
            usage_models = query.all()
            return [self._to_entity(model) for model in usage_models]
        finally:
            session.close()
    
    def find_by_api_key_id(self, api_key_id: ApiKeyId, limit: Optional[int] = None) -> List[UsageRecordEntity]:
        """根据API密钥ID查找使用记录"""
        # 当前数据模型中没有api_key_id字段，返回空列表
        return []
    
    def find_by_date_range(self, start_date: datetime, end_date: datetime) -> List[UsageRecordEntity]:
        """根据日期范围查找使用记录"""
        session = self.Session()
        try:
            usage_models = session.query(UsageRecordModel).filter(
                UsageRecordModel.timestamp >= start_date,
                UsageRecordModel.timestamp <= end_date
            ).all()
            return [self._to_entity(model) for model in usage_models]
        finally:
            session.close()
    
    def update(self, usage_record: UsageRecordEntity) -> UsageRecordEntity:
        """更新使用记录"""
        session = self.Session()
        try:
            existing = session.query(UsageRecordModel).filter_by(id=usage_record.id).first()
            if existing:
                existing.request_id = usage_record.request_id
                existing.user_id = usage_record.user_id.value if usage_record.user_id else None
                existing.model_name = usage_record.model_name
                existing.virtual_model_name = usage_record.virtual_model_name
                existing.provider_id = usage_record.provider_id.value
                existing.prompt_tokens = usage_record.prompt_tokens
                existing.completion_tokens = usage_record.completion_tokens
                existing.total_tokens = usage_record.total_tokens
                existing.cached_tokens = usage_record.cached_tokens
                existing.audio_tokens = usage_record.audio_tokens
                existing.reasoning_tokens = usage_record.reasoning_tokens
                existing.cost = usage_record.cost
                existing.mode = usage_record.mode.value
                
                session.commit()
                logger.info(f"使用记录更新成功: {usage_record.id}")
                return usage_record
            else:
                raise ValueError(f"Usage record with id {usage_record.id} not found")
        except Exception as e:
            session.rollback()
            logger.error(f"更新使用记录失败: {str(e)}")
            raise
        finally:
            session.close()
    
    def delete(self, record_id: int) -> bool:
        """删除使用记录"""
        session = self.Session()
        try:
            result = session.query(UsageRecordModel).filter_by(id=record_id).delete()
            session.commit()
            return result > 0
        except Exception as e:
            session.rollback()
            logger.error(f"删除使用记录失败: {str(e)}")
            return False
        finally:
            session.close()
    
    def find_all(self) -> List[UsageRecordEntity]:
        """查找所有使用记录"""
        session = self.Session()
        try:
            usage_models = session.query(UsageRecordModel).all()
            return [self._to_entity(model) for model in usage_models]
        finally:
            session.close()
    
    def find_by_filters(self, filters: Dict[str, Any], limit: Optional[int] = None, offset: Optional[int] = None) -> List[UsageRecordEntity]:
        """根据筛选条件查找使用记录"""
        session = self.Session()
        try:
            query = session.query(UsageRecordModel)
            
            # 添加筛选条件
            if 'start_date' in filters:
                query = query.filter(UsageRecordModel.timestamp >= filters['start_date'])
            
            if 'end_date' in filters:
                query = query.filter(UsageRecordModel.timestamp <= filters['end_date'])
            
            if 'model_name' in filters:
                query = query.filter(
                    (UsageRecordModel.model_name == filters['model_name']) | 
                    (UsageRecordModel.virtual_model_name == filters['model_name'])
                )
            
            if 'provider_id' in filters:
                query = query.filter(UsageRecordModel.provider_id == filters['provider_id'])
            
            # 排序、分页
            query = query.order_by(UsageRecordModel.timestamp.desc())
            
            if offset:
                query = query.offset(offset)
            
            if limit:
                query = query.limit(limit)
            
            usage_models = query.all()
            return [self._to_entity(model) for model in usage_models]
        finally:
            session.close()
    
    def delete_before_date(self, cutoff_date: datetime) -> int:
        """删除指定日期之前的记录，返回删除数量"""
        session = self.Session()
        try:
            result = session.query(UsageRecordModel).filter(
                UsageRecordModel.timestamp < cutoff_date
            ).delete()
            session.commit()
            logger.info(f"删除旧记录成功: {result}条")
            return result
        except Exception as e:
            session.rollback()
            logger.error(f"删除旧记录失败: {str(e)}")
            return 0
        finally:
            session.close()
    
    def delete_all(self) -> int:
        """删除所有记录，返回删除数量"""
        session = self.Session()
        try:
            result = session.query(UsageRecordModel).delete()
            session.commit()
            logger.info(f"删除所有记录成功: {result}条")
            return result
        except Exception as e:
            session.rollback()
            logger.error(f"删除所有记录失败: {str(e)}")
            return 0
        finally:
            session.close()
    
    def _to_entity(self, usage_model: UsageRecordModel) -> UsageRecordEntity:
        """将数据模型转换为领域实体"""
        from ..domain import UsageMode
        
        return UsageRecordEntity(
            record_id=usage_model.id,
            request_id=usage_model.request_id,
            user_id=UserId(usage_model.user_id) if usage_model.user_id else None,
            model_name=usage_model.model_name,
            virtual_model_name=usage_model.virtual_model_name,
            provider_id=ProviderId(usage_model.provider_id),
            prompt_tokens=usage_model.prompt_tokens,
            completion_tokens=usage_model.completion_tokens,
            total_tokens=usage_model.total_tokens,
            cached_tokens=usage_model.cached_tokens,
            audio_tokens=usage_model.audio_tokens,
            reasoning_tokens=usage_model.reasoning_tokens,
            cost=usage_model.cost,
            mode=UsageMode(usage_model.mode),
            timestamp=usage_model.timestamp
        )

# ============= 虚拟模型仓储实现 (Virtual Model Repository Implementation) =============

class SqliteVirtualModelRepository(VirtualModelRepository):
    """基于SQLite的虚拟模型仓储实现"""
    
    def __init__(self, engine):
        self.engine = engine
        Base.metadata.create_all(engine)
        self.Session = sessionmaker(bind=engine)
        logger.info("SQLite虚拟模型仓储初始化完成")
    
    def save(self, virtual_model: 'VirtualModelEntity') -> 'VirtualModelEntity':
        """保存虚拟模型"""
        session = self.Session()
        try:
            from ....models.virtual_model import VirtualModelDB
            import json
            
            vm_model = VirtualModelDB(
                id=virtual_model.id.value,
                name=virtual_model.name,
                description=virtual_model.description,
                model_ids=json.dumps(virtual_model.model_ids),
                enabled=virtual_model.enabled,
                strategy=virtual_model.strategy.value
            )
            
            session.add(vm_model)
            session.commit()
            
            logger.info(f"虚拟模型保存成功: {virtual_model.id.value}")
            return virtual_model
        except Exception as e:
            session.rollback()
            logger.error(f"保存虚拟模型失败: {str(e)}")
            raise
        finally:
            session.close()
    
    def find_by_id(self, model_id: str) -> Optional['VirtualModelEntity']:
        """根据ID查找虚拟模型"""
        session = self.Session()
        try:
            from ....models.virtual_model import VirtualModelDB
            vm_model = session.query(VirtualModelDB).filter_by(id=model_id).first()
            if vm_model:
                return self._to_entity(vm_model)
            return None
        finally:
            session.close()
    
    def find_all(self, include_disabled: bool = False, search_query: Optional[str] = None) -> List['VirtualModelEntity']:
        """查找所有虚拟模型"""
        session = self.Session()
        try:
            from ....models.virtual_model import VirtualModelDB
            from sqlalchemy import or_
            query = session.query(VirtualModelDB)
            if not include_disabled:
                query = query.filter_by(enabled=True)
            
            # 添加搜索功能
            if search_query:
                search_query_lower = search_query.lower()
                query = query.filter(
                    or_(
                        VirtualModelDB.id.contains(search_query_lower),
                        VirtualModelDB.name.contains(search_query_lower)
                    )
                )
            
            vm_models = query.all()
            return [self._to_entity(model) for model in vm_models]
        finally:
            session.close()
    
    def update(self, virtual_model: 'VirtualModelEntity') -> 'VirtualModelEntity':
        """更新虚拟模型"""
        session = self.Session()
        try:
            from ....models.virtual_model import VirtualModelDB
            import json
            
            vm_model = session.query(VirtualModelDB).filter_by(id=virtual_model.id.value).first()
            if not vm_model:
                raise ValueError(f"虚拟模型 {virtual_model.id.value} 不存在")
            
            vm_model.name = virtual_model.name
            vm_model.description = virtual_model.description
            vm_model.model_ids = json.dumps(virtual_model.model_ids)
            vm_model.enabled = virtual_model.enabled
            vm_model.strategy = virtual_model.strategy.value
            
            session.commit()
            
            logger.info(f"虚拟模型更新成功: {virtual_model.id.value}")
            return virtual_model
        except Exception as e:
            session.rollback()
            logger.error(f"更新虚拟模型失败: {str(e)}")
            raise
        finally:
            session.close()
    
    def delete(self, model_id: str) -> bool:
        """删除虚拟模型"""
        session = self.Session()
        try:
            from ....models.virtual_model import VirtualModelDB
            vm_model = session.query(VirtualModelDB).filter_by(id=model_id).first()
            if vm_model:
                session.delete(vm_model)
                session.commit()
                logger.info(f"虚拟模型删除成功: {model_id}")
                return True
            return False
        except Exception as e:
            session.rollback()
            logger.error(f"删除虚拟模型失败: {str(e)}")
            raise
        finally:
            session.close()
    
    def find_by_name(self, name: str) -> Optional['VirtualModelEntity']:
        """根据名称查找虚拟模型"""
        session = self.Session()
        try:
            from ....models.virtual_model import VirtualModelDB
            vm_model = session.query(VirtualModelDB).filter_by(name=name).first()
            if vm_model:
                return self._to_entity(vm_model)
            return None
        finally:
            session.close()
    
    def _to_entity(self, vm_model) -> 'VirtualModelEntity':
        """将数据模型转换为领域实体"""
        from ..domain import VirtualModelEntity, VirtualModelId, VirtualModelStrategy
        import json
        
        return VirtualModelEntity(
            id=VirtualModelId(vm_model.id),
            name=vm_model.name,
            description=vm_model.description,
            model_ids=json.loads(vm_model.model_ids),
            enabled=vm_model.enabled,
            strategy=VirtualModelStrategy(vm_model.strategy)
        )

class ModelMetricsRepositoryImpl(ModelMetricsRepository):
    """模型指标仓储实现"""
    
    def __init__(self, session_factory):
        self.Session = session_factory
    
    def save(self, model_metrics: ModelMetricsEntity) -> ModelMetricsEntity:
        """保存模型指标"""
        session = self.Session()
        try:
            from ....models.model_metrics import ModelMetricsDB
            
            # 检查是否已存在
            existing = session.query(ModelMetricsDB).filter_by(model_id=model_metrics.model_id).first()
            
            if existing:
                # 更新现有记录
                existing.capabilities = model_metrics.capabilities
                existing.performance = model_metrics.performance
                existing.quality = model_metrics.quality
                existing.cost = model_metrics.cost
                existing.special_features = model_metrics.special_features
                existing.updated_at = datetime.utcnow()
            else:
                # 创建新记录
                metrics_model = ModelMetricsDB(
                    model_id=model_metrics.model_id,
                    capabilities=model_metrics.capabilities,
                    performance=model_metrics.performance,
                    quality=model_metrics.quality,
                    cost=model_metrics.cost,
                    special_features=model_metrics.special_features,
                    created_at=datetime.utcnow(),
                    updated_at=datetime.utcnow()
                )
                session.add(metrics_model)
            
            session.commit()
            logger.info(f"模型指标保存成功: {model_metrics.model_id}")
            return model_metrics
        except Exception as e:
            session.rollback()
            logger.error(f"保存模型指标失败: {str(e)}")
            raise
        finally:
            session.close()
    
    def find_by_model_id(self, model_id: str) -> Optional[ModelMetricsEntity]:
        """根据模型ID查找指标"""
        session = self.Session()
        try:
            from ....models.model_metrics import ModelMetricsDB
            metrics_model = session.query(ModelMetricsDB).filter_by(model_id=model_id).first()
            if metrics_model:
                return self._to_entity(metrics_model)
            return None
        finally:
            session.close()
    
    def find_all(self) -> List[ModelMetricsEntity]:
        """查找所有模型指标"""
        session = self.Session()
        try:
            from ....models.model_metrics import ModelMetricsDB
            metrics_models = session.query(ModelMetricsDB).all()
            return [self._to_entity(model) for model in metrics_models]
        finally:
            session.close()
    
    def update(self, model_metrics: ModelMetricsEntity) -> ModelMetricsEntity:
        """更新模型指标"""
        return self.save(model_metrics)  # save方法已处理更新逻辑
    
    def delete(self, model_id: str) -> bool:
        """删除模型指标"""
        session = self.Session()
        try:
            from ....models.model_metrics import ModelMetricsDB
            metrics_model = session.query(ModelMetricsDB).filter_by(model_id=model_id).first()
            if metrics_model:
                session.delete(metrics_model)
                session.commit()
                logger.info(f"模型指标删除成功: {model_id}")
                return True
            return False
        except Exception as e:
            session.rollback()
            logger.error(f"删除模型指标失败: {str(e)}")
            raise
        finally:
            session.close()
    
    def _to_entity(self, metrics_model) -> ModelMetricsEntity:
        """将数据模型转换为领域实体"""
        from ..domain import ModelMetricsEntity
        
        return ModelMetricsEntity(
            model_id=metrics_model.model_id,
            capabilities=metrics_model.capabilities,
            performance=metrics_model.performance,
            quality=metrics_model.quality,
            cost=metrics_model.cost,
            special_features=metrics_model.special_features
        )