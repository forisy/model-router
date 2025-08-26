import json
from pathlib import Path
from copy import deepcopy
from modules.utils.env import resolve_env

import json
import os
import uuid
import time
from sqlalchemy import create_engine, Column, String, Text, Boolean, Integer, Float, DateTime
from sqlalchemy.orm import sessionmaker
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy_utils import database_exists, create_database
from datetime import datetime
from .virtual_model import VirtualModelManager
from .model_metrics import ModelMetricsManager
from ..core.onion.interfaces import ModelRepository, VirtualModelRepository
from ..core.onion.infrastructure.repositories import SqliteModelRepository, SqliteVirtualModelRepository
from .virtual_model_error_tracker import VirtualModelErrorTracker
from ..core.onion.domain import ModelId

# 获取日志记录器
from modules.utils.global_logger import get_logger

logger = get_logger('models.manager')

# 定义数据库模型
Base = declarative_base()

class ModelConfigDB(Base):
    __tablename__ = 'model_configs'
    id = Column(String, primary_key=True)
    config_json = Column(Text, nullable=False)
    enabled = Column(Boolean, default=True, index=True)  # 用户启用标识字段，添加索引
    synced = Column(Boolean, default=True, index=True)  # 同步状态标识字段，添加索引

    def __repr__(self):
        return f"<ModelConfigDB(id='{self.id}', enabled='{self.enabled}', synced='{self.synced}')>"

class ApiKeyDB(Base):
    __tablename__ = 'api_keys'
    id = Column(String, primary_key=True) # Unique ID for the API Key
    provider_id = Column(String, nullable=False, index=True) # Provider ID，添加索引
    api_key = Column(String, nullable=False) # The API Key itself
    enabled = Column(Boolean, default=True, index=True) # Add enabled field，添加索引
    # 可以添加其他字段，例如：
    # last_used = Column(DateTime, default=datetime.utcnow)
    # status = Column(String, default='active')

    def __repr__(self):
        return f"<ApiKeyDB(id='{self.id}', provider_id='{self.provider_id}')>"

class UsageRecordDB(Base):
    __tablename__ = 'usage_records'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    model_name = Column(String, nullable=False, index=True)  # 添加索引
    virtual_model_name = Column(String, nullable=True, index=True)  # 添加虚拟模型名称字段，添加索引
    provider_id = Column(String, nullable=False, index=True)  # 添加索引
    user_id = Column(String, nullable=True, index=True)  # 添加索引
    prompt_tokens = Column(Integer, default=0)
    completion_tokens = Column(Integer, default=0)
    total_tokens = Column(Integer, default=0)
    cached_tokens = Column(Integer, default=0)  # 添加缓存token字段
    audio_tokens = Column(Integer, default=0)  # 添加音频token字段
    reasoning_tokens = Column(Integer, default=0)  # 添加推理token字段
    cost = Column(Float, default=0.0)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)  # 添加索引
    request_id = Column(String, nullable=True)
    mode = Column(String, default="standard", index=True)  # 添加模式字段，添加索引

    def __repr__(self):
        return f"<UsageRecordDB(id='{self.id}', model='{self.model_name}', provider='{self.provider_id}')>"


class ModelManager:
    def __init__(self, config_path=None, db_path='sqlite:///models.db', model_repository=None, virtual_model_repository=None):
        # 从环境变量获取数据目录路径，默认为项目根目录下的data目录
        from modules.utils.path_manager import path_manager
        
        # 如果未提供config_path，则使用data目录下的config.json
        if config_path is None:
            config_path = path_manager.main_config
            
        self.config_path = config_path
        self.providers = {}
        self.raw_providers = {} # 用于存储原始的、未解析的提供商配置
        # self.model_configs = [] # 模型配置将从数据库加载
        self.model_mappings = {}
        self.flattened_models = {}
        # self.api_key_pools = {} # API Key 将按单个 Key 管理，不再是池
        
        # 数据库初始化
        self.db_path = db_path # 保存数据库路径
        if not database_exists(self.db_path):
            logger.info(f"数据库 {self.db_path} 不存在，正在创建...")
            create_database(self.db_path)
            logger.info(f"数据库 {self.db_path} 创建成功。")
        
        self.engine = create_engine(self.db_path, pool_size=10, max_overflow=20)  # 添加连接池配置
        
        Base.metadata.create_all(self.engine) # 创建表
        self.Session = sessionmaker(bind=self.engine)
        
        # 初始化Repository
        self.model_repository = model_repository or SqliteModelRepository(self.engine)
        self.virtual_model_repository = virtual_model_repository or SqliteVirtualModelRepository(self.engine)
        
        # 初始化错误跟踪器
        self.error_tracker = VirtualModelErrorTracker(self.engine)
        
        # 初始化虚拟模型管理器
        self.virtual_model_manager = VirtualModelManager(
            virtual_model_repository=self.virtual_model_repository,
            error_tracker=self.error_tracker,
            model_repository=self.model_repository
        )
        # 初始化模型指标管理器（延迟初始化）
        self.metrics_manager = None
        
        # 配置变更通知相关
        self.last_notification_check = 0
        self.notification_check_interval = 5  # 检查间隔（秒）
        
        self.reload(config_path) # 重新加载配置，现在会从文件加载提供商，从数据库加载模型
    
    def _ensure_metrics_manager(self):
        """确保 metrics_manager 已初始化"""
        if self.metrics_manager is None:
            try:
                from modules.core.container import get_service
                model_metrics_repository = get_service('model_metrics_repository')
                self.metrics_manager = ModelMetricsManager(model_metrics_repository)
            except ValueError:
                # 如果服务未注册，使用默认实现
                logger.warning("model_metrics_repository 服务未注册，使用默认实现")
                from modules.core.onion.infrastructure.repositories import ModelMetricsRepositoryImpl
                from sqlalchemy.orm import sessionmaker
                model_metrics_repository = ModelMetricsRepositoryImpl(sessionmaker(bind=self.engine))
                self.metrics_manager = ModelMetricsManager(model_metrics_repository)
    
    def _get_model_metrics(self, model_id):
        """获取模型指标（带延迟初始化）"""
        self._ensure_metrics_manager()
        return self.metrics_manager.get_model_metrics(model_id) if self.metrics_manager else {}

    def save_config(self):
        logger.info(f"保存提供商配置到文件: {self.config_path}")
        try:
            config_data = {
                "providers": self.raw_providers,
            }
            with open(self.config_path, "w", encoding="utf-8") as f:
                json.dump(config_data, f, indent=4, ensure_ascii=False)
            logger.info("提供商配置保存成功")
        except Exception as e:
            logger.error(f"保存提供商配置失败: {str(e)}")
            raise
        # API Key 的保存将由单独的方法处理，不再在此处统一保存

    def load_config(self, path):
        logger.info(f"开始加载配置文件 (仅提供商配置): {path}")
        p = Path(path)
        if not p.exists():
            logger.error(f"配置文件未找到: {path}")
            raise FileNotFoundError(f"Config file not found: {path}")
        
        try:
            from modules.utils.config_manager import ConfigManager
            raw_data = ConfigManager.load_json_config(str(p))
            
            # 记录配置文件的基本信息
            provider_count = len(raw_data.get("providers", {}))
            logger.info(f"配置文件加载成功: {path}, 包含 {provider_count} 个提供商配置")
            
            # 存储原始数据
            self.raw_providers = raw_data.get("providers", {})
            
            # 解析环境变量并过滤掉未启用的提供商
            resolved_data = resolve_env(raw_data)
            providers = resolved_data.get("providers", {})
            
            # 默认启用状态为true
            enabled_providers = {}
            for provider_id, provider_config in providers.items():
                if "enabled" not in provider_config:
                    provider_config["enabled"] = True
                if provider_config["enabled"]:
                    enabled_providers[provider_id] = provider_config
            
            resolved_data["providers"] = enabled_providers
            logger.info(f"过滤后启用的提供商数量: {len(enabled_providers)}")
            logger.info("环境变量解析完成")
            
            return resolved_data
        except Exception as e:
            logger.error(f"加载配置文件时发生错误: {str(e)}")
            raise

    def check_config_change_notification(self):
        """检查配置变更通知并重新加载配置"""
        import time
        import os
        import json
        
        # 检查是否到了检查间隔
        current_time = time.time()
        if current_time - self.last_notification_check < self.notification_check_interval:
            return False
            
        self.last_notification_check = current_time
        
        # 检查通知文件是否存在
        from modules.utils.path_manager import path_manager
        notification_file = os.path.join(path_manager.config_dir, '.config_changed')
        
        if os.path.exists(notification_file):
            try:
                # 读取通知文件
                with open(notification_file, 'r') as f:
                    notification = json.load(f)
                    
                logger.info(f"Detected configuration change notification: {notification}")
                
                # 重新加载配置
                self.reload()
                
                # 删除通知文件
                os.remove(notification_file)
                logger.info("Configuration reloaded and notification file removed")
                
                return True
            except Exception as e:
                logger.error(f"Error processing configuration change notification: {e}")
                
        return False

    def reload(self, config_path=None, rebuild_flattened=True, provider_ids=None):
        # 如果没有提供配置路径，使用之前保存的路径
        if config_path is None:
            config_path = self.config_path
            logger.info(f"使用现有配置路径重新加载: {config_path}")
        else:
            logger.info(f"使用新配置路径重新加载: {config_path}")
        
        # 记录重新加载前的状态
        old_provider_count = len(self.providers)
        old_model_ids = list(self.model_mappings.keys())
        logger.info(f"重新加载前: {old_provider_count} 个提供商, {len(old_model_ids)} 个模型")
        
        # 加载提供商配置
        try:
            config = self.load_config(config_path)
            self.config_path = config_path  # 更新配置路径
            
            # 重新加载全局配置
            from modules.utils.global_config import global_config
            global_config.reload()
            logger.info("全局配置已重新加载")
            
            # 更新提供商配置
            # self.raw_providers 已经在 load_config 中设置
            self.providers = config.get("providers", {})
            logger.info(f"更新了 {len(self.providers)} 个提供商配置")
            
            # 从数据库加载模型配置
            self._load_models_from_db()
            logger.info(f"从数据库加载了 {len(self.model_mappings)} 个模型配置")

            # 从数据库加载 API Key
            self._load_api_keys_from_db()
            logger.info(f"从数据库加载了 {sum(len(v) for v in self.api_key_pools.values())} 个 API Key，分布在 {len(self.api_key_pools)} 个提供商下")
            
            # 构建扁平化模型配置（只有在需要时才重新构建）
            if rebuild_flattened:
                if provider_ids:
                    # 只重新构建指定提供商的模型
                    logger.info(f"开始构建指定提供商的扁平化模型配置: {provider_ids}")
                    # 先找出属于这些提供商的模型
                    models_to_rebuild = {}
                    for model_id, model_data in self.model_mappings.items():
                        if model_data.get('provider') in provider_ids:
                            models_to_rebuild[model_id] = model_data
                    
                    # 为这些模型构建扁平化配置
                    for model_id, model_data in models_to_rebuild.items():
                        # 检查模型是否启用
                        db_model = self.model_repository.find_by_id(ModelId(model_id))
                        if db_model and db_model.enabled:
                            self.flattened_models[model_id] = self.build_model_config(model_id)
                    logger.info(f"完成指定提供商的扁平化模型配置, 共 {len(models_to_rebuild)} 个模型")
                else:
                    # 重新构建所有模型的扁平化配置
                    logger.info("开始构建所有扁平化模型配置...")
                    self.flattened_models = {}
                    # 只为启用的模型构建扁平化配置
                    for model_id, model_data in self.model_mappings.items():
                        # 检查模型是否启用
                        db_model = self.model_repository.find_by_id(ModelId(model_id))
                        if db_model and db_model.enabled:
                            self.flattened_models[model_id] = self.build_model_config(model_id)
                    logger.info(f"完成所有扁平化模型配置, 共 {len(self.flattened_models)} 个启用的模型")
            else:
                logger.info("跳过构建扁平化模型配置")
            
            # 记录重新加载后的状态变化
            added_models = set(self.model_mappings.keys()) - set(old_model_ids)
            removed_models = set(old_model_ids) - set(self.model_mappings.keys())
            
            logger.info(f"配置重新加载完成, 新增 {len(added_models)} 个模型, 移除 {len(removed_models)} 个模型")
        except Exception as e:
            logger.error(f"重新加载配置失败: {str(e)}")
            raise

    def _load_models_from_db(self):
        from modules.utils.performance_monitor import PerformanceMonitor
        with PerformanceMonitor.monitor_db_operation("load_models_from_db"):
            try:
                model_entities = self.model_repository.find_all()
                self.model_mappings = {}
                # self.model_configs = [] # 清空旧的模型配置列表
                for model_entity in model_entities:
                    model_data = json.loads(model_entity.config_json)
                    # 保存所有模型到model_mappings，但在使用时根据enabled状态过滤
                    self.model_mappings[model_data["id"]] = model_data
                    # self.model_configs.append(model_data)
                logger.info(f"成功从数据库加载 {len(self.model_mappings)} 个模型配置")
            except Exception as e:
                logger.error(f"从数据库加载模型配置失败: {str(e)}")
                raise

    def _load_api_keys_from_db(self):
        from modules.utils.performance_monitor import PerformanceMonitor
        with PerformanceMonitor.monitor_db_operation("load_api_keys_from_db"):
            session = self.Session()
            try:
                db_keys = session.query(ApiKeyDB).all()
                # 重新组织数据，按 provider_id 分组
                api_keys_by_provider = {}
                for db_key in db_keys:
                    if db_key.provider_id not in api_keys_by_provider:
                        api_keys_by_provider[db_key.provider_id] = []

                self.api_key_pools = api_keys_by_provider
                logger.info(f"从数据库加载了 {sum(len(v) for v in self.api_key_pools.values())} 个 API Key，分布在 {len(self.api_key_pools)} 个提供商下")
                for db_key in db_keys:
                    api_keys_by_provider[db_key.provider_id].append({
                        "id": db_key.id,
                        "api_key": db_key.api_key,
                        "enabled": db_key.enabled
                    })
                self.api_key_pools = api_keys_by_provider
                logger.info(f"成功从数据库加载 {len(db_keys)} 个 API Key，分布在 {len(api_keys_by_provider)} 个提供商下")
            except Exception as e:
                logger.error(f"从数据库加载 API Key 失败: {str(e)}")
                raise
            finally:
                session.close()

    def get_models_info(self, search_query=None, provider=None, include_disabled=False, include_unsynced=False, include_virtual=False):
        """
        获取所有模型的信息，如果提供了 search_query，则进行筛选。
        如果提供了 provider，则只返回该提供商的模型。
        如果 include_disabled 为 True，则包含禁用的模型。
        如果 include_unsynced 为 True，则包含未同步的模型。
        如果 include_virtual 为 True，则包含虚拟模型。
        """
        try:
            # 获取所有模型
            all_models = self.model_repository.find_all()
            
            models_info = []
            for db_model in all_models:
                # 根据参数决定是否包含禁用的模型
                if not include_disabled and not db_model.enabled:
                    continue
                    
                # 根据参数决定是否包含未同步的模型
                if not include_unsynced and not db_model.synced:
                    continue
                    
                model_data = json.loads(db_model.config_json)
                
                # 确保模型数据是字典类型
                if not isinstance(model_data, dict):
                    logger.warning(f"模型数据格式不正确，跳过: {model_data}")
                    continue

                # 检查模型所属的提供商是否启用（即使模型本身启用，但如果提供商禁用，也不应返回）
                model_provider = model_data.get('provider')
                if not include_disabled and model_provider and model_provider in self.raw_providers:
                    provider_config = self.raw_providers[model_provider]
                    if not provider_config.get("enabled", True):
                        # 提供商已禁用，跳过此模型
                        continue

                # 检查 provider 过滤
                if provider and model_data.get('provider') != provider:
                    continue

                # 检查 search_query
                if search_query:
                    search_query_lower = search_query.lower()
                    # 检查 id, name, provider 字段是否包含搜索词
                    id_match = model_data.get('id') and search_query_lower in model_data['id'].lower()
                    name_match = model_data.get('name') and search_query_lower in model_data['name'].lower()
                    provider_match = model_data.get('provider') and search_query_lower in model_data['provider'].lower()
                    
                    
                    if not (id_match or name_match or provider_match):
                        continue # 不匹配则跳过

                # 构建模型信息，确保所有字段都存在，如果不存在则提供默认值
                
                model_name = model_data.get('name') or model_data.get('id')
                if not model_name.startswith(model_data.get("provider")) and model_name:
                    model_name = f"{model_data.get('provider')}/{model_name}"

                info = {
                    **model_data,
                    "name": model_name,
                    "stream": model_data.get("stream", False),
                    "extends": model_data.get("extends", []),
                    "enabled": db_model.enabled,  # 添加启用状态
                    "synced": db_model.synced,   # 添加同步状态
                    "deleted": False,  # 添加删除状态，默认为False
                    "metrics": self._get_model_metrics(model_data.get('id')) or {}  # 添加模型指标
                }
                # logger.debug(f"Model info for {model_data.get('id')}: {info}")
                models_info.append(info)
            
            # 如果需要包含虚拟模型，则添加虚拟模型到列表中
            if include_virtual:
                try:
                    # 获取所有虚拟模型，传递搜索查询参数
                    virtual_models = self.virtual_model_manager.get_all_virtual_models(
                        include_disabled=include_disabled, 
                        search_query=None
                    )
                    
                    # 将虚拟模型转换为与普通模型相同的格式
                    for vm in virtual_models:
                        if not search_query or f"virtual/{vm['id']}".find(search_query) > -1:
                            virtual_model_entry = {
                                "id": f"virtual/{vm['id']}",
                                "name": vm['name'],
                                "description": vm['description'],
                                "provider": "virtual",  # 虚拟模型的提供商标识
                                "type": "virtual",  # 虚拟模型类型
                                "enabled": vm['enabled'],
                                "deleted": False,
                                "stream": True,
                                "metrics": {}  # 虚拟模型可能没有具体的指标
                            }
                            models_info.append(virtual_model_entry)
                except Exception as e:
                    logger.warning(f"获取虚拟模型列表失败: {str(e)}")
            
            logger.info(f"get_models_info returning {len(models_info)} models")
            return {"data": models_info}
        except Exception as e:
            logger.error(f"获取模型信息失败: {str(e)}")
            raise

    def get_api_keys_by_provider(self, provider_id, enabled_only=True):
        keys = self.api_key_pools.get(provider_id, [])
        if enabled_only:
            return [key for key in keys if key.get('enabled', True)]
        return keys

    def add_api_key_to_db(self, provider_id: str, api_key_data: dict):
        session = self.Session()
        try:
            import uuid
            key_id = api_key_data.get("id", str(uuid.uuid4()))
            api_key_value = api_key_data["api_key"]

            existing_key = session.query(ApiKeyDB).filter_by(id=key_id).first()
            enabled_value = api_key_data.get("enabled", True) # 默认为 True
            if existing_key:
                existing_key.api_key = api_key_value
                existing_key.enabled = enabled_value
                logger.info(f"API Key {key_id} for provider {provider_id} updated in DB.")
            else:
                new_key = ApiKeyDB(id=key_id, provider_id=provider_id, api_key=api_key_value, enabled=enabled_value)
                session.add(new_key)
                logger.info(f"API Key for provider {provider_id} added to DB with ID {key_id}.")
            session.commit()
        except Exception as e:
            session.rollback()
            logger.error(f"添加 API Key 到数据库失败: {str(e)}")
            raise
        finally:
            session.close()

    def update_api_key_in_db(self, key_id, provider_id, api_key_data):
        session = self.Session()
        try:
            # 查找现有的 API Key 记录
            api_key_record = session.query(ApiKeyDB).filter_by(id=key_id).first()
            if api_key_record:
                # 更新字段
                api_key_record.provider_id = provider_id
                api_key_record.api_key = api_key_data.get('api_key', api_key_record.api_key)
                api_key_record.enabled = api_key_data.get('enabled', api_key_record.enabled)
                session.commit()
                logger.info(f"API Key {key_id} for provider {provider_id} updated in DB.")
            else:
                logger.warning(f"尝试更新不存在的 API Key: {key_id}")
                raise ValueError(f"API Key with ID {key_id} not found.")
        except Exception as e:
            session.rollback()
            logger.error(f"更新 API Key {key_id} 失败: {str(e)}")
            raise
        finally:
            session.close()

    def get_api_key_by_id(self, key_id: str):
        session = self.Session()
        try:
            api_key_record = session.query(ApiKeyDB).filter_by(id=key_id).first()
            if api_key_record:
                return {
                    "id": api_key_record.id,
                    "provider_id": api_key_record.provider_id,
                    "api_key": api_key_record.api_key,
                    "enabled": api_key_record.enabled
                }
            return None
        except Exception as e:
            logger.error(f"获取 API Key {key_id} 失败: {str(e)}")
            raise
        finally:
            session.close()

    def delete_api_key_from_db(self, key_id: str):
        session = self.Session()
        try:
            key_to_delete = session.query(ApiKeyDB).filter_by(id=key_id).first()
            if key_to_delete:
                session.delete(key_to_delete)
                session.commit()
                logger.info(f"API Key {key_id} deleted from DB.")
            else:
                logger.warning(f"API Key {key_id} not found in DB.")
        except Exception as e:
            session.rollback()
            logger.error(f"从数据库删除 API Key {key_id} 失败: {str(e)}")
            raise
        finally:
            session.close()

    def delete_api_keys_by_provider_id(self, provider_id: str):
        session = self.Session()
        try:
            # 删除某个提供商下的所有API Key
            session.query(ApiKeyDB).filter_by(provider_id=provider_id).delete(synchronize_session=False)
            session.commit()
            logger.info(f"所有属于提供商 {provider_id} 的 API Key 已从数据库删除。")
        except Exception as e:
            session.rollback()
            logger.error(f"删除提供商 {provider_id} 的 API Key 失败: {str(e)}")
            raise
        finally:
            session.close()

    def save_api_keys_for_provider(self, provider_id: str, api_keys: list):
        session = self.Session()
        try:
            # 先删除该提供商旧的所有API Key
            session.query(ApiKeyDB).filter_by(provider_id=provider_id).delete(synchronize_session=False)
            session.commit()

            # 再添加新的API Key
            for key_data in api_keys:
                key_id = key_data.get("id", str(uuid.uuid4())) # 如果没有提供ID，则生成一个新的UUID
                enabled_value = key_data.get("enabled", True) # 默认为 True
                new_key = ApiKeyDB(id=key_id, provider_id=provider_id, api_key=key_data["api_key"], enabled=enabled_value)
                session.add(new_key)
            session.commit()
            logger.info(f"API Keys for provider {provider_id} saved to DB.")
        except Exception as e:
            session.rollback()
            logger.error(f"保存提供商 {provider_id} 的 API Keys 失败: {str(e)}")
            raise
        finally:
            session.close()

    def add_model_to_db(self, model_data: dict):
        try:
            from ..core.onion.domain import ModelEntity, ModelId
            
            model_id = model_data["id"]
            # 检查模型是否已存在
            existing_model = self.model_repository.find_by_id(ModelId(model_id))
            if existing_model:
                logger.info(f"模型 {model_id} 已存在，更新其配置")
                existing_model.config_json = json.dumps(model_data, ensure_ascii=False)
                # 如果模型未同步，则恢复同步状态
                if not existing_model.synced:
                    logger.info(f"模型 {model_id} 之前未同步，现在恢复同步状态")
                    existing_model.synced = True
                # 保持模型的用户启用状态不变
                self.model_repository.update(existing_model)
            else:
                logger.info(f"添加新模型 {model_id} 到数据库")
                new_model = ModelEntity(
                    model_id=ModelId(model_id),
                    config_json=json.dumps(model_data, ensure_ascii=False),
                    enabled=True,
                    synced=True
                )
                self.model_repository.save(new_model)
            logger.info(f"模型 {model_id} 已保存到数据库")
            # self.reload() # 移除此行，reload将在sync_models完成后统一调用
        except Exception as e:
            logger.error(f"保存模型 {model_id} 到数据库失败: {str(e)}")
            raise

    def delete_model_from_db(self, model_id: str):
        try:
            # 确保传入的是 ModelId 对象
            from ..core.onion.domain import ModelId
            if isinstance(model_id, str):
                model_id = ModelId(model_id)
                
            model_to_delete = self.model_repository.find_by_id(model_id)
            if model_to_delete:
                success = self.model_repository.delete(model_id)
                if success:
                    logger.info(f"模型 {model_id.value} 已从数据库删除")
                    # self.reload() # 移除此行，reload将在sync_models完成后统一调用
                    return True
                else:
                    logger.warning(f"模型 {model_id.value} 删除失败")
                    return False
            else:
                logger.warning(f"尝试删除的模型 {model_id.value} 不存在于数据库中")
                return False
        except Exception as e:
            logger.error(f"从数据库删除模型 {model_id if isinstance(model_id, str) else model_id.value} 失败: {str(e)}")
            raise
    
    def update_model_in_db(self, model_id: str, model_data: dict):
        """更新数据库中的模型信息"""
        try:
            from ..core.onion.domain import ModelEntity, ModelId
            
            # 查找现有模型
            existing_model = self.model_repository.find_by_id(model_id)
            if not existing_model:
                logger.warning(f"尝试更新的模型 {model_id} 不存在于数据库中")
                raise ValueError(f"模型 {model_id} 不存在")
            
            # 更新模型配置，保留原有的enabled和synced状态
            existing_model.config_json = json.dumps(model_data, ensure_ascii=False)
            self.model_repository.update(existing_model)
            
            logger.info(f"模型 {model_id} 已在数据库中更新")
            # self.reload() # 移除此行，reload将在调用方统一调用
        except Exception as e:
            logger.error(f"更新数据库中的模型 {model_id} 失败: {str(e)}")
            raise
    
    def set_model_enabled(self, model_id: str, enabled: bool):
        """
        设置模型的启用状态
        
        :param model_id: 模型ID
        :param enabled: 启用状态
        """
        try:
            model = self.model_repository.find_by_id(model_id)
            if model:
                model.enabled = enabled
                self.model_repository.update(model)
                logger.info(f"模型 {model_id} 的启用状态已设置为 {enabled}")
            else:
                logger.warning(f"尝试设置启用状态的模型 {model_id} 不存在于数据库中")
        except Exception as e:
            logger.error(f"设置模型 {model_id} 的启用状态失败: {str(e)}")
            raise

    def build_model_config(self, model_id):
        logger.debug(f"开始构建模型配置: {model_id}")
        model = self.model_mappings[model_id]
        base_config = {}

        # Step 1: Handle inheritance
        parents = model.get("extends", [])
        if parents:
            logger.debug(f"模型 {model_id} 继承自: {parents}")
            for parent_id in parents:
                if parent_id not in self.model_mappings:
                    logger.error(f"父模型未找到: {parent_id}")
                    # raise ValueError(f"Parent model '{parent_id}' not found")
                    continue
                logger.debug(f"处理父模型 {parent_id} 的配置")
                # 如果父模型已经扁平化，直接使用扁平化的配置
                if parent_id in self.flattened_models:
                    parent_config = self.flattened_models[parent_id]
                    logger.debug(f"使用已扁平化的父模型配置: {parent_id}")
                else:
                    # 否则递归构建父模型配置
                    parent_config = self.build_model_config(parent_id)
                    logger.debug(f"递归构建父模型配置: {parent_id}")

                # 移除父模型的 template 字段
                if "template" in parent_config:
                    del parent_config["template"]

                self.deep_merge(base_config, parent_config)
                logger.debug(f"合并父模型 {parent_id} 的配置完成")

        # Step 2: Merge own 'merge'
        if "merge" in model:
            logger.debug(f"合并模型 {model_id} 的 'merge' 字段")
            self.deep_merge(base_config, model["merge"])

        # Step 3: Copy all non-reserved keys from top level
        logger.debug(f"复制模型 {model_id} 的非保留字段")
        keys_to_copy = {k: v for k, v in model.items() if k not in {"extends", "merge", "remove", "provider"}}
        self.deep_merge(base_config, keys_to_copy)

        # Step 4: Remove fields specified in 'remove'
        remove_fields = model.get("remove", [])
        if remove_fields:
            logger.debug(f"移除模型 {model_id} 中指定的字段: {remove_fields}")
            for key_path in remove_fields:
                self.remove_key(base_config, key_path)

        # 设置提供商
        provider = model.get("provider", 'openai')
        base_config["provider"] = provider
        logger.debug(f"模型 {model_id} 使用提供商: {provider}")

        logger.debug(f"模型 {model_id} 配置构建完成")
        # 将 extends 字段添加到最终配置中，以便前端展示
        if "extends" in model:
            base_config["extends"] = model["extends"]

        return base_config


    def deep_merge(self, base, update):
        for key, value in update.items():
            if isinstance(value, dict) and key in base and isinstance(base[key], dict):
                self.deep_merge(base[key], value)
            else:
                base[key] = value

    def remove_key(self, d, key_path):
        keys = key_path.split('.')
        current = d
        for k in keys[:-1]:
            if not isinstance(current, dict) or k not in current:
                return
            current = current[k]
        if isinstance(current, dict) and keys[-1] in current:
            del current[keys[-1]]

    def get_model_config(self, model_id):
        # 首先检查是否为带virtual/前缀的虚拟模型
        if model_id.startswith("virtual/"):
            virtual_model_id = model_id[len("virtual/"):]
            logger.info(f"检测到带前缀的虚拟模型请求: {model_id}，实际ID: {virtual_model_id}")
            virtual_model = self.virtual_model_manager.get_virtual_model(virtual_model_id)
        else:
            # 检查是否为普通虚拟模型ID
            virtual_model = self.virtual_model_manager.get_virtual_model(model_id)
        
        if virtual_model and virtual_model["enabled"]:
            actual_virtual_model_id = virtual_model["id"]
            if not model_id.startswith("virtual/"):
                actual_virtual_model_id = f"virtual/{virtual_model['id']}"
                
            logger.info(f"检测到虚拟模型请求: {model_id}")
            # 如果是启用的虚拟模型，从中选择一个实际模型
            selected_model_id = self.virtual_model_manager.select_model_from_virtual(virtual_model["id"])
            logger.info(f"从虚拟模型 {actual_virtual_model_id} 中选择实际模型: {selected_model_id}")
            # 递归调用获取实际模型的配置
            return self.get_model_config(selected_model_id)
        
        # 检查缓存中是否存在模型配置
        if hasattr(self, '_model_config_cache') and model_id in self._model_config_cache:
            cached_config = self._model_config_cache[model_id]
            # 检查缓存是否过期（1分钟）
            if time.time() - cached_config.get('cached_at', 0) < 60:
                logger.debug(f"从缓存获取模型配置: {model_id}")
                return cached_config['config']
        
        if model_id not in self.flattened_models:
            # 检查模型是否存在但被禁用
            db_model = self.model_repository.find_by_id(model_id)
            if db_model:
                if db_model.enabled:
                    # 模型存在且启用，但不在flattened_models中，这可能是一个错误
                    raise ValueError(f"Model '{model_id}' not found in flattened models")
                else:
                    # 模型存在但被禁用
                    raise ValueError(f"Model '{model_id}' is disabled")
            else:
                # 模型不存在
                raise ValueError(f"Model '{model_id}' not found")
        
        # 缓存模型配置（1分钟有效期）
        config = self.flattened_models[model_id]
        if not hasattr(self, '_model_config_cache'):
            self._model_config_cache = {}
        self._model_config_cache[model_id] = {
            'config': config,
            'cached_at': time.time()
        }
        
        return config

    def invalidate_model_config_cache(self, model_id=None):
        """
        使模型配置缓存失效
        
        :param model_id: 模型ID，如果为None则清除所有缓存
        """
        if model_id:
            if hasattr(self, '_model_config_cache') and model_id in self._model_config_cache:
                del self._model_config_cache[model_id]
                logger.debug(f"模型配置缓存已清除: {model_id}")
        else:
            if hasattr(self, '_model_config_cache'):
                self._model_config_cache.clear()
                logger.debug("所有模型配置缓存已清除")
    
    def sync_all_models(self):
        """同步所有提供商的模型"""
        try:
            from modules.core.container import get_service
            model_sync_service = get_service('model_sync_service')
            result = model_sync_service.sync_models()
            logger.info("所有提供商的模型同步完成")
            return result
        except Exception as e:
            logger.error(f"同步所有提供商的模型失败: {str(e)}")
            raise
    
    def sync_provider_models(self, provider_id: str):
        """同步指定提供商的模型"""
        try:
            from modules.core.container import get_service
            model_sync_service = get_service('model_sync_service')
            result = model_sync_service.sync_models(provider_ids=[provider_id])
            logger.info(f"提供商 {provider_id} 的模型同步完成")
            return result
        except Exception as e:
            logger.error(f"同步提供商 {provider_id} 的模型失败: {str(e)}")
            raise
            
    def get_all_providers(self):
        """获取所有提供商配置（包括禁用的）"""
        providers_list = []
        # 使用 raw_providers 来获取所有提供商，包括禁用的
        for provider_id, provider_config in self.raw_providers.items():
            # 创建一个新的提供商对象，包含必要的字段
            provider = {
                "id": provider_id,
                **provider_config
            }
            providers_list.append(provider)
        return providers_list
        
    def get_provider(self, provider_id):
        """根据ID获取提供商配置（包括禁用的）"""
        if provider_id in self.raw_providers:
            # 创建一个新的提供商对象，包含必要的字段
            provider = {
                "id": provider_id,
                **self.raw_providers[provider_id]
            }
            return provider
        return None
        
    def add_provider(self, provider_data):
        """添加新的提供商配置"""
        provider_id = provider_data.get('id')
        if not provider_id:
            raise ValueError("提供商ID不能为空")
            
        if provider_id in self.raw_providers:
            raise ValueError(f"提供商 {provider_id} 已存在")
            
        # 保存提供商配置到文件
        self.raw_providers[provider_id] = provider_data
        # 同时更新 providers（如果提供商启用）
        if provider_data.get("enabled", True):
            self.providers[provider_id] = provider_data
        self.save_config()
        
        # 返回创建的提供商对象
        provider = {
            "id": provider_id,
            **provider_data
        }
        return provider
        
    def update_provider(self, provider_id, provider_data):
        """更新提供商配置"""
        if provider_id not in self.raw_providers:
            raise ValueError(f"提供商 {provider_id} 不存在")
            
        # 保留原有的认证和代理配置，如果新数据中没有提供
        existing_provider = self.raw_providers[provider_id]
            
        # 更新提供商配置
        self.raw_providers[provider_id] = {
            **existing_provider,
            **provider_data
        }
        # 同时更新 providers（如果提供商启用）
        if provider_data.get("enabled", True):
            self.providers[provider_id] = {
                **existing_provider,
                **provider_data
            }
        else:
            # 如果提供商被禁用，从 providers 中移除
            if provider_id in self.providers:
                del self.providers[provider_id]
        self.save_config()
        
        # 返回更新后的提供商对象
        provider = {
            "id": provider_id,
            **provider_data
        }
        return provider
        
    def delete_provider(self, provider_id):
        """删除提供商配置"""
        if provider_id not in self.raw_providers:
            raise ValueError(f"提供商 {provider_id} 不存在")
            
        # 删除提供商配置
        if provider_id in self.raw_providers:
            del self.raw_providers[provider_id]
        if provider_id in self.providers:
            del self.providers[provider_id]
        self.save_config()