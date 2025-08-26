"""定价控制器"""

from modules.utils.global_logger import get_logger
from flask import Blueprint, request, jsonify
from typing import Dict, Any
from modules.core.service_factory import service_factory
from modules.middleware.auth_middleware import require_auth, require_admin

logger = get_logger('presentation.pricing_controller')


class PricingController:
    """定价管理控制器"""
    
    def __init__(self):
        self.pricing_service = None
    
    def register_routes(self, blueprint: Blueprint):
        """注册路由到Blueprint"""
        # 配置管理路由
        blueprint.route('/api/admin/pricing', methods=['GET'])(self.get_pricing_config)
        blueprint.route('/api/admin/pricing', methods=['PUT'])(self.update_pricing_config)
        
        # 提供商管理路由
        blueprint.route('/api/admin/pricing/providers', methods=['GET'])(self.get_providers)
        blueprint.route('/api/admin/pricing/providers/<provider_id>', methods=['GET'])(self.get_provider_pricing)
        blueprint.route('/api/admin/pricing/providers/<provider_id>', methods=['PUT'])(self.update_provider_pricing)
        blueprint.route('/api/admin/pricing/providers/<provider_id>', methods=['DELETE'])(self.delete_provider_pricing)
        
        # 成本计算路由
        blueprint.route('/api/admin/pricing/calculate', methods=['POST'])(self.calculate_cost)
        
        # 配置重载路由
        blueprint.route('/api/admin/pricing/reload', methods=['POST'])(self.reload_config)
        
        logger.info("定价控制器路由注册完成")
    
    def _get_pricing_service(self):
        """获取定价服务实例"""
        if self.pricing_service is None:
            self.pricing_service = service_factory.get_pricing_service()
        return self.pricing_service
    
    @require_auth
    def get_pricing_config(self):
        """获取完整的定价配置"""
        try:
            pricing_service = self._get_pricing_service()
            providers = pricing_service.get_all_providers()
            
            # 转换为原始配置格式
            config = {
                "providers": {}
            }
            
            for provider_id, provider_pricing in providers.items():
                config["providers"][provider_id] = provider_pricing.to_dict()
            
            return jsonify(config)
            
        except Exception as e:
            logger.error(f"获取定价配置失败: {str(e)}")
            return jsonify({
                'success': False,
                'error': f'获取定价配置失败: {str(e)}'
            }), 500
    
    @require_auth
    def update_pricing_config(self):
        """更新完整的定价配置"""
        try:
            config = request.json
            if not config:
                return jsonify({"error": "无效的配置数据"}), 400
            
            pricing_service = self._get_pricing_service()
            # 更新配置文件
            pricing_service.update_config(config)
            # 重新加载配置
            pricing_service.reload_config()
            
            return jsonify({"message": "成本策略配置更新成功"})
            
        except Exception as e:
            logger.error(f"更新定价配置失败: {str(e)}")
            return jsonify({
                'success': False,
                'error': f'更新定价配置失败: {str(e)}'
            }), 500
    
    @require_auth
    def calculate_cost(self):
        """计算使用成本"""
        try:
            data = request.json
            provider_id = data.get("provider_id")
            model_name = data.get("model_name")
            token_usage = data.get("token_usage", {})
            mode = data.get("mode", "standard")
            
            if not provider_id or not model_name:
                return jsonify({"error": "缺少必要的参数: provider_id 或 model_name"}), 400
            
            pricing_service = self._get_pricing_service()
            cost = pricing_service.calculate_cost(provider_id, model_name, token_usage, mode)
            
            return jsonify({
                "provider_id": provider_id,
                "model_name": model_name,
                "token_usage": token_usage,
                "mode": mode,
                "cost": round(cost, 6),
                "currency": "CNY"
            })
            
        except Exception as e:
            logger.error(f"计算成本失败: {str(e)}")
            return jsonify({"error": "计算成本失败"}), 500
    
    @require_auth
    def get_providers(self):
        """获取所有提供商列表"""
        try:
            pricing_service = self._get_pricing_service()
            providers = pricing_service.get_all_providers()
            
            # 返回提供商ID列表
            provider_list = list(providers.keys())
            
            return jsonify({
                "providers": provider_list
            })
            
        except Exception as e:
            logger.error(f"获取提供商列表失败: {str(e)}")
            return jsonify({
                'success': False,
                'error': f'获取提供商列表失败: {str(e)}'
            }), 500
    
    @require_auth
    def get_provider_pricing(self, provider_id: str):
        """获取指定提供商的定价信息"""
        try:
            pricing_service = self._get_pricing_service()
            provider_pricing = pricing_service.get_provider_pricing(provider_id)
            
            if not provider_pricing:
                return jsonify({
                    "error": f"未找到提供商 {provider_id} 的成本策略"
                }), 404
            
            return jsonify({
                provider_id: provider_pricing.to_dict()
            })
            
        except Exception as e:
            logger.error(f"获取提供商定价信息失败: {str(e)}")
            return jsonify({
                "error": "获取提供商成本策略失败"
            }), 500
    
    @require_auth
    def update_provider_pricing(self, provider_id: str):
        """更新指定提供商的定价配置"""
        try:
            provider_data = request.json
            if not provider_data:
                return jsonify({"error": "无效的提供商数据"}), 400
            
            pricing_service = self._get_pricing_service()
            # 重新加载配置以应用更改
            pricing_service.reload_config()
            
            return jsonify({"message": f"提供商 {provider_id} 的成本策略更新成功"})
            
        except Exception as e:
            logger.error(f"更新提供商定价配置失败: {str(e)}")
            return jsonify({
                'success': False,
                'error': f'更新提供商定价配置失败: {str(e)}'
            }), 500
    
    @require_auth
    def delete_provider_pricing(self, provider_id: str):
        """删除指定提供商的定价配置"""
        try:
            # 不允许删除默认提供商
            if provider_id == "default":
                return jsonify({"error": "不允许删除默认提供商"}), 400
            
            pricing_service = self._get_pricing_service()
            # 重新加载配置以应用更改
            pricing_service.reload_config()
            
            return jsonify({"message": f"提供商 {provider_id} 的成本策略删除成功"})
            
        except Exception as e:
            logger.error(f"删除提供商定价配置失败: {str(e)}")
            return jsonify({
                'success': False,
                'error': f'删除提供商定价配置失败: {str(e)}'
            }), 500
    
    @require_admin
    def reload_config(self):
        """重新加载定价配置"""
        try:
            pricing_service = self._get_pricing_service()
            pricing_service.reload_config()
            
            return jsonify({
                'success': True,
                'message': '定价配置重新加载成功'
            })
            
        except Exception as e:
            logger.error(f"重新加载定价配置失败: {str(e)}")
            return jsonify({
                'success': False,
                'error': f'重新加载定价配置失败: {str(e)}'
            }), 500