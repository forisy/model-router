"""对话控制器

处理AI模型对话相关的HTTP请求。
"""

import time
from typing import Dict, Any, List, Optional
from flask import Blueprint, request
from modules.presentation.base_controller import BaseController
from modules.middleware.api_key_middleware import require_api_key
from modules.middleware.middleware_manager import get_middleware_manager
from modules.middleware.middleware_registry import register_conversation_middlewares
from modules.middleware.base_middleware import MiddlewareContext



class ConversationController(BaseController):
    """对话控制器
    
    负责处理AI模型的对话、嵌入、图像生成等请求。
    支持多种API风格和动态路由注册。
    """
    
    def __init__(self):
        super().__init__()
        self.api_prefixes = ["/api/v1", "/api", "/admin"]
        self.registered_endpoints = set()
        self.route_config = None
        self.endpoint_styles = None
    
    def initialize(self, prefixes: Optional[List[str]] = None):
        """初始化控制器配置
        
        Args:
            prefixes: API前缀列表
        """
        if prefixes:
            self.api_prefixes = prefixes
        
        # 加载配置
        self.route_config = self._load_endpoint_config()
        self.endpoint_styles = self._load_endpoint_styles_config()
        
        # 初始化中间件
        self._initialize_middlewares()
        
        self.logger.info("对话控制器初始化完成")
    
    def _initialize_middlewares(self):
        """初始化中间件"""
        try:
            register_conversation_middlewares()
            self.middleware_manager = get_middleware_manager()
            self.logger.info("中间件初始化完成")
        except Exception as e:
            self.logger.error(f"中间件初始化失败: {str(e)}")
            raise
    
    def register_routes(self, blueprint: Blueprint):
        """注册对话相关路由
        
        动态注册所有配置的端点路由。
        """
        if not self.route_config:
            self.initialize()
        
        # 动态注册所有路由
        for capability, config in self.route_config.items():
            self._register_model_route(blueprint, capability, config, self.api_prefixes)
    
    def _load_endpoint_config(self) -> Dict[str, Any]:
        """从配置文件加载端点配置"""
        try:
            from modules.utils.config_manager import load_endpoints_config
            config = load_endpoints_config()
            return config.get('capabilities', {})
        except Exception as e:
            self.logger.error(f"加载端点配置失败: {str(e)}")
            return {}
    
    def _load_endpoint_styles_config(self) -> Dict[str, str]:
        """从配置文件加载端点风格配置"""
        try:
            from modules.utils.config_manager import load_endpoint_styles_config
            config = load_endpoint_styles_config()
            return config.get('endpoint_styles', {})
        except Exception as e:
            self.logger.error(f"加载端点风格配置失败: {str(e)}")
            # 返回默认配置
            return {
                "/chat/completions": "openai",
                "/messages": "anthropic",
                "/responses": "openai",
                "/v1beta/models/{model}:generateContent": "gemini",
                "/v1beta/models/{model}:streamGenerateContent": "gemini",
                "/embeddings": "openai",
                "/rerank": "openai",
                "/images/generations": "openai"
            }
    

    
    def _get_conversation_service(self):
        """获取对话应用服务"""
        from modules.core.container import get_service
        return get_service('conversation_app_service')
    
    def _register_model_route(self, blueprint: Blueprint, capability: str, route_config_dict: Dict[str, Any], prefixes: List[str]):
        """动态注册模型路由，支持多种API前缀"""
        if capability == 'chat':
            route_config_dict['urls'].append('/admin/chat/completions')
        
        for url in route_config_dict['urls']:
            # 为每个前缀注册路由
            for prefix in prefixes:
                full_url = f"{prefix}/{url.lstrip('/')}" if prefix and not url.startswith(f"{prefix}/") else url
                
                # 创建端点标识符
                endpoint_identifier = f"{route_config_dict['method']}_{full_url.replace('/', '_').replace('-', '_').strip('_')}"
                
                # 检查是否已注册此端点
                if endpoint_identifier in self.registered_endpoints:
                    self.logger.debug(f"端点已注册，跳过: {endpoint_identifier}")
                    continue
                
                # 创建路由处理器
                handler = self._create_route_handler(route_config_dict, url, prefixes)
                
                # 注册路由
                blueprint.route(full_url, methods=["POST"], endpoint=endpoint_identifier)(require_api_key(handler))
                self.registered_endpoints.add(endpoint_identifier)
                self.logger.info(f"注册路由: {full_url} -> {endpoint_identifier}")
    
    def _create_route_handler(self, config: Dict[str, Any], request_url: str, route_prefixes: List[str]):
        """创建路由处理器
        
        Args:
            config: 路由配置
            request_url: 请求URL
            route_prefixes: 路由前缀列表
            
        Returns:
            路由处理函数
        """
        def route_handler():
            return self._handle_model_request(config, request_url, route_prefixes)
        
        return route_handler
    
    def _handle_model_request(self, config: Dict[str, Any], request_url: str, route_prefixes: List[str]):
        """处理模型请求（使用中间件）
        
        Args:
            config: 路由配置
            request_url: 请求URL
            route_prefixes: 路由前缀列表
            
        Returns:
            处理结果
        """
        # 使用中间件处理请求
        try:
            # 创建处理器，将额外数据传递给核心处理器
            def enhanced_handler(context: MiddlewareContext):
                # 将配置数据添加到上下文
                context.set_shared_data('config', config)
                context.set_shared_data('request_url', request_url)
                context.set_shared_data('route_prefixes', route_prefixes)
                context.set_shared_data('start_time', time.time())
                return self._core_request_handler(context)
                
            response = self.middleware_manager.execute_with_middleware(
                request=request,
                handler=enhanced_handler,
                chain_name="conversation_chain"
            )
            return response
        except Exception as e:
            self.logger.error(f"中间件处理请求时发生错误: {str(e)}", exc_info=True)
            return self.error_response(f"Middleware error: {str(e)}", 500)
            
    def _core_request_handler(self, context: MiddlewareContext):
        """核心请求处理逻辑
        
        Args:
            context: 中间件上下文
            
        Returns:
            处理结果
        """
        # 从中间件上下文获取已处理的数据
        config = context.get_shared_data('config')
        request_url = context.get_shared_data('request_url')
        start_time = context.get_shared_data('start_time')
        
        # 获取中间件已验证和处理的请求数据
        data = context.get_shared_data('request_data', {})
        model_name = context.get_shared_data('model_name')
        
        # 获取中间件已检测的端点信息
        endpoint_path = context.get_shared_data('endpoint_path')
        endpoint_style = context.get_shared_data('endpoint_style')
        is_stream = context.get_shared_data('is_stream')
        request_size = context.get_shared_data('request_size', 0)
        
        self.logger.info(f"收到{config['description']}请求，模型: {model_name}, URL: {request_url}")

        # 模型名称验证已在中间件中完成，这里只需要确认
        if not model_name:
            self.logger.error("中间件验证失败：缺少模型名称")
            return self.error_response("Model validation failed", 500)
        
        self.logger.info(
            f"转发{config['description']}请求到模型服务: {model_name}, "
            f"使用方法: {config['method']}, 端点路径: {endpoint_path}, "
            f"端点风格: {endpoint_style}, 流式响应: {is_stream}, "
            f"请求大小: {request_size} 字节"
        )
        
        # 调用对话应用服务方法
        conversation_service = self._get_conversation_service()
        result = getattr(conversation_service, config['method'])(model_name, data)
        
        # 记录处理时间
        process_time = time.time() - start_time
        self.logger.info(f"请求处理完成，耗时: {process_time:.4f}秒")
        
        return result