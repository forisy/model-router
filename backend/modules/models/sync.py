import json
import requests

import time
import threading
from pathlib import Path
import json
import os
from .manager import ModelManager, ModelConfigDB
from modules.utils.env import resolve_env
from modules.utils.path_manager import path_manager
from .model_metrics import ModelMetricsManager
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from modules.utils.performance_monitor import PerformanceMonitor

# 获取日志记录器
from modules.utils.global_logger import get_logger

logger = get_logger('models.sync')

class ModelSyncService:
    """
    模型同步服务：定时从提供商获取模型列表并同步到配置文件
    """
    
    def __init__(self, model_manager, sync_interval=3600):
        self.model_manager = model_manager
        self.sync_interval_seconds = sync_interval
        self.running = False
        self._stop_event = threading.Event()
        self._sync_thread = None
        # 初始化模型指标管理器
        self.metrics_manager = ModelMetricsManager(model_manager.engine)
        logger.info(f"模型同步服务初始化，同步间隔：{sync_interval}秒")
    
    def start(self):
        """
        启动同步服务
        """
        if self.running:
            logger.warning("同步服务已在运行中")
            return
        
        # 检查是否已经初始化同步过
        if self._is_initialized():
            logger.info("检测到已初始化同步，将执行定时同步")
        else:
            logger.info("检测到未初始化同步，将执行初始化同步")
            # 执行初始化同步
            try:
                self.sync_models(initial_sync=True)
                # 标记已初始化同步
                self._mark_initialized()
                logger.info("初始化同步完成")
            except Exception as e:
                logger.error(f"初始化同步失败: {e}")
                # 即使初始化同步失败，也要启动定时同步服务
        
        # 启动定时同步
        self.running = True
        self.sync_thread = threading.Thread(target=self._sync_loop, daemon=True)
        self.sync_thread.start()
        
        logger.info("模型同步服务已启动")
    
    def stop(self):
        """
        停止同步服务
        """
        if not self.running:
            logger.warning("同步服务未在运行")
            return
        
        self.running = False
        if self.sync_thread:
            self.sync_thread.join(timeout=5)
        logger.info("模型同步服务已停止")
    
    def _sync_loop(self):
        # 等待一个同步间隔时间后再执行第一次同步，避免启动时立即执行
        if self._stop_event.wait(self.sync_interval_seconds):
            return
            
        while not self._stop_event.is_set():
            try:
                self.sync_models()
            except Exception as e:
                logger.error(f"模型列表同步失败: {e}")
            if self._stop_event.wait(self.sync_interval_seconds):
                break
    
    @PerformanceMonitor.monitor_function
    def sync_models(self, initial_sync=False, provider_ids=None):
        """
        同步模型列表
        
        :param initial_sync: 是否为初始化同步
        :param provider_ids: 指定要同步的提供商ID列表，如果为None则同步所有启用的提供商
        """
        sync_type = "初始化同步" if initial_sync else "定时同步"
        logger.info(f"开始{sync_type}")
        
        try:
            # 1. 加载当前配置 (仅提供商配置)
            # model_manager.reload() 已经在 sync_models 结束时调用，所以这里直接使用 model_manager 中的 providers
            providers = self.model_manager.providers
            
            # 如果指定了提供商ID，则只使用这些提供商
            if provider_ids is not None:
                providers = {p_id: p_config for p_id, p_config in providers.items() if p_id in provider_ids}
                logger.info(f"同步指定提供商: {', '.join(provider_ids)}")
            else:
                # 过滤掉未启用的提供商
                enabled_providers = {
                    p_id: p_config for p_id, p_config in providers.items() if p_config.get("enabled", True)
                }
                logger.info(f"同步模型时，发现 {len(enabled_providers)} 个提供商处于启用状态")
                providers = enabled_providers
            
            # 从数据库获取当前所有模型（包括禁用的），用于合并
            current_model_map = {model["id"]: model for model in self.model_manager.get_models_info(include_disabled=True).get("data", [])}
            
            # 2. 从各提供商获取模型列表
            new_models = []
            failed_providers = []
            for provider_name, provider_config in providers.items():
                # 检查是否配置了模型列表URL
                endpoints = provider_config.get("endpoints", {})
                models_url = endpoints.get("list_models", provider_config.get("models_url"))
                
                if not models_url:
                    logger.warning(f"提供商 {provider_name} 未配置模型列表URL，跳过")
                    continue
                
                try:
                    provider_models = self._fetch_provider_models(provider_name, provider_config)
                    new_models.extend(provider_models)
                    logger.info(f"从提供商 {provider_name} 获取到 {len(provider_models)} 个模型")
                except Exception as e:
                    logger.error(f"从提供商 {provider_name} 获取模型列表失败: {str(e)}")
                    failed_providers.append(provider_name)
            
            # 3. 合并模型列表并保存到数据库
            # 首先，收集所有当前同步到的模型ID
            synced_model_ids = set()
            
            for model in new_models:
                model_id = model["id"]
                
                # 如果模型已存在于数据库中，保留原有配置，只更新id/name/provider字段
                if model_id in current_model_map:
                    existing_model = current_model_map[model_id]
                    # 保留原有配置中的其他字段，并用新数据更新 id, name, provider字段
                    # 注意：这里需要确保新模型数据中的 id, name, provider 覆盖旧数据
                    # 同时保留旧数据中不存在于新数据中的字段
                    updated_model = {**existing_model, **model}
                    model = updated_model
                
                self.model_manager.add_model_to_db(model) # 保存或更新模型到数据库
                synced_model_ids.add(model_id)
            
            # 将不再同步到的模型标记为禁用
            # 注意：当只同步特定提供商时，我们不应对其他提供商的模型做禁用处理
            if provider_ids is None:  # 只有在同步所有提供商时才处理禁用
                try:
                    # 获取所有提供商的ID（包括已禁用的）
                    all_provider_ids = set(self.model_manager.raw_providers.keys())
                    # 获取启用的提供商ID
                    enabled_provider_ids = set(providers.keys())
                    # 计算已禁用的提供商ID
                    disabled_provider_ids = all_provider_ids - enabled_provider_ids
                    
                    for model_id in current_model_map.keys():
                        # 查找数据库中的模型记录
                        db_model = self.model_manager.model_repository.find_by_id(model_id)
                        if not db_model:
                            continue
                            
                        # 如果模型不再同步到，或者属于已禁用的提供商，则标记为禁用
                        should_disable = False
                        
                        # 检查是否不再同步到
                        if model_id not in synced_model_ids and db_model.enabled:
                            logger.info(f"模型 {model_id} 不再由任何提供商提供，将其标记为禁用")
                            should_disable = True
                        
                        # 检查是否属于已禁用的提供商
                        model_data = json.loads(db_model.config_json)
                        model_provider = model_data.get("provider")
                        if model_provider in disabled_provider_ids and db_model.enabled:
                            logger.info(f"模型 {model_id} 属于已禁用的提供商 {model_provider}，将其标记为禁用")
                            should_disable = True
                        
                        if should_disable:
                            # 更新模型实体的 synced 状态
                            db_model.synced = False
                            self.model_manager.model_repository.update(db_model)
                            
                except Exception as e:
                    logger.error(f"更新模型启用状态失败: {str(e)}")
            
            logger.info(f"{sync_type}完成，共 {len(synced_model_ids)} 个模型在数据库中")
            
            # 记录同步结果
            if failed_providers:
                logger.warning(f"以下提供商同步失败: {', '.join(failed_providers)}")
            
            # 只有在同步成功时才重新加载配置，确保获取最新的提供商信息和模型信息
            # 如果是同步特定提供商，只需要重新构建该提供商的扁平化模型配置
            if provider_ids is None:
                # 同步所有提供商，重新构建所有扁平化模型配置
                self.model_manager.reload(rebuild_flattened=True)
            else:
                # 同步特定提供商，只重新构建该提供商的扁平化模型配置
                self.model_manager.reload(rebuild_flattened=True, provider_ids=provider_ids)
                
            # 清除模型配置缓存，确保使用最新的配置
            self.model_manager.invalidate_model_config_cache()
            
            # 返回同步结果
            return {
                "synced_models": len(synced_model_ids),
                "failed_providers": failed_providers,
                "message": f"{sync_type}完成"
            }
        except Exception as e:
            logger.error(f"{sync_type}失败: {str(e)}")
            # 不重新加载配置，因为同步失败了
            raise
    
    def _fetch_provider_models(self, provider_name, provider_config):
        """
        从提供商获取模型列表
        
        :param provider_name: 提供商名称
        :param provider_config: 提供商配置
        :return: 模型列表
        """
        # 从endpoints中获取models_url，如果endpoints中没有则使用旧的models_url字段
        endpoints = provider_config.get("endpoints", {})
        models_url = endpoints.get("list_models", provider_config.get("models_url"))
        
        # 如果没有配置models_url，记录警告并跳过
        if not models_url:
            logger.warning(f"提供商 {provider_name} 未配置模型列表URL，跳过")
            return []
            
        if not models_url.startswith('http'):
            models_url = provider_config.get('api_base').rstrip('/') + '/' + models_url.lstrip('/')
            logger.info(f"提供商 {provider_name} 模型列表URL: {models_url}")

        auth_config = provider_config.get("authentication")
        
        headers = {}
        params = {}
        
        if auth_config:
            auth_type = auth_config.get("type")
            if auth_type == "bearer":
                token = resolve_env(auth_config.get("token", ""))
                
                # 如果配置文件中的token为空，尝试从数据库获取
                if not token:
                    logger.info(f"提供商 {provider_name} 配置文件中的认证令牌为空，尝试从数据库获取")
                    # 从数据库获取API密钥
                    session = self.model_manager.Session()
                    try:
                        from modules.models.manager import ApiKeyDB
                        db_keys = session.query(ApiKeyDB).filter_by(
                            provider_id=provider_name, 
                            enabled=True
                        ).all()
                        
                        if db_keys:
                            # 随机选择一个启用的密钥
                            import random
                            selected_key = random.choice(db_keys)
                            token = selected_key.api_key
                            logger.info(f"从数据库为提供商 {provider_name} 选择了 API 密钥: {token[:8]}...")
                        else:
                            logger.warning(f"提供商 {provider_name} 在数据库中也没有可用的认证令牌，跳过")
                            return []
                    finally:
                        session.close()
                
                if not token:
                    logger.warning(f"提供商 {provider_name} 的认证令牌为空，跳过")
                    return []
                header_name = auth_config.get("header", "Authorization")
                headers[header_name] = f"Bearer {token}"
                logger.debug(f"提供商 {provider_name} 使用 Bearer 认证，令牌长度: {len(token)}")
            elif auth_type == "apikey":
                key = resolve_env(auth_config.get("key", ""))
                
                # 如果配置文件中的key为空，尝试从数据库获取
                if not key:
                    logger.info(f"提供商 {provider_name} 配置文件中的 API Key 为空，尝试从数据库获取")
                    # 从数据库获取API密钥
                    session = self.model_manager.Session()
                    try:
                        from modules.models.manager import ApiKeyDB
                        db_keys = session.query(ApiKeyDB).filter_by(
                            provider_id=provider_name, 
                            enabled=True
                        ).all()
                        
                        if db_keys:
                            # 随机选择一个启用的密钥
                            import random
                            selected_key = random.choice(db_keys)
                            key = selected_key.api_key
                            logger.info(f"从数据库为提供商 {provider_name} 选择了 API 密钥: {key[:8]}...")
                        else:
                            logger.warning(f"提供商 {provider_name} 在数据库中也没有可用的 API Key，跳过")
                            return []
                    finally:
                        session.close()
                
                if not key:
                    logger.warning(f"提供商 {provider_name} 的 API Key 为空，跳过")
                    return []
                header_name = auth_config.get("header", "X-API-Key")
                headers[header_name] = key
                logger.debug(f"提供商 {provider_name} 使用 API Key 认证，Key 长度: {len(key)}")
            elif auth_type == "query_key":
                key = resolve_env(auth_config.get("key", ""))
                
                # 如果配置文件中的key为空，尝试从数据库获取
                if not key:
                    logger.info(f"提供商 {provider_name} 配置文件中的查询参数 Key 为空，尝试从数据库获取")
                    # 从数据库获取API密钥
                    session = self.model_manager.Session()
                    try:
                        from modules.models.manager import ApiKeyDB
                        db_keys = session.query(ApiKeyDB).filter_by(
                            provider_id=provider_name, 
                            enabled=True
                        ).all()
                        
                        if db_keys:
                            # 随机选择一个启用的密钥
                            import random
                            selected_key = random.choice(db_keys)
                            key = selected_key.api_key
                            logger.info(f"从数据库为提供商 {provider_name} 选择了查询参数 Key: {key[:8]}...")
                        else:
                            logger.warning(f"提供商 {provider_name} 在数据库中也没有可用的查询参数 Key，跳过")
                            return []
                    finally:
                        session.close()
                
                if not key:
                    logger.warning(f"提供商 {provider_name} 的查询参数 Key 为空，跳过")
                    return []
                query_param = auth_config.get("query_param", "key")
                params[query_param] = key
                logger.debug(f"提供商 {provider_name} 使用查询参数认证，参数名: {query_param}")
            else:
                logger.warning(f"提供商 {provider_name} 未配置有效认证方式: {auth_type}，跳过")
                return []
        else:
            logger.warning(f"提供商 {provider_name} 未配置认证信息，跳过")
            return []
        
        logger.info(f"请求提供商 {provider_name} 的模型列表: {models_url}")
        logger.debug(f"请求头: {headers}")
        logger.debug(f"查询参数: {params}")
        
        # 创建带重试策略的会话
        session = requests.Session()
        retry_strategy = Retry(
            total=3,
            status_forcelist=[429, 500, 502, 503, 504],
            allowed_methods=["HEAD", "GET", "OPTIONS"],
            backoff_factor=1
        )
        adapter = HTTPAdapter(max_retries=retry_strategy)
        session.mount("http://", adapter)
        session.mount("https://", adapter)
        
        try:
            response = session.get(models_url, headers=headers, params=params, timeout=(10, 30))
            logger.debug(f"提供商 {provider_name} 响应状态码: {response.status_code}")
            # 不要立即抛出异常，先记录响应内容
            if response.status_code != 200:
                logger.error(f"提供商 {provider_name} 返回错误状态码: {response.status_code}, 响应内容: {response.text}")
                response.raise_for_status()
        except requests.exceptions.RequestException as e:
            logger.error(f"请求提供商 {provider_name} 失败: {str(e)}")
            raise
        
        try:
            data = response.json()
        except ValueError as e:
            logger.error(f"提供商 {provider_name} 返回的响应不是有效的 JSON: {response.text}")
            raise
        
        models_data = data.get("data", [])
        if not models_data:
            logger.warning(f"提供商 {provider_name} 返回的模型列表为空")
        
        # 提取需要的字段并添加provider信息
        models = []
        for model_data in models_data:
            model = {
                "id": f"{provider_name}/{model_data.get('id')}",
                "provider": provider_name
            }
            
            # 如果有name字段，也保留
            if "name" in model_data:
                model["name"] = model_data["name"]
            
            # 推断模型指标
            inferred_metrics = self.metrics_manager.infer_model_metrics(
                model["id"], 
                model_data.get('id', ''), 
                provider_name
            )
            model.update(inferred_metrics)
            
            models.append(model)
        
        return models
    
    def _is_initialized(self):
        """
        检查是否已经初始化同步过
        """
        return os.path.exists(path_manager.sync_flag_file)
    
    def _mark_initialized(self):
        """
        标记已初始化同步
        """
        try:
            with open(path_manager.sync_flag_file, 'w') as f:
                f.write("sync initialized")
            logger.info("已标记初始化同步完成")
        except Exception as e:
            logger.error(f"标记初始化同步失败: {e}")
    
    def _load_config(self):
        """
        加载配置文件 (仅提供商配置)
        """
        p = Path(self.model_manager.config_path)
        if not p.exists():
            raise FileNotFoundError(f"Config file not found: {self.model_manager.config_path}")
        
        with p.open("r", encoding="utf-8") as f:
            config = json.load(f)
        
        # 只返回providers部分，models部分由数据库管理
        return {"providers": config.get("providers", {})}
    
    def _save_config(self, config):
        """
        保存配置文件 (仅提供商配置)
        """
        p = Path(self.model_manager.config_path)
        
        # 备份原配置文件
        backup_path = f"{self.model_manager.config_path}.bak"
        if p.exists():
            with p.open("r", encoding="utf-8") as f_src:
                with open(backup_path, "w", encoding="utf-8") as f_dst:
                    f_dst.write(f_src.read())
            logger.info(f"已备份原配置文件到 {backup_path}")
        
        # 保存新配置文件 (只保存providers)
        with p.open("w", encoding="utf-8") as f:
            json.dump({"providers": config.get("providers", {})}, f, ensure_ascii=False, indent=2)
        
        logger.info(f"提供商配置已保存到 {self.model_manager.config_path}")