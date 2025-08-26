"""模型管理控制器

处理AI模型管理相关的HTTP请求。
"""

from modules.utils.global_logger import get_logger
from flask import Blueprint, request, jsonify
from typing import Dict, Any, Optional

from modules.presentation.base_controller import BaseController
from modules.models.service import ModelService
from modules.core.container import get_service
from modules.middleware.auth_middleware import require_auth, require_admin
from modules.middleware.api_key_middleware import require_api_key


class ModelController(BaseController):
    """模型管理控制器
    
    处理AI模型的查询、管理和配置操作。
    """
    
    def __init__(self):
        super().__init__()
        self.model_service: ModelService = get_service('model_service')
        self.logger = get_logger('presentation.model_controller')
    
    def register_routes(self, blueprint: Blueprint):
        """注册模型管理相关路由"""
        
        # 模型列表和查询
        blueprint.add_url_rule(
            '/models',
            'list_models',
            self.list_models,
            methods=['GET']
        )
        
        blueprint.add_url_rule(
            '/models/<model_name>',
            'get_model',
            self.get_model,
            methods=['GET']
        )
        
        blueprint.add_url_rule(
            '/models/<model_name>/status',
            'get_model_status',
            self.get_model_status,
            methods=['GET']
        )
        
        # 模型配置管理
        blueprint.add_url_rule(
            '/models/<model_name>/config',
            'get_model_config',
            self.get_model_config,
            methods=['GET']
        )
        
        blueprint.add_url_rule(
            '/models/<model_name>/config',
            'update_model_config',
            self.update_model_config,
            methods=['PUT']
        )
        
        # 模型启用/禁用
        blueprint.add_url_rule(
            '/models/<model_name>/toggle',
            'toggle_model',
            self.toggle_model,
            methods=['POST']
        )
        
        # 模型测试
        blueprint.add_url_rule(
            '/models/<model_name>/test',
            'test_model',
            self.test_model,
            methods=['POST']
        )
        
        # 模型管理操作（兼容旧API路径）
        blueprint.add_url_rule(
            '/api/admin/models',
            'admin_list_models',
            self.list_models,
            methods=['GET']
        )
        
        blueprint.add_url_rule(
            '/api/models',
            'api_list_models',
            self.list_ai_models,
            methods=['GET']
        )
        
        blueprint.add_url_rule(
            '/api/admin/models',
            'add_model',
            self.add_model,
            methods=['POST']
        )
        
        blueprint.add_url_rule(
            '/api/admin/models/<path:model_id>',
            'update_model',
            self.update_model,
            methods=['PUT']
        )
        
        blueprint.add_url_rule(
            '/api/admin/models/<path:model_id>',
            'delete_model',
            self.delete_model,
            methods=['DELETE']
        )
        
        blueprint.add_url_rule(
            '/api/admin/models/batch-toggle',
            'batch_toggle_models',
            self.batch_toggle_models,
            methods=['POST']
        )
        
        blueprint.add_url_rule(
            '/api/admin/models/<path:model_id>/metrics',
            'update_model_metrics',
            self.update_model_metrics,
            methods=['PUT']
        )
        
        # 模型统计信息
        blueprint.add_url_rule(
            '/models/stats',
            'get_models_stats',
            self.get_models_stats,
            methods=['GET']
        )
        
        blueprint.add_url_rule(
            '/models/<model_name>/stats',
            'get_model_stats',
            self.get_model_stats,
            methods=['GET']
        )
        
        # 模型提供商管理
        blueprint.add_url_rule(
            '/providers',
            'list_providers',
            self.list_providers,
            methods=['GET']
        )
        
        blueprint.add_url_rule(
            '/providers/<provider_name>',
            'get_provider',
            self.get_provider,
            methods=['GET']
        )
        
        blueprint.add_url_rule(
            '/providers/<provider_name>/models',
            'list_provider_models',
            self.list_provider_models,
            methods=['GET']
        )
        
        # 模型管理（增删改）
        blueprint.add_url_rule(
            '/models',
            'add_model_new',
            self.add_model,
            methods=['POST']
        )
        
        blueprint.add_url_rule(
            '/models/<model_id>',
            'delete_model_new',
            self.delete_model,
            methods=['DELETE']
        )
        
        blueprint.add_url_rule(
            '/models/batch/toggle',
            'batch_toggle_models_new',
            self.batch_toggle_models,
            methods=['POST']
        )
        
        blueprint.add_url_rule(
            '/models/<model_id>/metrics',
            'update_model_metrics_new',
            self.update_model_metrics,
            methods=['PUT']
        )
        
        self.logger.info("模型管理控制器路由注册完成")
    
    @require_auth
    def list_models(self):
        """获取模型列表"""
        try:
            # 获取查询参数
            provider = request.args.get('provider')
            model_type = request.args.get('type')
            search_query = request.args.get('search')
            active_only = request.args.get('active_only', False, type=bool)
            page = request.args.get('page', 1, type=int)
            per_page = request.args.get('per_page', 20, type=int)
            include_disabled = request.args.get('include_disabled', 'false').lower() == 'true'
            include_virtual = request.args.get('include_virtual', 'false').lower() == 'true'
            
            # 如果include_disabled为true，则active_only应为False
            if include_disabled:
                active_only = False
            
            # 获取模型数据（包含虚拟模型，如果需要的话）
            models_result = self.model_service.list_models(
                provider=provider,
                model_type=model_type,
                active_only=active_only,
                search_query=search_query,
                page=page,
                per_page=per_page,
                include_virtual=include_virtual
            )
            
            # 获取模型数据和分页信息
            models_data = models_result.get("data", [])
            pagination_info = models_result.get("pagination", {})
            
            # 确保每个模型都有必要的字段
            for model in models_data:
                if "enabled" not in model:
                    model["enabled"] = True
                if "deleted" not in model:
                    model["deleted"] = False
                if "stream" not in model:
                    model["stream"] = False
            
            # 返回包含分页信息的响应
            return self.success_response({
                "data": models_data,
                "pagination": pagination_info
            })
            
        except Exception as e:
            self.logger.error(f"获取模型列表失败: {str(e)}")
            return self.error_response("获取模型列表失败", 500)
            
    @require_api_key
    def list_ai_models(self):
        """获取模型列表（公开接口，不需要认证）"""
        try:
            # 获取模型数据（只获取启用的模型，包含虚拟模型）
            models_result = self.model_service.list_models(
                active_only=True,  # 只获取启用的模型
                page=1,
                per_page=1000,  # 获取所有模型
                include_virtual=True  # 包含虚拟模型
            )
            
            # 获取模型数据
            models_data = models_result.get("data", [])
            
            # 简化模型数据，只保留id和带提供商前缀的name
            simplified_models = []
            for model in models_data:
                # 跳过已删除的模型
                if model.get("deleted", False):
                    continue
                
                # 添加带提供商前缀的模型名称
                provider_prefix = model.get("provider", "")
                model_name = model.get("id", "")
                if provider_prefix and model_name:
                    # 检查模型名称是否已经包含提供商前缀，避免重复
                    if model_name.startswith(provider_prefix + "/"):
                        full_name = model_name
                    else:
                        full_name = f"{provider_prefix}/{model_name}"
                else:
                    full_name = model_name
                
                simplified_models.append({
                    "id": model.get("id"),
                    "name": full_name
                })
            
            # 返回简化格式的响应
            return self.success_response({
                "data": simplified_models
            })
            
        except Exception as e:
            self.logger.error(f"获取模型列表失败: {str(e)}")
            return self.error_response("获取模型列表失败", 500)
    
    @require_auth
    def get_model(self, model_name: str):
        """获取模型详情"""
        try:
            model = self.model_service.get_model(model_name)
            if not model:
                return self.error_response("模型不存在", 404)
            
            return self.success_response(model)
            
        except Exception as e:
            self.logger.error(f"获取模型详情失败: {str(e)}")
            return self.error_response("获取模型详情失败", 500)
    
    @require_auth
    def get_model_status(self, model_name: str):
        """获取模型状态"""
        try:
            status = self.model_service.get_model_status(model_name)
            if status is None:
                return self.error_response("模型不存在", 404)
            
            return self.success_response(status)
            
        except Exception as e:
            self.logger.error(f"获取模型状态失败: {str(e)}")
            return self.error_response("获取模型状态失败", 500)
    
    @require_auth
    @require_admin
    def get_model_config(self, model_name: str):
        """获取模型配置"""
        try:
            config = self.model_service.get_model_config(model_name)
            if config is None:
                return self.error_response("模型不存在", 404)
            
            return self.success_response(config)
            
        except Exception as e:
            self.logger.error(f"获取模型配置失败: {str(e)}")
            return self.error_response("获取模型配置失败", 500)
    
    @require_auth
    @require_admin
    def update_model_config(self, model_name: str):
        """更新模型配置"""
        try:
            data = self.get_json_data()
            if not data:
                return self.error_response("请求数据不能为空", 400)
            
            # 验证配置数据
            validation_result = self.model_service.validate_model_config(
                model_name, data
            )
            if not validation_result['valid']:
                return self.error_response(
                    f"配置验证失败: {validation_result['message']}",
                    400
                )
            
            # 更新配置
            updated_config = self.model_service.update_model_config(
                model_name, data
            )
            
            if updated_config is None:
                return self.error_response("模型不存在", 404)
            
            return self.success_response(
                updated_config,
                "模型配置更新成功"
            )
            
        except ValueError as e:
            return self.error_response(str(e), 400)
        except Exception as e:
            self.logger.error(f"更新模型配置失败: {str(e)}")
            return self.error_response("更新模型配置失败", 500)
    
    @require_auth
    @require_admin
    def toggle_model(self, model_name: str):
        """切换模型启用/禁用状态"""
        try:
            result = self.model_service.toggle_model_status(model_name)
            if result is None:
                return self.error_response("模型不存在", 404)
            
            status = "启用" if result['is_active'] else "禁用"
            return self.success_response(
                result,
                f"模型已{status}"
            )
            
        except Exception as e:
            self.logger.error(f"切换模型状态失败: {str(e)}")
            return self.error_response("切换模型状态失败", 500)
    
    @require_auth
    @require_admin
    def test_model(self, model_name: str):
        """测试模型连接和响应"""
        try:
            data = self.get_json_data()
            test_prompt = data.get('prompt', '你好') if data else '你好'
            
            test_result = self.model_service.test_model(
                model_name, test_prompt
            )
            
            if test_result is None:
                return self.error_response("模型不存在", 404)
            
            return self.success_response(
                test_result,
                "模型测试完成"
            )
            
        except Exception as e:
            self.logger.error(f"模型测试失败: {str(e)}")
            return self.error_response("模型测试失败", 500)
    
    @require_auth
    def get_models_stats(self):
        """获取所有模型的统计信息"""
        try:
            # 获取时间范围参数
            start_date = request.args.get('start_date')
            end_date = request.args.get('end_date')
            
            stats = self.model_service.get_models_stats(
                start_date=start_date,
                end_date=end_date
            )
            
            return self.success_response(stats)
            
        except Exception as e:
            self.logger.error(f"获取模型统计信息失败: {str(e)}")
            return self.error_response("获取模型统计信息失败", 500)
    
    @require_auth
    def get_model_stats(self, model_name: str):
        """获取指定模型的统计信息"""
        try:
            # 获取时间范围参数
            start_date = request.args.get('start_date')
            end_date = request.args.get('end_date')
            
            stats = self.model_service.get_model_stats(
                model_name,
                start_date=start_date,
                end_date=end_date
            )
            
            if stats is None:
                return self.error_response("模型不存在", 404)
            
            return self.success_response(stats)
            
        except Exception as e:
            self.logger.error(f"获取模型统计信息失败: {str(e)}")
            return self.error_response("获取模型统计信息失败", 500)
    
    @require_auth
    def list_providers(self):
        """获取模型提供商列表"""
        try:
            providers = self.model_service.list_providers()
            return self.success_response(providers)
            
        except Exception as e:
            self.logger.error(f"获取提供商列表失败: {str(e)}")
            return self.error_response("获取提供商列表失败", 500)
    
    @require_auth
    def get_provider(self, provider_name: str):
        """获取提供商详情"""
        try:
            provider = self.model_service.get_provider(provider_name)
            if not provider:
                return self.error_response("提供商不存在", 404)
            
            return self.success_response(provider)
            
        except Exception as e:
            self.logger.error(f"获取提供商详情失败: {str(e)}")
            return self.error_response("获取提供商详情失败", 500)
    
    @require_auth
    def list_provider_models(self, provider_name: str):
        """获取指定提供商的模型列表"""
        try:
            # 获取查询参数
            active_only = request.args.get('active_only', False, type=bool)
            page = request.args.get('page', 1, type=int)
            per_page = request.args.get('per_page', 20, type=int)
            
            models = self.model_service.list_provider_models(
                provider_name,
                active_only=active_only,
                page=page,
                per_page=per_page
            )
            
            return self.success_response(models)
            
        except Exception as e:
            self.logger.error(f"获取提供商模型列表失败: {str(e)}")
            return self.error_response("获取提供商模型列表失败", 500)
    
    @require_auth
    @require_admin
    def add_model(self):
        """添加模型"""
        try:
            data = self.get_json_data()
            if not data:
                return self.error_response("请求数据不能为空", 400)
            
            model_id = data.get('id')
            if not model_id:
                return self.error_response("模型ID不能为空", 400)
            
            # 检查模型是否已存在
            existing_model = self.model_service.get_model(model_id)
            if existing_model:
                return self.error_response("模型已存在", 400)
            
            # 添加模型
            result = self.model_service.add_model(data)
            
            return self.success_response(
                result,
                "模型添加成功"
            )
            
        except ValueError as e:
            return self.error_response(str(e), 400)
        except Exception as e:
            self.logger.error(f"添加模型失败: {str(e)}")
            return self.error_response("添加模型失败", 500)
    
    @require_auth
    @require_admin
    def update_model(self, model_id: str):
        """更新模型信息"""
        try:
            data = self.get_json_data()
            if not data:
                return self.error_response("请求数据不能为空", 400)
            
            # 检查模型是否存在
            existing_model = self.model_service.get_model(model_id)
            if not existing_model:
                return self.error_response("模型不存在", 404)
            
            # 更新模型
            result = self.model_service.update_model(model_id, data)
            
            return self.success_response(
                result,
                "模型更新成功"
            )
            
        except ValueError as e:
            return self.error_response(str(e), 400)
        except Exception as e:
            self.logger.error(f"更新模型失败: {str(e)}")
            return self.error_response("更新模型失败", 500)
    
    @require_auth
    @require_admin
    def delete_model(self, model_id: str):
        """删除模型"""
        try:
            # 检查模型是否存在
            existing_model = self.model_service.get_model(model_id)
            if not existing_model:
                return self.error_response("模型不存在", 404)
            
            # 删除模型
            result = self.model_service.delete_model(model_id)
            
            if result:
                return self.success_response(
                    {"model_id": model_id},
                    "模型删除成功"
                )
            else:
                return self.error_response("模型删除失败", 500)
            
        except Exception as e:
            self.logger.error(f"删除模型失败: {str(e)}")
            return self.error_response("删除模型失败", 500)
    
    @require_auth
    @require_admin
    def batch_toggle_models(self):
        """批量切换模型启用状态"""
        try:
            data = self.get_json_data()
            if not data:
                return self.error_response("请求数据不能为空", 400)
            
            model_ids = data.get('model_ids', [])
            enabled = data.get('enabled', True)
            
            if not model_ids:
                return self.error_response("模型ID列表不能为空", 400)
            
            # 批量切换状态
            results = []
            failed_models = []
            
            for model_id in model_ids:
                try:
                    result = self.model_service.toggle_model_status(model_id, enabled)
                    if result:
                        results.append({
                            "model_id": model_id,
                            "status": "success",
                            "enabled": enabled
                        })
                    else:
                        failed_models.append(model_id)
                except Exception as e:
                    self.logger.error(f"切换模型 {model_id} 状态失败: {str(e)}")
                    failed_models.append(model_id)
            
            status_text = "启用" if enabled else "禁用"
            message = f"批量{status_text}模型完成"
            
            if failed_models:
                message += f"，失败的模型: {', '.join(failed_models)}"
            
            return self.success_response(
                {
                    "successful": results,
                    "failed": failed_models,
                    "total": len(model_ids),
                    "success_count": len(results),
                    "failed_count": len(failed_models)
                },
                message
            )
            
        except Exception as e:
            self.logger.error(f"批量切换模型状态失败: {str(e)}")
            return self.error_response("批量切换模型状态失败", 500)
    
    @require_auth
    @require_admin
    def update_model_metrics(self, model_id: str):
        """更新模型指标"""
        try:
            data = self.get_json_data()
            if not data:
                return self.error_response("请求数据不能为空", 400)
            
            # 检查模型是否存在
            existing_model = self.model_service.get_model(model_id)
            if not existing_model:
                return self.error_response("模型不存在", 404)
            
            # 更新模型指标
            result = self.model_service.update_model_metrics(model_id, data)
            
            if result:
                return self.success_response(
                    result,
                    "模型指标更新成功"
                )
            else:
                return self.error_response("模型指标更新失败", 500)
            
        except ValueError as e:
            return self.error_response(str(e), 400)
        except Exception as e:
            self.logger.error(f"更新模型指标失败: {str(e)}")
            return self.error_response("更新模型指标失败", 500)