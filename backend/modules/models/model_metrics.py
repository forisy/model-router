import re
import json

import time
from typing import Dict, List, Any, Optional
from sqlalchemy import Column, String, Text
from sqlalchemy.ext.declarative import declarative_base
from modules.utils.path_manager import path_manager
from modules.core.onion.interfaces import ModelMetricsRepository
from modules.core.onion.domain import ModelMetricsEntity

from modules.utils.global_logger import get_logger

logger = get_logger('models.model_metrics')

Base = declarative_base()

class ModelMetricsDB(Base):
    __tablename__ = 'model_metrics'
    model_id = Column(String, primary_key=True)
    capabilities = Column(Text, nullable=True)  # JSON格式存储
    performance = Column(Text, nullable=True)   # JSON格式存储
    quality = Column(Text, nullable=True)       # JSON格式存储
    cost = Column(Text, nullable=True)          # JSON格式存储
    special_features = Column(Text, nullable=True)  # JSON格式存储
    
    def __repr__(self):
        return f"<ModelMetricsDB(model_id='{self.model_id}')>"

class ModelMetricsManager:
    def __init__(self, model_metrics_repository: ModelMetricsRepository):
        self.model_metrics_repository = model_metrics_repository
        self.metrics_rules = self._load_metrics_rules()
        self._metrics_cache = {}  # 添加缓存
        self._cache_ttl = 60  # 缓存有效期60秒
        logger.info("ModelMetricsManager initialized")
    
    def _load_metrics_rules(self) -> Dict[str, Any]:
        """加载指标推断规则"""
        try:
            from modules.utils.config_manager import load_model_metrics_rules_config
            rules = load_model_metrics_rules_config()
            logger.info(f"Loaded metrics rules from {path_manager.model_metrics_rules}")
            return rules
        except Exception as e:
            logger.warning(f"Failed to load metrics rules: {e}")
            return {}
    
    def infer_model_metrics(self, model_id: str, model_name: str, provider_name: str) -> Dict[str, Any]:
        """
        推断模型指标
        
        :param model_id: 模型ID
        :param model_name: 模型名称
        :param provider_name: 提供商名称
        :return: 推断的模型指标字典
        """
        # 转换为小写以便处理
        name_lower = model_name.lower()
        
        # 获取提供商特定规则
        provider_rules = self.metrics_rules.get(provider_name, {})
        general_rules = self.metrics_rules.get('general', {})
        
        # 基础能力推断
        capabilities = self._infer_capabilities(name_lower, provider_rules, general_rules)
        
        # 性能指标推断
        performance = self._infer_performance(name_lower, capabilities, provider_rules, general_rules)
        
        # 特殊功能推断
        special_features = self._infer_special_features(name_lower, provider_rules, general_rules)
        capabilities['special_features'] = special_features
        
        # 根据提供商的特殊规则调整
        self._apply_provider_specific_rules(capabilities, performance, provider_name, name_lower)
        
        # 去重特殊功能
        capabilities['special_features'] = list(set(capabilities['special_features']))
        
        return {
            'capabilities': capabilities,
            'performance': performance
        }
    
    def _infer_capabilities(self, name_lower: str, provider_rules: Dict, general_rules: Dict) -> Dict[str, Any]:
        """推断模型基础能力"""
        capabilities = {}
        
        # 模型类型推断
        model_types = general_rules.get('model_types', {})
        model_type = 'text-generation'  # 默认类型
        input_modalities = ['text']
        output_modalities = ['text']
        
        for type_key, type_info in model_types.items():
            keywords = type_info.get('keywords', [])
            if any(keyword in name_lower for keyword in keywords):
                model_type = type_info.get('type', model_type)
                input_modalities = type_info.get('input_modalities', input_modalities)
                output_modalities = type_info.get('output_modalities', output_modalities)
                break
        
        capabilities['model_type'] = model_type
        capabilities['input_modalities'] = input_modalities
        capabilities['output_modalities'] = output_modalities
        
        # 模型大小推断
        model_sizes = general_rules.get('model_sizes', {})
        model_size = 'unknown'
        
        # 尝试从名称中提取参数量信息
        param_match = re.search(r'(\d+)[bB]', name_lower)
        if param_match:
            param_count = int(param_match.group(1))
            if param_count < 10:
                model_size = 'small'
            elif param_count < 50:
                model_size = 'medium'
            else:
                model_size = 'large'
        else:
            # 基于关键词判断
            for size_key, size_info in model_sizes.items():
                keywords = size_info.get('keywords', [])
                if any(keyword in name_lower for keyword in keywords):
                    model_size = size_key
                    break
        
        capabilities['model_size'] = model_size
        
        return capabilities
    
    def _infer_performance(self, name_lower: str, capabilities: Dict, provider_rules: Dict, general_rules: Dict) -> Dict[str, Any]:
        """推断模型性能指标"""
        performance = {}
        
        model_size = capabilities.get('model_size', 'unknown')
        model_sizes = general_rules.get('model_sizes', {})
        size_info = model_sizes.get(model_size, {})
        
        performance['speed'] = size_info.get('speed', 'unknown')
        performance['cost'] = size_info.get('cost', 'unknown')
        
        return performance
    
    def _infer_special_features(self, name_lower: str, provider_rules: Dict, general_rules: Dict) -> List[str]:
        """推断模型特殊功能"""
        special_features = []
        
        # 通用特殊功能规则
        features = general_rules.get('special_features', {})
        for feature, feature_info in features.items():
            keywords = feature_info.get('keywords', [])
            if any(keyword in name_lower for keyword in keywords):
                special_features.append(feature)
        
        return special_features
    
    def _apply_provider_specific_rules(self, capabilities: Dict, performance: Dict, provider_name: str, name_lower: str):
        """应用提供商特定规则"""
        # OpenAI的GPT模型通常支持函数调用和流式响应
        if provider_name == 'openai':
            if capabilities['model_type'] == 'text-generation':
                if 'gpt' in name_lower:
                    capabilities['special_features'].extend(['function_calling', 'streaming'])
        
        # 其他提供商的特殊规则可以在这里添加
    
    def save_model_metrics(self, model_id: str, metrics_data: Dict[str, Any]):
        """
        保存模型指标到数据库
        
        :param model_id: 模型ID
        :param metrics_data: 指标数据字典
        """
        try:
            # 创建ModelMetricsEntity
            model_metrics = ModelMetricsEntity(
                model_id=model_id,
                capabilities=json.dumps(metrics_data.get('capabilities', {}), ensure_ascii=False),
                performance=json.dumps(metrics_data.get('performance', {}), ensure_ascii=False),
                quality=json.dumps(metrics_data.get('quality', {}), ensure_ascii=False),
                cost=json.dumps(metrics_data.get('cost', {}), ensure_ascii=False),
                special_features=json.dumps(metrics_data.get('special_features', []), ensure_ascii=False)
            )
            
            # 使用Repository保存
            self.model_metrics_repository.save(model_metrics)
            logger.info(f"Saved metrics for model {model_id}")
            
            # 更新缓存
            self._metrics_cache[model_id] = {
                'data': metrics_data,
                'timestamp': time.time()
            }
            
        except Exception as e:
            logger.error(f"Failed to save metrics for model {model_id}: {e}")
            raise
    
    def _is_cache_valid(self, model_id: str) -> bool:
        """检查缓存是否有效"""
        if model_id not in self._metrics_cache:
            return False
        cached_time = self._metrics_cache[model_id].get('timestamp', 0)
        return (time.time() - cached_time) < self._cache_ttl
    
    def get_model_metrics(self, model_id: str) -> Optional[Dict[str, Any]]:
        """
        获取模型指标数据
        
        :param model_id: 模型ID
        :return: 指标数据字典或None
        """
        # 检查缓存
        if self._is_cache_valid(model_id):
            logger.debug(f"从缓存获取模型 {model_id} 的指标数据")
            return self._metrics_cache[model_id]['data']
            
        try:
            # 使用Repository查找
            model_metrics = self.model_metrics_repository.find_by_model_id(model_id)
            if not model_metrics:
                return None
            
            metrics = {}
            if model_metrics.capabilities:
                metrics['capabilities'] = json.loads(model_metrics.capabilities)
            if model_metrics.performance:
                metrics['performance'] = json.loads(model_metrics.performance)
            if model_metrics.quality:
                metrics['quality'] = json.loads(model_metrics.quality)
            if model_metrics.cost:
                metrics['cost'] = json.loads(model_metrics.cost)
            if model_metrics.special_features:
                metrics['special_features'] = json.loads(model_metrics.special_features)
            
            # 缓存结果
            self._metrics_cache[model_id] = {
                'data': metrics,
                'timestamp': time.time()
            }
            
            return metrics
        except Exception as e:
            logger.error(f"获取模型 {model_id} 的指标数据失败: {str(e)}")
            return None
    
    def update_model_metrics(self, model_id: str, metrics_data: Dict[str, Any]) -> bool:
        """
        更新模型指标数据
        
        :param model_id: 模型ID
        :param metrics_data: 指标数据
        :return: 是否成功更新
        """
        try:
            # 先获取现有的指标
            existing_metrics = self.model_metrics_repository.find_by_model_id(model_id)
            if not existing_metrics:
                logger.warning(f"模型 {model_id} 的指标记录不存在，无法更新")
                return False
            
            # 创建更新后的ModelMetricsEntity
            updated_metrics = ModelMetricsEntity(
                model_id=model_id,
                capabilities=json.dumps(metrics_data.get('capabilities', json.loads(existing_metrics.capabilities or '{}')), ensure_ascii=False),
                performance=json.dumps(metrics_data.get('performance', json.loads(existing_metrics.performance or '{}')), ensure_ascii=False),
                quality=json.dumps(metrics_data.get('quality', json.loads(existing_metrics.quality or '{}')), ensure_ascii=False),
                cost=json.dumps(metrics_data.get('cost', json.loads(existing_metrics.cost or '{}')), ensure_ascii=False),
                special_features=json.dumps(metrics_data.get('special_features', json.loads(existing_metrics.special_features or '[]')), ensure_ascii=False)
            )
            
            # 使用Repository更新
            self.model_metrics_repository.update(updated_metrics)
            
            # 清除缓存
            if model_id in self._metrics_cache:
                del self._metrics_cache[model_id]
            
            logger.info(f"模型 {model_id} 的指标数据已更新")
            return True
            
        except Exception as e:
            logger.error(f"更新模型 {model_id} 的指标数据失败: {str(e)}")
            return False