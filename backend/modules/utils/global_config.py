from .global_logger import get_logger
from typing import Dict, Any, Optional
from .config_manager import ConfigManager
from .path_manager import path_manager
import os

logger = get_logger('utils.global_config')

class GlobalConfig:
    """全局配置管理器"""
    
    _instance = None
    _config = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(GlobalConfig, cls).__new__(cls)
        return cls._instance
    
    def __init__(self):
        if self._config is None:
            self._load_config()
    
    def _load_config(self):
        """加载全局配置"""
        try:
            config_path = os.path.join(path_manager.config_dir, 'config.json')
            full_config = ConfigManager.load_json_config(config_path, {})
            self._config = full_config.get('global', {})
            logger.info(f"全局配置加载成功: {self._config}")
        except Exception as e:
            logger.error(f"加载全局配置失败: {str(e)}")
            self._config = {}
    
    def reload(self):
        """重新加载配置"""
        self._config = None
        self._load_config()
    
    def get(self, key: str, default: Any = None) -> Any:
        """获取配置值"""
        if self._config is None:
            self._load_config()
        return self._config.get(key, default)
    
    def is_transformers_enabled(self) -> bool:
        """检查转换器是否启用"""
        return self.get('enable_transformers', True)
    
    def get_default_endpoint_style(self) -> str:
        """获取默认端点风格"""
        return self.get('default_endpoint_style', 'openai')

# 创建全局实例
global_config = GlobalConfig()