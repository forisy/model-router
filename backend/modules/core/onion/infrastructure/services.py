"""洋葱架构 - 外部服务实现

将现有的外部服务代码迁移到Infrastructure层
"""

import json
import logging
import os
import time
import threading
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

# 导入接口定义
from ..interfaces import (
    ProviderConfigService, ModelSyncService, CacheService, 
    NotificationService, MetricsService
)
from ..domain import ModelEntity, ProviderId, ModelId

from modules.utils.global_logger import get_logger

logger = get_logger('core.infrastructure.services')

# ============= 配置服务实现 =============

class FileProviderConfigService(ProviderConfigService):
    """基于文件的提供商配置服务"""
    
    def __init__(self, config_dir: str = "config"):
        self.config_dir = config_dir
        self.config_cache = {}
        self._ensure_config_dir()
        logger.info(f"文件配置服务初始化完成: {config_dir}")
    
    def _ensure_config_dir(self):
        """确保配置目录存在"""
        if not os.path.exists(self.config_dir):
            os.makedirs(self.config_dir)
    
    def _get_config_path(self, config_name: str) -> str:
        """获取配置文件路径"""
        return os.path.join(self.config_dir, f"{config_name}.json")
    
    def load_config(self, config_name: str) -> Dict[str, Any]:
        """加载配置"""
        config_path = self._get_config_path(config_name)
        
        try:
            if os.path.exists(config_path):
                with open(config_path, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                    self.config_cache[config_name] = config
                    logger.info(f"配置加载成功: {config_name}")
                    return config
            else:
                logger.warning(f"配置文件不存在: {config_path}")
                return {}
        except Exception as e:
            logger.error(f"加载配置失败 {config_name}: {str(e)}")
            return self.config_cache.get(config_name, {})
    
    def save_config(self, config_name: str, config: Dict[str, Any]) -> bool:
        """保存配置"""
        config_path = self._get_config_path(config_name)
        
        try:
            with open(config_path, 'w', encoding='utf-8') as f:
                json.dump(config, f, indent=2, ensure_ascii=False)
            
            self.config_cache[config_name] = config
            logger.info(f"配置保存成功: {config_name}")
            return True
        except Exception as e:
            logger.error(f"保存配置失败 {config_name}: {str(e)}")
            return False
    
    def get_providers(self) -> List[Dict[str, Any]]:
        """获取所有提供商配置"""
        endpoints_config = self.load_config('endpoints')
        providers = []
        
        for provider_id, provider_config in endpoints_config.items():
            if isinstance(provider_config, dict):
                provider_info = {
                    'id': provider_id,
                    'name': provider_config.get('name', provider_id),
                    'base_url': provider_config.get('base_url', ''),
                    'api_key': provider_config.get('api_key', ''),
                    'enabled': provider_config.get('enabled', True),
                    'models': provider_config.get('models', [])
                }
                providers.append(provider_info)
        
        return providers
    
    def get_provider(self, provider_id: str) -> Optional[Dict[str, Any]]:
        """获取指定提供商配置"""
        endpoints_config = self.load_config('endpoints')
        provider_config = endpoints_config.get(provider_id)
        
        if provider_config and isinstance(provider_config, dict):
            return {
                'id': provider_id,
                'name': provider_config.get('name', provider_id),
                'base_url': provider_config.get('base_url', ''),
                'api_key': provider_config.get('api_key', ''),
                'enabled': provider_config.get('enabled', True),
                'models': provider_config.get('models', [])
            }
        
        return None
    
    def add_provider(self, provider_config: Dict[str, Any]) -> bool:
        """添加提供商配置"""
        provider_id = provider_config.get('id')
        if not provider_id:
            logger.error("提供商ID不能为空")
            return False
        
        endpoints_config = self.load_config('endpoints')
        endpoints_config[provider_id] = {
            'name': provider_config.get('name', provider_id),
            'base_url': provider_config.get('base_url', ''),
            'api_key': provider_config.get('api_key', ''),
            'enabled': provider_config.get('enabled', True),
            'models': provider_config.get('models', [])
        }
        
        return self.save_config('endpoints', endpoints_config)
    
    def update_provider(self, provider_id: str, provider_config: Dict[str, Any]) -> bool:
        """更新提供商配置"""
        endpoints_config = self.load_config('endpoints')
        
        if provider_id not in endpoints_config:
            logger.error(f"提供商不存在: {provider_id}")
            return False
        
        # 更新配置
        current_config = endpoints_config[provider_id]
        if isinstance(current_config, dict):
            current_config.update({
                'name': provider_config.get('name', current_config.get('name', provider_id)),
                'base_url': provider_config.get('base_url', current_config.get('base_url', '')),
                'api_key': provider_config.get('api_key', current_config.get('api_key', '')),
                'enabled': provider_config.get('enabled', current_config.get('enabled', True)),
                'models': provider_config.get('models', current_config.get('models', []))
            })
        
        return self.save_config('endpoints', endpoints_config)
    
    def delete_provider(self, provider_id: str) -> bool:
        """删除提供商配置"""
        endpoints_config = self.load_config('endpoints')
        
        if provider_id in endpoints_config:
            del endpoints_config[provider_id]
            return self.save_config('endpoints', endpoints_config)
        
        logger.warning(f"提供商不存在: {provider_id}")
        return False
    
    def reload_config(self) -> bool:
        """重新加载配置"""
        try:
            # 清空缓存
            self.config_cache.clear()
            
            # 重新加载主要配置文件
            config_files = ['endpoints', 'endpoint_styles', 'model_metrics_rules', 'model_adapter']
            for config_file in config_files:
                self.load_config(config_file)
            
            logger.info("配置重新加载成功")
            return True
        except Exception as e:
            logger.error(f"重新加载配置失败: {str(e)}")
            return False
    
    def get_all_configs(self) -> Dict[str, Dict[str, Any]]:
        """获取所有配置"""
        try:
            configs = {}
            config_files = ['endpoints', 'endpoint_styles', 'model_metrics_rules', 'model_adapter']
            
            for config_file in config_files:
                config_path = self._get_config_path(config_file)
                if os.path.exists(config_path):
                    configs[config_file] = self.load_config(config_file)
                else:
                    configs[config_file] = {}
            
            return configs
        except Exception as e:
            logger.error(f"获取所有配置失败: {str(e)}")
            return {}
    
    def validate_config(self, config_name: str, config: Dict[str, Any]) -> bool:
        """验证配置"""
        try:
            if config_name == 'endpoints':
                # 验证endpoints配置
                for provider_id, provider_config in config.items():
                    if not isinstance(provider_config, dict):
                        logger.error(f"提供商配置必须是字典类型: {provider_id}")
                        return False
                    
                    required_fields = ['base_url']
                    for field in required_fields:
                        if field not in provider_config:
                            logger.error(f"提供商配置缺少必需字段 {field}: {provider_id}")
                            return False
            
            elif config_name == 'model_adapter':
                # 验证model_adapter配置
                if not isinstance(config, dict):
                    logger.error("model_adapter配置必须是字典类型")
                    return False
            
            # 其他配置类型的验证可以在这里添加
            
            return True
        except Exception as e:
            logger.error(f"验证配置失败 {config_name}: {str(e)}")
            return False

# ============= 模型同步服务实现 =============

class HttpModelSyncService(ModelSyncService):
    """基于HTTP的模型同步服务"""
    
    def __init__(self, config_service: ProviderConfigService):
        self.config_service = config_service
        self.sync_thread = None
        self.stop_event = threading.Event()
        self.sync_interval = 3600  # 1小时同步一次
        
        # 配置HTTP会话
        self.session = requests.Session()
        retry_strategy = Retry(
            total=3,
            status_forcelist=[429, 500, 502, 503, 504],
            allowed_methods=["HEAD", "GET", "OPTIONS"]
        )
        adapter = HTTPAdapter(max_retries=retry_strategy)
        self.session.mount("http://", adapter)
        self.session.mount("https://", adapter)
        
        logger.info("HTTP模型同步服务初始化完成")
    
    def start_sync(self, interval_seconds: int = 3600) -> bool:
        """启动模型同步"""
        if self.sync_thread and self.sync_thread.is_alive():
            logger.warning("模型同步服务已在运行")
            return False
        
        self.sync_interval = interval_seconds
        self.stop_event.clear()
        self.sync_thread = threading.Thread(target=self._sync_loop, daemon=True)
        self.sync_thread.start()
        
        logger.info(f"模型同步服务启动，同步间隔: {interval_seconds}秒")
        return True
    
    def stop_sync(self) -> bool:
        """停止模型同步"""
        if not self.sync_thread or not self.sync_thread.is_alive():
            logger.warning("模型同步服务未运行")
            return False
        
        self.stop_event.set()
        self.sync_thread.join(timeout=10)
        
        logger.info("模型同步服务已停止")
        return True
    
    def is_running(self) -> bool:
        """检查同步服务是否正在运行"""
        return self.sync_thread is not None and self.sync_thread.is_alive()
    
    def sync_models(self, provider_id: Optional[str] = None) -> Dict[str, Any]:
        """同步模型"""
        result = {
            'success': True,
            'synced_providers': [],
            'failed_providers': [],
            'total_models': 0,
            'errors': []
        }
        
        try:
            providers = self.config_service.get_providers()
            
            for provider in providers:
                if provider_id and provider['id'] != provider_id:
                    continue
                
                if not provider.get('enabled', True):
                    continue
                
                try:
                    models = self._fetch_provider_models(provider)
                    if models:
                        result['synced_providers'].append(provider['id'])
                        result['total_models'] += len(models)
                        logger.info(f"同步提供商 {provider['id']} 的模型成功: {len(models)}个")
                    else:
                        result['failed_providers'].append(provider['id'])
                        logger.warning(f"同步提供商 {provider['id']} 的模型失败")
                        
                except Exception as e:
                    error_msg = f"同步提供商 {provider['id']} 失败: {str(e)}"
                    result['errors'].append(error_msg)
                    result['failed_providers'].append(provider['id'])
                    logger.error(error_msg)
            
            if result['failed_providers']:
                result['success'] = False
            
        except Exception as e:
            result['success'] = False
            result['errors'].append(f"同步过程出错: {str(e)}")
            logger.error(f"模型同步失败: {str(e)}")
        
        return result
    
    def _sync_loop(self):
        """同步循环"""
        while not self.stop_event.is_set():
            try:
                self.sync_models()
                logger.info("定时模型同步完成")
            except Exception as e:
                logger.error(f"定时模型同步失败: {str(e)}")
            
            # 等待下次同步
            self.stop_event.wait(self.sync_interval)
    
    def _fetch_provider_models(self, provider: Dict[str, Any]) -> Optional[List[Dict[str, Any]]]:
        """从提供商获取模型列表"""
        try:
            # 这里应该根据不同提供商的API来获取模型列表
            # 目前返回配置中的模型列表作为示例
            models = provider.get('models', [])
            
            # 如果提供商有API端点，可以尝试获取实时模型列表
            base_url = provider.get('base_url')
            api_key = provider.get('api_key')
            
            if base_url and api_key:
                # 尝试调用模型列表API（这里需要根据具体提供商的API格式调整）
                try:
                    headers = {'Authorization': f'Bearer {api_key}'}
                    response = self.session.get(f"{base_url}/models", headers=headers, timeout=30)
                    
                    if response.status_code == 200:
                        api_models = response.json()
                        # 处理API返回的模型数据（需要根据具体格式调整）
                        if isinstance(api_models, dict) and 'data' in api_models:
                            return api_models['data']
                        elif isinstance(api_models, list):
                            return api_models
                except Exception as e:
                    logger.warning(f"从API获取模型列表失败 {provider['id']}: {str(e)}")
            
            return models
            
        except Exception as e:
            logger.error(f"获取提供商模型失败 {provider['id']}: {str(e)}")
            return None

# ============= 缓存服务实现 =============

class InMemoryCacheService(CacheService):
    """内存缓存服务实现"""
    
    def __init__(self):
        self.cache = {}
        self.expiry_times = {}
        self._lock = threading.RLock()
        logger.info("内存缓存服务初始化完成")
    
    def get(self, key: str) -> Optional[Any]:
        """获取缓存值"""
        with self._lock:
            # 检查是否过期
            if key in self.expiry_times:
                if datetime.now() > self.expiry_times[key]:
                    self._remove_expired_key(key)
                    return None
            
            return self.cache.get(key)
    
    def set(self, key: str, value: Any, ttl_seconds: Optional[int] = None) -> bool:
        """设置缓存值"""
        with self._lock:
            try:
                self.cache[key] = value
                
                if ttl_seconds:
                    self.expiry_times[key] = datetime.now() + timedelta(seconds=ttl_seconds)
                elif key in self.expiry_times:
                    del self.expiry_times[key]
                
                return True
            except Exception as e:
                logger.error(f"设置缓存失败 {key}: {str(e)}")
                return False
    
    def delete(self, key: str) -> bool:
        """删除缓存值"""
        with self._lock:
            try:
                if key in self.cache:
                    del self.cache[key]
                if key in self.expiry_times:
                    del self.expiry_times[key]
                return True
            except Exception as e:
                logger.error(f"删除缓存失败 {key}: {str(e)}")
                return False
    
    def exists(self, key: str) -> bool:
        """检查缓存键是否存在"""
        with self._lock:
            # 检查是否过期
            if key in self.expiry_times:
                if datetime.now() > self.expiry_times[key]:
                    self._remove_expired_key(key)
                    return False
            
            return key in self.cache
    
    def clear(self) -> bool:
        """清空所有缓存"""
        with self._lock:
            try:
                self.cache.clear()
                self.expiry_times.clear()
                logger.info("缓存清空成功")
                return True
            except Exception as e:
                logger.error(f"清空缓存失败: {str(e)}")
                return False
    
    def get_stats(self) -> Dict[str, Any]:
        """获取缓存统计信息"""
        with self._lock:
            # 清理过期键
            self._cleanup_expired()
            
            return {
                'total_keys': len(self.cache),
                'keys_with_ttl': len(self.expiry_times),
                'memory_usage_estimate': sum(len(str(k)) + len(str(v)) for k, v in self.cache.items())
            }
    
    def _remove_expired_key(self, key: str):
        """移除过期的键"""
        if key in self.cache:
            del self.cache[key]
        if key in self.expiry_times:
            del self.expiry_times[key]
    
    def _cleanup_expired(self):
        """清理所有过期的键"""
        now = datetime.now()
        expired_keys = [key for key, expiry in self.expiry_times.items() if now > expiry]
        
        for key in expired_keys:
            self._remove_expired_key(key)

# ============= 通知服务实现 =============

class LogNotificationService(NotificationService):
    """基于日志的通知服务实现"""
    
    def __init__(self):
        self.notification_logger = get_logger('notifications')
        logger.info("日志通知服务初始化完成")
    
    def send_notification(self, title: str, message: str, 
                         level: str = 'info', 
                         metadata: Optional[Dict[str, Any]] = None) -> bool:
        """发送通知"""
        try:
            notification_data = {
                'title': title,
                'message': message,
                'level': level,
                'timestamp': datetime.now().isoformat(),
                'metadata': metadata or {}
            }
            
            log_message = f"[{title}] {message}"
            if metadata:
                log_message += f" | 元数据: {json.dumps(metadata, ensure_ascii=False)}"
            
            # 根据级别记录日志
            if level == 'error':
                self.notification_logger.error(log_message)
            elif level == 'warning':
                self.notification_logger.warning(log_message)
            elif level == 'debug':
                self.notification_logger.debug(log_message)
            else:
                self.notification_logger.info(log_message)
            
            return True
        except Exception as e:
            logger.error(f"发送通知失败: {str(e)}")
            return False
    
    def send_alert(self, title: str, message: str, 
                  severity: str = 'medium',
                  metadata: Optional[Dict[str, Any]] = None) -> bool:
        """发送警报"""
        alert_metadata = metadata or {}
        alert_metadata['severity'] = severity
        alert_metadata['type'] = 'alert'
        
        return self.send_notification(
            title=f"🚨 警报: {title}",
            message=message,
            level='error' if severity == 'high' else 'warning',
            metadata=alert_metadata
        )
    
    def send_system_event(self, event_type: str, message: str,
                         metadata: Optional[Dict[str, Any]] = None) -> bool:
        """发送系统事件"""
        event_metadata = metadata or {}
        event_metadata['event_type'] = event_type
        event_metadata['type'] = 'system_event'
        
        return self.send_notification(
            title=f"📋 系统事件: {event_type}",
            message=message,
            level='info',
            metadata=event_metadata
        )
    
    def send_error_notification(self, title: str, message: str, 
                               metadata: Optional[Dict[str, Any]] = None) -> bool:
        """发送错误通知"""
        error_metadata = metadata or {}
        error_metadata['type'] = 'error'
        
        return self.send_notification(
            title=f"❌ 错误: {title}",
            message=message,
            level='error',
            metadata=error_metadata
        )
    
    def send_warning_notification(self, title: str, message: str,
                                 metadata: Optional[Dict[str, Any]] = None) -> bool:
        """发送警告通知"""
        warning_metadata = metadata or {}
        warning_metadata['type'] = 'warning'
        
        return self.send_notification(
            title=f"⚠️ 警告: {title}",
            message=message,
            level='warning',
            metadata=warning_metadata
        )

# ============= 指标服务实现 =============

class DatabaseMetricsService(MetricsService):
    """基于数据库的指标服务实现"""
    
    def __init__(self, usage_repository):
        self.usage_repository = usage_repository
        self.metrics_cache = {}
        self.cache_ttl = 300  # 5分钟缓存
        self.last_cache_time = {}
        logger.info("数据库指标服务初始化完成")
    
    def record_metric(self, metric_name: str, value: float, 
                     tags: Optional[Dict[str, str]] = None,
                     timestamp: Optional[datetime] = None) -> bool:
        """记录指标"""
        try:
            # 这里可以将指标数据存储到数据库或其他存储系统
            # 目前只记录到日志
            log_data = {
                'metric': metric_name,
                'value': value,
                'tags': tags or {},
                'timestamp': (timestamp or datetime.now()).isoformat()
            }
            
            logger.info(f"指标记录: {json.dumps(log_data, ensure_ascii=False)}")
            return True
        except Exception as e:
            logger.error(f"记录指标失败 {metric_name}: {str(e)}")
            return False
    
    def get_metric(self, metric_name: str, 
                  start_time: Optional[datetime] = None,
                  end_time: Optional[datetime] = None,
                  tags: Optional[Dict[str, str]] = None) -> List[Dict[str, Any]]:
        """获取指标数据"""
        try:
            # 检查缓存
            cache_key = f"{metric_name}_{start_time}_{end_time}_{tags}"
            if self._is_cache_valid(cache_key):
                return self.metrics_cache.get(cache_key, [])
            
            # 从使用记录中获取相关指标
            if metric_name in ['usage_cost', 'token_usage', 'request_count']:
                stats = self.usage_repository.get_statistics(
                    start_date=start_time,
                    end_date=end_time
                )
                
                metrics = []
                if metric_name == 'usage_cost':
                    metrics.append({
                        'timestamp': datetime.now().isoformat(),
                        'value': stats.get('total_cost', 0),
                        'tags': tags or {}
                    })
                elif metric_name == 'token_usage':
                    metrics.append({
                        'timestamp': datetime.now().isoformat(),
                        'value': stats.get('total_tokens', 0),
                        'tags': tags or {}
                    })
                elif metric_name == 'request_count':
                    metrics.append({
                        'timestamp': datetime.now().isoformat(),
                        'value': stats.get('total_records', 0),
                        'tags': tags or {}
                    })
                
                # 缓存结果
                self.metrics_cache[cache_key] = metrics
                self.last_cache_time[cache_key] = datetime.now()
                
                return metrics
            
            return []
        except Exception as e:
            logger.error(f"获取指标失败 {metric_name}: {str(e)}")
            return []
    
    def get_aggregated_metrics(self, metric_name: str,
                             aggregation: str = 'sum',
                             start_time: Optional[datetime] = None,
                             end_time: Optional[datetime] = None,
                             tags: Optional[Dict[str, str]] = None) -> Optional[float]:
        """获取聚合指标"""
        try:
            metrics = self.get_metric(metric_name, start_time, end_time, tags)
            
            if not metrics:
                return None
            
            values = [m['value'] for m in metrics if isinstance(m.get('value'), (int, float))]
            
            if not values:
                return None
            
            if aggregation == 'sum':
                return sum(values)
            elif aggregation == 'avg':
                return sum(values) / len(values)
            elif aggregation == 'max':
                return max(values)
            elif aggregation == 'min':
                return min(values)
            elif aggregation == 'count':
                return len(values)
            else:
                logger.warning(f"不支持的聚合类型: {aggregation}")
                return None
                
        except Exception as e:
            logger.error(f"获取聚合指标失败 {metric_name}: {str(e)}")
            return None
    
    def get_metrics(self, metric_names: List[str],
                   start_time: Optional[datetime] = None,
                   end_time: Optional[datetime] = None,
                   tags: Optional[Dict[str, str]] = None) -> Dict[str, List[Dict[str, Any]]]:
        """获取多个指标数据"""
        try:
            result = {}
            for metric_name in metric_names:
                result[metric_name] = self.get_metric(metric_name, start_time, end_time, tags)
            return result
        except Exception as e:
            logger.error(f"获取多个指标失败: {str(e)}")
            return {}
    
    def increment_counter(self, counter_name: str, value: float = 1.0,
                         tags: Optional[Dict[str, str]] = None) -> bool:
        """增加计数器"""
        try:
            return self.record_metric(f"counter.{counter_name}", value, tags)
        except Exception as e:
            logger.error(f"增加计数器失败 {counter_name}: {str(e)}")
            return False
    
    def record_histogram(self, histogram_name: str, value: float,
                        tags: Optional[Dict[str, str]] = None) -> bool:
        """记录直方图数据"""
        try:
            return self.record_metric(f"histogram.{histogram_name}", value, tags)
        except Exception as e:
            logger.error(f"记录直方图失败 {histogram_name}: {str(e)}")
            return False
    
    def delete_metrics(self, metric_name: str,
                      start_time: Optional[datetime] = None,
                      end_time: Optional[datetime] = None,
                      tags: Optional[Dict[str, str]] = None) -> bool:
        """删除指标数据"""
        try:
            # 清理相关缓存
            cache_keys_to_remove = []
            for cache_key in self.metrics_cache.keys():
                if cache_key.startswith(metric_name):
                    cache_keys_to_remove.append(cache_key)
            
            for cache_key in cache_keys_to_remove:
                del self.metrics_cache[cache_key]
                if cache_key in self.last_cache_time:
                    del self.last_cache_time[cache_key]
            
            logger.info(f"指标数据删除成功: {metric_name}")
            return True
        except Exception as e:
            logger.error(f"删除指标数据失败 {metric_name}: {str(e)}")
            return False
    
    def _is_cache_valid(self, cache_key: str) -> bool:
        """检查缓存是否有效"""
        if cache_key not in self.last_cache_time:
            return False
        
        cache_time = self.last_cache_time[cache_key]
        return (datetime.now() - cache_time).total_seconds() < self.cache_ttl