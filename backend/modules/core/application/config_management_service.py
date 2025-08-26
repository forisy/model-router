"""配置管理应用服务实现

重构为符合洋葱架构的应用服务，实现ConfigManagementApplicationService接口
"""

from typing import Dict, Any, Union, Tuple, List, Optional
from flask import Response
from modules.core.interfaces.config_management.config_interface import ConfigManagementRouteInterface
from modules.core.onion.application.interfaces import ConfigManagementApplicationService as ConfigManagementApplicationServiceInterface
from modules.core.onion.interfaces import ModelRepository, ProviderConfigService, ModelSyncService as ModelSyncServiceInterface
from modules.models.manager import ModelManager
from modules.models.sync import ModelSyncService
import logging

from modules.utils.global_logger import get_logger

logger = get_logger('core.config_management_service')


class ConfigManagementApplicationService(ConfigManagementRouteInterface, ConfigManagementApplicationServiceInterface):
    """配置管理应用服务 - 符合洋葱架构的实现"""
    
    def __init__(self, model_repository: ModelRepository = None,
                 provider_config_service: ProviderConfigService = None,
                 model_sync_service_interface: ModelSyncServiceInterface = None,
                 model_manager: ModelManager = None,
                 model_sync_service: ModelSyncService = None):
        """初始化配置管理服务，注入必要的依赖"""
        # 新的洋葱架构依赖
        self.model_repository = model_repository
        self.provider_config_service = provider_config_service
        self.model_sync_service_interface = model_sync_service_interface
        # 保留现有实现，逐步迁移
        self.model_manager = model_manager
        self.model_sync_service = model_sync_service
    
    def reload_config(self) -> Union[Response, Tuple[Dict, int]]:
        """重新加载配置"""
        try:
            self.model_manager.reload()
            return {"status": "success", "message": "Model configuration reloaded"}, 200
        except Exception as e:
            return {"status": "error", "message": f"Failed to reload configuration: {str(e)}"}, 500
    
    def sync_models(self) -> Union[Response, Tuple[Dict, int]]:
        """同步模型"""
        try:
            self.model_sync_service.sync_models()
            return {"status": "success", "message": "Models synchronized successfully"}, 200
        except Exception as e:
            return {"status": "error", "message": f"Failed to synchronize models: {str(e)}"}, 500
    
    def get_providers(self) -> Union[Response, Tuple[Dict, int]]:
        """获取提供商列表"""
        try:
            providers_with_id = []
            for provider_id, provider_data in self.model_manager.raw_providers.items():
                provider_data_copy = provider_data.copy()
                provider_data_copy['id'] = provider_id
                # 确保所有必需的字段都存在
                if "enabled" not in provider_data_copy:
                    provider_data_copy["enabled"] = True
                if "api_base" not in provider_data_copy:
                    provider_data_copy["api_base"] = ""
                if "models_url" not in provider_data_copy:
                    provider_data_copy["models_url"] = ""
                if "method" not in provider_data_copy:
                    provider_data_copy["method"] = "POST"
                if "timeout" not in provider_data_copy:
                    provider_data_copy["timeout"] = 30
                # 添加接口风格字段，默认为openai
                if "api_style" not in provider_data_copy:
                    provider_data_copy["api_style"] = "openai"
                # 添加代理配置字段
                if "proxy" not in provider_data_copy:
                    provider_data_copy["proxy"] = {}
                providers_with_id.append(provider_data_copy)
            return providers_with_id, 200
        except Exception as e:
            return {"error": str(e)}, 500
    
    def add_provider(self, provider_data: Dict[str, Any]) -> Union[Response, Tuple[Dict, int]]:
        """添加提供商"""
        provider_id = provider_data.get("id")
        
        # 验证输入
        if not provider_id:
            return {"error": "Provider ID is required"}, 400

        try:
            # 检查提供商是否已存在
            if provider_id in self.model_manager.raw_providers:
                return {"error": f"Provider with ID '{provider_id}' already exists"}, 409 # 409 Conflict

            # --- 核心修改点 ---
            # 直接使用请求数据作为新的提供商配置
            # 可以添加一些基本的验证或默认值设置
            new_provider_config = provider_data.copy()
            # 确保一些关键字段有默认值（如果未提供）
            new_provider_config.setdefault("enabled", True)
            new_provider_config.setdefault("method", "POST")
            new_provider_config.setdefault("timeout", 30)
            # 设置默认接口风格
            new_provider_config.setdefault("api_style", "openai")
            # 如果需要，可以对 api_base, models_url 等进行基本验证
            if "api_base" not in new_provider_config or not new_provider_config["api_base"]:
                return {"error": f"Provider '{provider_id}' requires 'api_base'"}, 400
            # --- 结束核心修改点 ---
            
            # 将新配置添加到 model_manager 的 raw_providers 字典中
            self.model_manager.raw_providers[provider_id] = new_provider_config
            # 保存配置到文件
            self.model_manager.save_config()
            # 重新加载配置以更新内存中的 providers 和其他相关数据
            self.model_manager.reload()
            return {"status": "success", "message": "Provider added successfully", "provider": new_provider_config}, 201

        except Exception as e:
            error_msg = f"添加提供商 {provider_id} 失败: {str(e)}"
            return {"error": "Internal server error while adding provider"}, 500 # 避免暴露内部错误细节给前端
    
    def update_provider(self, provider_id: str, provider_data: Dict[str, Any]) -> Union[Response, Tuple[Dict, int]]:
        """更新提供商"""
        try:
            if provider_id not in self.model_manager.raw_providers: # 检查原始配置
                return {"error": "Provider not found"}, 404
            # 允许设置 enabled 字段
            provider_config = provider_data.copy()
            provider_config["enabled"] = provider_data.get("enabled", True) # 默认启用
            self.model_manager.raw_providers[provider_id] = provider_config # 修改原始配置
            self.model_manager.save_config()
            self.model_manager.reload() # 重新加载配置以更新解析后的 providers
            return {"status": "success", "message": "Provider updated successfully"}, 200
        except Exception as e:
            error_message = str(e) if str(e) else "Unknown error occurred while updating provider"
            return {"error": error_message}, 500
    
    def delete_provider(self, provider_id: str) -> Union[Response, Tuple[Dict, int]]:
        """删除提供商"""
        try:
            self.model_manager.raw_providers.pop(provider_id, None)
            self.model_manager.save_config()
            return {"message": f"Provider {provider_id} deleted successfully"}, 200
        except Exception as e:
            return {"error": str(e)}, 500
    
    # 实现抽象接口方法
    def get_config(self, config_type: str) -> Optional[Dict[str, Any]]:
        """获取配置"""
        try:
            if config_type == "providers":
                return self.model_manager.raw_providers
            elif config_type == "models":
                return {"models": [model.to_dict() for model in self.model_manager.models]}
            else:
                return None
        except Exception as e:
            logger.error(f"获取配置失败: {e}")
            return None
    
    def update_config(self, config_type: str, config_data: Dict[str, Any]) -> bool:
        """更新配置"""
        try:
            if config_type == "providers":
                self.model_manager.raw_providers.update(config_data)
                self.model_manager.save_config()
                self.model_manager.reload()
                return True
            return False
        except Exception as e:
            logger.error(f"更新配置失败: {e}")
            return False
    
    def validate_config(self, config_type: str, config_data: Dict[str, Any]) -> bool:
        """验证配置"""
        try:
            if config_type == "providers":
                # 基本验证：检查必需字段
                for provider_id, provider_config in config_data.items():
                    if not isinstance(provider_config, dict):
                        return False
                    if "api_base" not in provider_config:
                        return False
                return True
            return True
        except Exception as e:
            logger.error(f"验证配置失败: {e}")
            return False
    
    def get_all_configs(self) -> Dict[str, Dict[str, Any]]:
        """获取所有配置"""
        try:
            return {
                "providers": self.model_manager.raw_providers,
                "models": {"models": [model.to_dict() for model in self.model_manager.models]}
            }
        except Exception as e:
            logger.error(f"获取所有配置失败: {e}")
            return {}