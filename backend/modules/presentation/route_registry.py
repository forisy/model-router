"""路由注册器

统一管理所有控制器的路由注册。
"""

import logging
from flask import Flask, Blueprint
from typing import Dict, Any, List, Optional

# 导入所有控制器
from modules.presentation.controllers.auth_controller import AuthController
from modules.presentation.controllers.api_key_controller import ApiKeyController
from modules.presentation.controllers.conversation_controller import ConversationController
from modules.presentation.controllers.system_controller import SystemController
from modules.presentation.controllers.config_controller import ConfigController
from modules.presentation.controllers.model_controller import ModelController
from modules.presentation.controllers.usage_controller import UsageController
from modules.presentation.controllers.pricing_controller import PricingController
from modules.presentation.controllers.virtual_model_controller import VirtualModelController
from modules.presentation.controllers.provider_controller import ProviderController
from modules.presentation.controllers.provider_api_key_pool_controller import ProviderApiKeyPoolController
from modules.utils.global_logger import get_logger

class RouteRegistry:
    """路由注册器
    
    负责统一管理和注册所有控制器的路由。
    """
    
    def __init__(self):
        self.logger = get_logger(f'presentation.{self.__class__.__name__}')
        self.controllers = {}
        self.blueprints = {}
        self._initialize_controllers()
        self._initialize_blueprints()
    
    def _initialize_controllers(self):
        """初始化所有控制器"""
        self.controllers = {
            'auth': AuthController(),
            'api_key': ApiKeyController(),
            'conversation': ConversationController(),
            'system': SystemController(),
            'config': ConfigController(),
            'model': ModelController(),
            'usage': UsageController(),
            'pricing': PricingController(),
            'virtual_model': VirtualModelController(),
            'provider': ProviderController(),
            'provider_api_key_pool': ProviderApiKeyPoolController()
        }
        self.logger.info("控制器初始化完成")
    
    def _initialize_blueprints(self):
        """初始化所有Blueprint"""
        self.blueprints = {
            'auth': Blueprint('auth', __name__),
            'api_key': Blueprint('api_key', __name__),
            'conversation': Blueprint('conversation', __name__),
            'system': Blueprint('system', __name__),
            'config': Blueprint('config', __name__),
            'model': Blueprint('model', __name__),
            'usage': Blueprint('usage', __name__),
            'pricing': Blueprint('pricing', __name__),
            'virtual_model': Blueprint('virtual_model', __name__),
            'provider': Blueprint('provider', __name__),
            'provider_api_key_pool': Blueprint('provider_api_key_pool', __name__)
        }
        self.logger.info("Blueprint初始化完成")
    
    def register_all_routes(self, app: Flask, conversation_prefixes: Optional[List[str]] = None):
        """注册所有路由到Flask应用
        
        Args:
            app: Flask应用实例
            conversation_prefixes: 对话路由的API前缀列表
        """
        try:
            # 初始化对话控制器（如果需要特殊配置）
            if conversation_prefixes:
                self.controllers['conversation'].initialize(conversation_prefixes)
            
            # 注册所有控制器的路由到对应的Blueprint
            for controller_name, controller in self.controllers.items():
                blueprint = self.blueprints[controller_name]
                controller.register_routes(blueprint)
                self.logger.info(f"注册 {controller_name} 控制器路由完成")
            
            # 将所有Blueprint注册到Flask应用
            for blueprint_name, blueprint in self.blueprints.items():
                app.register_blueprint(blueprint)
                self.logger.info(f"注册 {blueprint_name} Blueprint完成")
            
            self.logger.info("所有路由注册完成")
            
        except Exception as e:
            self.logger.error(f"路由注册失败: {str(e)}")
            raise
    
    def get_controller(self, controller_name: str):
        """获取指定的控制器实例
        
        Args:
            controller_name: 控制器名称
            
        Returns:
            控制器实例
        """
        return self.controllers.get(controller_name)
    
    def get_blueprint(self, blueprint_name: str) -> Blueprint:
        """获取指定的Blueprint实例
        
        Args:
            blueprint_name: Blueprint名称
            
        Returns:
            Blueprint实例
        """
        return self.blueprints.get(blueprint_name)
    
    def get_registered_routes_info(self) -> Dict[str, List[str]]:
        """获取已注册路由的信息
        
        Returns:
            路由信息字典
        """
        routes_info = {}
        
        for blueprint_name, blueprint in self.blueprints.items():
            routes = []
            for rule in blueprint.url_map.iter_rules():
                routes.append({
                    'endpoint': rule.endpoint,
                    'methods': list(rule.methods),
                    'rule': rule.rule
                })
            routes_info[blueprint_name] = routes
        
        return routes_info


def register_presentation_routes(app: Flask, conversation_prefixes: Optional[List[str]] = None):
    """注册Presentation层的所有路由
    
    这是一个便捷函数，用于在应用初始化时注册所有路由。
    
    Args:
        app: Flask应用实例
        conversation_prefixes: 对话路由的API前缀列表
    """
    # 在这里创建路由注册器实例，确保服务已经初始化
    route_registry = RouteRegistry()
    route_registry.register_all_routes(app, conversation_prefixes)


def get_route_registry() -> RouteRegistry:
    """获取全局路由注册器实例
    
    Returns:
        路由注册器实例
    """
    return route_registry