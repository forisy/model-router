"""提供商控制器

处理提供商管理相关的HTTP请求。
"""

from modules.utils.global_logger import get_logger
from flask import Blueprint, request, jsonify
from typing import Dict, Any, Optional

from modules.presentation.base_controller import BaseController
from modules.core.container import get_service
from modules.middleware.auth_middleware import require_auth, require_admin


class ProviderController(BaseController):
    """提供商控制器
    
    处理提供商的CRUD操作和模型同步。
    """
    
    def __init__(self):
        super().__init__()
        self.model_manager = get_service('model_manager')
        self.logger = get_logger(f'presentation.{self.__class__.__name__}')
    
    def register_routes(self, blueprint: Blueprint):
        """注册提供商管理相关路由"""
        
        # 提供商管理路由
        blueprint.add_url_rule(
            '/api/admin/providers',
            'list_providers',
            self.list_providers,
            methods=['GET']
        )
        
        blueprint.add_url_rule(
            '/api/admin/providers/<provider_id>',
            'get_provider',
            self.get_provider,
            methods=['GET']
        )
        
        blueprint.add_url_rule(
            '/api/admin/providers',
            'create_provider',
            self.create_provider,
            methods=['POST']
        )
        
        blueprint.add_url_rule(
            '/api/admin/providers/<provider_id>',
            'update_provider',
            self.update_provider,
            methods=['PUT']
        )
        
        blueprint.add_url_rule(
            '/api/admin/providers/<provider_id>',
            'delete_provider',
            self.delete_provider,
            methods=['DELETE']
        )
        
        # 模型同步路由
        blueprint.add_url_rule(
            '/api/admin/sync-models',
            'sync_all_models',
            self.sync_all_models,
            methods=['POST']
        )
        
        blueprint.add_url_rule(
            '/api/admin/sync-models/<provider_id>',
            'sync_provider_models',
            self.sync_provider_models,
            methods=['POST']
        )
        
        self.logger.info("提供商控制器路由注册完成")
    
    @require_auth
    def list_providers(self):
        """获取提供商列表"""
        try:
            providers = self.model_manager.get_all_providers()
            # 直接返回提供商列表，不使用 success_response 包装
            return jsonify(providers), 200
        except Exception as e:
            self.logger.error(f"获取提供商列表失败: {str(e)}")
            return self.error_response("获取提供商列表失败", 500)
    
    @require_auth
    def get_provider(self, provider_id: str):
        """获取单个提供商信息"""
        try:
            provider = self.model_manager.get_provider(provider_id)
            if not provider:
                return self.error_response("提供商不存在", 404)
            return self.success_response(provider)
        except Exception as e:
            self.logger.error(f"获取提供商信息失败: {str(e)}")
            return self.error_response("获取提供商信息失败", 500)
    
    @require_auth
    @require_admin
    def create_provider(self):
        """创建新提供商"""
        try:
            data = self.validate_json_request()
            
            # 验证必要字段
            required_fields = ['id', 'name']
            for field in required_fields:
                if field not in data:
                    return self.error_response(f"缺少必要字段: {field}", 400)
            
            # 检查提供商是否已存在
            if self.model_manager.get_provider(data['id']):
                return self.error_response("提供商已存在", 409)
            
            # 创建提供商
            provider = self.model_manager.add_provider(data)
            return self.success_response(provider, "提供商创建成功", 201)
            
        except ValueError as e:
            self.logger.warning(f"请求验证失败: {str(e)}")
            return self.error_response(str(e), 400)
        except Exception as e:
            self.logger.error(f"创建提供商失败: {str(e)}")
            return self.error_response("创建提供商失败", 500)
    
    @require_auth
    @require_admin
    def update_provider(self, provider_id: str):
        """更新提供商信息"""
        try:
            data = self.validate_json_request()
            
            # 检查提供商是否存在
            if not self.model_manager.get_provider(provider_id):
                return self.error_response("提供商不存在", 404)
            
            # 更新提供商
            provider = self.model_manager.update_provider(provider_id, data)
            return self.success_response(provider, "提供商更新成功")
            
        except ValueError as e:
            self.logger.warning(f"请求验证失败: {str(e)}")
            return self.error_response(str(e), 400)
        except Exception as e:
            self.logger.error(f"更新提供商失败: {str(e)}")
            return self.error_response("更新提供商失败", 500)
    
    @require_auth
    @require_admin
    def delete_provider(self, provider_id: str):
        """删除提供商"""
        try:
            # 检查提供商是否存在
            if not self.model_manager.get_provider(provider_id):
                return self.error_response("提供商不存在", 404)
            
            # 删除提供商
            self.model_manager.delete_provider(provider_id)
            return self.success_response(None, "提供商删除成功")
            
        except Exception as e:
            self.logger.error(f"删除提供商失败: {str(e)}")
            return self.error_response("删除提供商失败", 500)
    
    @require_auth
    @require_admin
    def sync_all_models(self):
        """同步所有提供商的模型"""
        try:
            result = self.model_manager.sync_all_models()
            return self.success_response(result, "模型同步完成")
        except Exception as e:
            self.logger.error(f"同步所有模型失败: {str(e)}")
            return self.error_response("同步所有模型失败", 500)
    
    @require_auth
    @require_admin
    def sync_provider_models(self, provider_id: str):
        """同步指定提供商的模型"""
        try:
            # 检查提供商是否存在
            if not self.model_manager.get_provider(provider_id):
                return self.error_response("提供商不存在", 404)
            
            result = self.model_manager.sync_provider_models(provider_id)
            return self.success_response(result, f"提供商 {provider_id} 的模型同步完成")
        except Exception as e:
            self.logger.error(f"同步提供商模型失败: {str(e)}")
            return self.error_response(f"同步提供商 {provider_id} 的模型失败", 500)