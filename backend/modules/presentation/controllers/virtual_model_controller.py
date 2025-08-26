from flask import Blueprint, request, jsonify
from modules.utils.global_logger import get_logger
from modules.presentation.base_controller import BaseController
from modules.middleware.auth_middleware import require_auth, require_admin
from modules.core.container import get_service

class VirtualModelController(BaseController):
    """虚拟模型管理控制器"""
    
    def __init__(self):
        super().__init__()
        self.logger = get_logger('presentation.virtual_model_controller')
        # 从容器中获取虚拟模型管理器
        self.model_manager = get_service('model_manager')
        self.virtual_model_manager = self.model_manager.virtual_model_manager
    
    def register_routes(self, blueprint: Blueprint):
        """注册虚拟模型相关路由"""
        
        # 虚拟模型管理路由 - 匹配前端API调用路径
        blueprint.add_url_rule(
            '/api/admin/virtual-models',
            'list_virtual_models',
            self.list_virtual_models,
            methods=['GET']
        )
        
        blueprint.add_url_rule(
            '/api/admin/virtual-models',
            'create_virtual_model',
            self.create_virtual_model,
            methods=['POST']
        )
        
        blueprint.add_url_rule(
            '/api/admin/virtual-models/<path:virtual_model_id>',
            'get_virtual_model',
            self.get_virtual_model,
            methods=['GET']
        )
        
        blueprint.add_url_rule(
            '/api/admin/virtual-models/<path:virtual_model_id>',
            'update_virtual_model',
            self.update_virtual_model,
            methods=['PUT']
        )
        
        blueprint.add_url_rule(
            '/api/admin/virtual-models/<path:virtual_model_id>',
            'delete_virtual_model',
            self.delete_virtual_model,
            methods=['DELETE']
        )
        
        blueprint.add_url_rule(
            '/api/admin/virtual-models/<path:virtual_model_id>/toggle',
            'toggle_virtual_model',
            self.toggle_virtual_model,
            methods=['POST']
        )
        
        blueprint.add_url_rule(
            '/api/admin/virtual-models/<path:virtual_model_id>/select',
            'select_model_from_virtual',
            self.select_model_from_virtual,
            methods=['POST']
        )
        
        self.logger.info("虚拟模型控制器路由注册完成")
    
    @require_auth
    def list_virtual_models(self):
        """获取虚拟模型列表"""
        try:
            include_disabled = request.args.get('include_disabled', 'false').lower() == 'true'
            
            virtual_models = self.virtual_model_manager.get_all_virtual_models(include_disabled=include_disabled)
            
            return self.success_response(virtual_models)
            
        except Exception as e:
            return self.error_response(f"获取虚拟模型列表失败: {str(e)}", 500)
    
    @require_auth
    def get_virtual_model(self, virtual_model_id: str):
        """获取单个虚拟模型"""
        try:
            virtual_model = self.virtual_model_manager.get_virtual_model(virtual_model_id)
            if not virtual_model:
                return self.error_response("虚拟模型未找到", 404)
            
            return self.success_response(virtual_model)
            
        except Exception as e:
            self.logger.error(f"获取虚拟模型 {virtual_model_id} 失败: {str(e)}")
            return self.error_response("获取虚拟模型失败", 500)
    
    @require_auth
    @require_admin
    def create_virtual_model(self):
        """添加虚拟模型"""
        try:
            data = self.get_json_data()
            if not data:
                return self.error_response("请求数据不能为空", 400)
            
            virtual_model = self.virtual_model_manager.add_virtual_model(data)
            return self.success_response(virtual_model, "虚拟模型创建成功", 201)
            
        except ValueError as e:
            return self.error_response(str(e), 400)
        except Exception as e:
            self.logger.error(f"添加虚拟模型失败: {str(e)}")
            return self.error_response("添加虚拟模型失败", 500)
    
    @require_auth
    @require_admin
    def update_virtual_model(self, virtual_model_id: str):
        """更新虚拟模型"""
        try:
            data = self.get_json_data()
            if not data:
                return self.error_response("请求数据不能为空", 400)
            
            virtual_model = self.virtual_model_manager.update_virtual_model(
                virtual_model_id, data
            )
            return self.success_response(virtual_model, "虚拟模型更新成功")
            
        except ValueError as e:
            return self.error_response(str(e), 400)
        except Exception as e:
            self.logger.error(f"更新虚拟模型 {virtual_model_id} 失败: {str(e)}")
            return self.error_response("更新虚拟模型失败", 500)
    
    @require_auth
    @require_admin
    def delete_virtual_model(self, virtual_model_id: str):
        """删除虚拟模型"""
        try:
            self.virtual_model_manager.delete_virtual_model(virtual_model_id)
            return self.success_response(None, "虚拟模型删除成功")
            
        except Exception as e:
            self.logger.error(f"删除虚拟模型 {virtual_model_id} 失败: {str(e)}")
            return self.error_response("删除虚拟模型失败", 500)
    
    @require_auth
    @require_admin
    def toggle_virtual_model(self, virtual_model_id: str):
        """切换虚拟模型启用状态"""
        try:
            data = self.get_json_data()
            enabled = data.get('enabled', True) if data else True
            
            self.virtual_model_manager.toggle_virtual_model_enabled(
                virtual_model_id, enabled
            )
            
            status_text = "启用" if enabled else "禁用"
            return self.success_response(None, f"虚拟模型{status_text}成功")
            
        except Exception as e:
            self.logger.error(f"切换虚拟模型 {virtual_model_id} 启用状态失败: {str(e)}")
            return self.error_response("切换虚拟模型状态失败", 500)
    
    @require_auth
    def select_model_from_virtual(self, virtual_model_id: str):
        """从虚拟模型中选择一个实际模型"""
        try:
            selected_model_id = self.virtual_model_manager.select_model_from_virtual(
                virtual_model_id
            )
            return self.success_response({"selected_model_id": selected_model_id})
            
        except Exception as e:
            self.logger.error(f"从虚拟模型 {virtual_model_id} 选择模型失败: {str(e)}")
            return self.error_response(f"选择模型失败: {str(e)}", 500)