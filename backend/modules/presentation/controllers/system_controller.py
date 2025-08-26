"""系统控制器

处理系统监控和管理相关的HTTP请求。
"""

import psutil
import platform
import datetime
import os
from flask import Blueprint, request
from modules.presentation.base_controller import BaseController
from modules.middleware.auth_middleware import require_admin, require_auth
from modules.middleware.middleware_manager import get_middleware_manager
from modules.middleware.middleware_registry import register_conversation_middlewares
from modules.middleware.base_middleware import MiddlewareContext


class SystemController(BaseController):
    """系统控制器
    
    负责处理系统信息查询、健康检查等操作。
    """
    
    def __init__(self):
        super().__init__()
        self._initialize_middlewares()
    
    def _initialize_middlewares(self):
        """初始化中间件"""
        try:
            register_conversation_middlewares()
            self.middleware_manager = get_middleware_manager()
            self.logger.info("系统控制器中间件初始化完成")
        except Exception as e:
            self.logger.error(f"系统控制器中间件初始化失败: {str(e)}")
            raise
    
    def register_routes(self, blueprint: Blueprint):
        """注册系统相关路由"""
        blueprint.route('/api/admin/system_info', methods=['GET'])(require_auth(self._get_system_info))
        blueprint.route('/api/admin/health', methods=['GET'])(self._health_check_with_middleware)
        blueprint.route('/api/admin/models/status', methods=['GET'])(require_auth(self._get_models_status))
    
    def _get_system_info(self):
        """获取系统信息"""
        def handler():
            self.logger.info("获取系统信息")
            
            # 获取CPU信息
            cpu_percent = psutil.cpu_percent(interval=1)
            cpu_count = psutil.cpu_count(logical=True)
            
            # 获取内存信息
            memory_info = psutil.virtual_memory()
            memory_total = round(memory_info.total / (1024**3), 2)  # GB
            memory_available = round(memory_info.available / (1024**3), 2)  # GB
            memory_percent = memory_info.percent
            
            # 获取磁盘信息
            if platform.system() != 'Windows':
                disk_info = psutil.disk_usage('/')
            else:
                # 在Windows上尝试获取系统盘信息
                disk_info = psutil.disk_usage('C:\\') if os.path.exists('C:\\') else psutil.disk_usage(os.getcwd())
            
            disk_total = round(disk_info.total / (1024**3), 2)  # GB
            disk_used = round(disk_info.used / (1024**3), 2)    # GB
            disk_percent = disk_info.percent
            
            # 获取网络信息
            net_io = psutil.net_io_counters()
            bytes_sent = round(net_io.bytes_sent / (1024**2), 2)  # MB
            bytes_recv = round(net_io.bytes_recv / (1024**2), 2)  # MB
            
            # 获取系统启动时间
            boot_time_timestamp = psutil.boot_time()
            boot_time = datetime.datetime.fromtimestamp(boot_time_timestamp)
            
            # 获取当前时间
            current_time = datetime.datetime.now()
            
            # 计算运行时间
            uptime = current_time - boot_time
            uptime_str = str(uptime).split('.')[0]  # 移除微秒部分
            
            # 获取Python进程信息
            current_process = psutil.Process()
            process_memory = round(current_process.memory_info().rss / (1024**2), 2)  # MB
            process_cpu = current_process.cpu_percent()
            
            system_info = {
                # CPU信息 - 前端期望的字段名
                "cpu_percent": cpu_percent,
                "cpu_count": cpu_count,
                
                # 内存信息 - 前端期望的字段名
                "memory_percent": memory_percent,
                "memory_total_gb": memory_total,
                "memory_available_gb": memory_available,
                
                # 磁盘信息 - 前端期望的字段名
                "disk_percent": disk_percent,
                "disk_total_gb": disk_total,
                "disk_used_gb": disk_used,
                
                # 网络信息 - 前端期望的字段名
                "network_bytes_sent_mb": bytes_sent,
                "network_bytes_recv_mb": bytes_recv,
                
                # 系统信息 - 前端期望的字段名
                "os_system": platform.system(),
                "os_release": platform.release(),
                "python_version": platform.python_version(),
                "boot_time": boot_time.strftime("%Y-%m-%d %H:%M:%S"),
                "uptime": uptime_str,
                "current_time": current_time.strftime("%Y-%m-%d %H:%M:%S"),
                
                # 进程信息
                "process_memory_mb": process_memory,
                "process_cpu_percent": process_cpu,
                "process_pid": current_process.pid
            }
            
            return system_info
        
        return self.handle_request(handler)
    
    def _health_check_with_middleware(self):
        """使用中间件的健康检查"""
        try:
            # 创建处理器
            def enhanced_handler(context: MiddlewareContext):
                return self._core_health_check(context)
                
            response = self.middleware_manager.execute_with_middleware(
                request=request,
                handler=enhanced_handler,
                chain_name="health_chain"
            )
            return response
        except Exception as e:
            self.logger.error(f"中间件处理健康检查请求时发生错误: {str(e)}", exc_info=True)
            return self.error_response(f"Middleware error: {str(e)}", 500)
    
    def _core_health_check(self, context: MiddlewareContext):
        """核心健康检查逻辑"""
        from flask import jsonify
        
        # 检查基本系统状态
        cpu_percent = psutil.cpu_percent(interval=0.1)
        memory_info = psutil.virtual_memory()
        
        # 检查模型管理器状态
        try:
            model_manager = self.get_service('model_manager')
            models_count = len(model_manager.get_models_info().get('data', []))
            models_healthy = True
        except Exception as e:
            self.logger.warning(f"模型管理器健康检查失败: {str(e)}")
            models_count = 0
            models_healthy = False
        
        # 判断整体健康状态
        is_healthy = (
            cpu_percent < 90 and  # CPU使用率低于90%
            memory_info.percent < 90 and  # 内存使用率低于90%
            models_healthy  # 模型管理器正常
        )
        
        health_status = {
            "status": "healthy" if is_healthy else "unhealthy",
            "timestamp": datetime.datetime.now().isoformat(),
            "checks": {
                "cpu": {
                    "status": "ok" if cpu_percent < 90 else "warning",
                    "usage_percent": cpu_percent
                },
                "memory": {
                    "status": "ok" if memory_info.percent < 90 else "warning",
                    "usage_percent": memory_info.percent
                },
                "models": {
                    "status": "ok" if models_healthy else "error",
                    "count": models_count
                }
            }
        }
        
        status_code = 200 if is_healthy else 503
        response = jsonify(health_status)
        response.status_code = status_code
        return response
    
    def _health_check(self):
        """健康检查"""
        def handler():
            # 检查基本系统状态
            cpu_percent = psutil.cpu_percent(interval=0.1)
            memory_info = psutil.virtual_memory()
            
            # 检查模型管理器状态
            try:
                model_manager = self.get_service('model_manager')
                models_count = len(model_manager.get_models_info().get('data', []))
                models_healthy = True
            except Exception as e:
                self.logger.warning(f"模型管理器健康检查失败: {str(e)}")
                models_count = 0
                models_healthy = False
            
            # 判断整体健康状态
            is_healthy = (
                cpu_percent < 90 and  # CPU使用率低于90%
                memory_info.percent < 90 and  # 内存使用率低于90%
                models_healthy  # 模型管理器正常
            )
            
            health_status = {
                "status": "healthy" if is_healthy else "unhealthy",
                "timestamp": datetime.datetime.now().isoformat(),
                "checks": {
                    "cpu": {
                        "status": "ok" if cpu_percent < 90 else "warning",
                        "usage_percent": cpu_percent
                    },
                    "memory": {
                        "status": "ok" if memory_info.percent < 90 else "warning",
                        "usage_percent": memory_info.percent
                    },
                    "models": {
                        "status": "ok" if models_healthy else "error",
                        "count": models_count
                    }
                }
            }
            
            status_code = 200 if is_healthy else 503
            return health_status, status_code
        
        return self.handle_request(handler)
    
    def _get_models_status(self):
        """获取模型状态信息"""
        def handler():
            model_manager = self.get_service('model_manager')
            
            # 获取模型信息
            models_info = model_manager.get_models_info()
            total_models = len(models_info.get('data', []))
            enabled_models = len([m for m in models_info.get('data', []) if m.get('enabled', False)])
            
            # 获取提供商信息
            providers_info = {}
            for model in models_info.get('data', []):
                provider = model.get('provider', 'unknown')
                if provider not in providers_info:
                    providers_info[provider] = {'total': 0, 'enabled': 0}
                providers_info[provider]['total'] += 1
                if model.get('enabled', False):
                    providers_info[provider]['enabled'] += 1
            
            # 获取虚拟模型信息
            try:
                virtual_models = model_manager.virtual_model_manager.get_all_virtual_models()
                virtual_total = len(virtual_models)
                virtual_enabled = len([vm for vm in virtual_models if vm.get('enabled', False)])
            except Exception as e:
                self.logger.warning(f"获取虚拟模型信息失败: {str(e)}")
                virtual_total = 0
                virtual_enabled = 0
            
            models_status = {
                "models": {
                    "total": total_models,
                    "enabled": enabled_models,
                    "disabled": total_models - enabled_models
                },
                "virtual_models": {
                    "total": virtual_total,
                    "enabled": virtual_enabled,
                    "disabled": virtual_total - virtual_enabled
                },
                "providers": providers_info,
                "last_updated": datetime.datetime.now().isoformat()
            }
            
            return models_status
        
        return self.handle_request(handler)