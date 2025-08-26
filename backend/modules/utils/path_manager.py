import os
from pathlib import Path

class PathManager:
    def __init__(self):
        # 获取项目根目录
        self.project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
        
        # 数据目录
        self.data_dir = os.getenv('DATA_DIR', os.path.join(self.project_root, 'data'))
        
        # 配置文件目录
        self.config_dir = os.path.join(self.data_dir, "config")
        
        # 数据库文件路径
        self.db_path = os.path.join(self.data_dir, "models.db")
        
        # 配置文件路径
        self.main_config = os.path.join(self.config_dir, "config.json")
        self.pricing_config = os.path.join(self.config_dir, "pricing.json")
        self.endpoints_config = os.path.join(self.config_dir, "endpoints.json")
        self.model_metrics_rules = os.path.join(self.config_dir, "model_metrics_rules.json")
        self.model_adapter_config = os.path.join(self.config_dir, "model_adapter_config.json")
        self.endpoint_styles_config = os.path.join(self.config_dir, "endpoint_styles.json")
        
        # 同步标记文件路径
        self.sync_flag_file = os.path.join(self.data_dir, "sync_initialized.flag")
        
        # 确保所有目录存在
        self._ensure_directories_exist()
    
    def _ensure_directories_exist(self):
        """确保所有必要的目录都存在"""
        directories = [
            self.data_dir,
            self.config_dir
        ]
        
        for directory in directories:
            if not os.path.exists(directory):
                os.makedirs(directory, exist_ok=True)
                print(f"Created directory: {directory}")

# 创建全局实例
path_manager = PathManager()