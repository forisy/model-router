import json
from .global_logger import get_logger
import os
from typing import Dict, Any, Optional
from modules.utils.path_manager import path_manager

logger = get_logger('utils.config_manager')

class ConfigManager:
    """配置管理器"""
    
    @staticmethod
    def load_json_config(config_path: str, default_config: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        加载JSON配置文件
        
        :param config_path: 配置文件路径
        :param default_config: 默认配置
        :return: 配置字典
        """
        try:
            if os.path.exists(config_path):
                with open(config_path, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                logger.info(f"成功加载配置文件: {config_path}")
                return config
            else:
                logger.warning(f"配置文件不存在: {config_path}，使用默认配置")
                return default_config or {}
        except json.JSONDecodeError as e:
            logger.error(f"配置文件JSON解析错误: {config_path}, 错误: {str(e)}")
            return default_config or {}
        except Exception as e:
            logger.error(f"加载配置文件失败: {config_path}, 错误: {str(e)}")
            return default_config or {}
    
    @staticmethod
    def save_json_config(config_path: str, config_data: Dict[str, Any]) -> bool:
        """
        保存JSON配置文件
        
        :param config_path: 配置文件路径
        :param config_data: 配置数据
        :return: 是否保存成功
        """
        try:
            # 确保目录存在
            config_dir = os.path.dirname(config_path)
            if not os.path.exists(config_dir):
                os.makedirs(config_dir, exist_ok=True)
                
            with open(config_path, 'w', encoding='utf-8') as f:
                json.dump(config_data, f, ensure_ascii=False, indent=2)
            logger.info(f"配置文件保存成功: {config_path}")
            return True
        except Exception as e:
            logger.error(f"保存配置文件失败: {config_path}, 错误: {str(e)}")
            return False
    
    @staticmethod
    def validate_config_structure(config: Dict[str, Any], required_keys: list) -> bool:
        """
        验证配置结构
        
        :param config: 配置字典
        :param required_keys: 必需的键列表
        :return: 是否验证通过
        """
        for key in required_keys:
            if key not in config:
                logger.error(f"配置缺少必需键: {key}")
                return False
        return True

# 预定义的配置加载函数
def load_endpoints_config() -> Dict[str, Any]:
    """加载端点配置"""
    default_config = {
        "capabilities": {}
    }
    return ConfigManager.load_json_config(path_manager.endpoints_config, default_config)

def load_endpoint_styles_config() -> Dict[str, Any]:
    """加载端点风格配置"""
    default_config = {
        "endpoint_styles": {}
    }
    return ConfigManager.load_json_config(path_manager.endpoint_styles_config, default_config)

def load_model_metrics_rules_config() -> Dict[str, Any]:
    """加载模型指标规则配置"""
    default_config = {
        "general": {},
        "openai": {},
        "anthropic": {}
    }
    return ConfigManager.load_json_config(path_manager.model_metrics_rules, default_config)

def load_model_adapter_config() -> Dict[str, Any]:
    """加载模型适配器配置"""
    default_config = {
        "retry": {
            "no_retry_keywords": [],
            "no_retry_status_codes": []
        },
        "disable": {
            "disable_keywords": [],
            "disable_status_codes": []
        }
    }
    return ConfigManager.load_json_config(path_manager.model_adapter_config, default_config)