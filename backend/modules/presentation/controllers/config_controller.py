"""配置管理控制器

处理系统配置和虚拟模型配置相关的HTTP请求。
"""

from modules.utils.global_logger import get_logger
from flask import Blueprint, request, jsonify
from typing import Dict, Any, Optional

from modules.presentation.base_controller import BaseController
from modules.core.application.config_management_service import ConfigManagementApplicationService
from modules.core.container import get_service
from modules.middleware.auth_middleware import require_auth, require_admin


class ConfigController(BaseController):
    """配置管理控制器
    
    处理系统配置和虚拟模型配置的CRUD操作。
    """
    
    def __init__(self):
        super().__init__()
        self.config_service: ConfigManagementApplicationService = get_service('config_app_service')
        self.model_manager = get_service('model_manager')
        self.logger = get_logger('presentation.config_controller')
    
    def register_routes(self, blueprint: Blueprint):
        """注册配置管理相关路由"""
        
        # 系统配置路由
        blueprint.add_url_rule(
            '/config',
            'get_config',
            self.get_config,
            methods=['GET']
        )
        
        blueprint.add_url_rule(
            '/config',
            'update_config',
            self.update_config,
            methods=['PUT']
        )
        
        blueprint.add_url_rule(
            '/config/reset',
            'reset_config',
            self.reset_config,
            methods=['POST']
        )
        
        # 虚拟模型配置路由已迁移到VirtualModelController
        
        self.logger.info("配置管理控制器路由注册完成")
    
    @require_auth
    @require_admin
    def get_config(self):
        """获取系统配置"""
        try:
            config = self.config_service.get_config()
            return self.success_response(config)
        except Exception as e:
            self.logger.error(f"获取配置失败: {str(e)}")
            return self.error_response("获取配置失败", 500)
    
    @require_auth
    @require_admin
    def update_config(self):
        """更新系统配置"""
        try:
            data = self.get_json_data()
            if not data:
                return self.error_response("请求数据不能为空", 400)
            
            # 验证配置数据
            validation_result = self.config_service.validate_config(data)
            if not validation_result['valid']:
                return self.error_response(
                    f"配置验证失败: {validation_result['message']}",
                    400
                )
            
            # 更新配置
            updated_config = self.config_service.update_config(data)
            return self.success_response(
                updated_config,
                "配置更新成功"
            )
            
        except Exception as e:
            self.logger.error(f"更新配置失败: {str(e)}")
            return self.error_response("更新配置失败", 500)
    
    @require_auth
    @require_admin
    def reset_config(self):
        """重置系统配置为默认值"""
        try:
            reset_config = self.config_service.reset_to_default()
            return self.success_response(
                reset_config,
                "配置已重置为默认值"
            )
        except Exception as e:
            self.logger.error(f"重置配置失败: {str(e)}")
            return self.error_response("重置配置失败", 500)
    
    # 虚拟模型相关方法已迁移到VirtualModelController