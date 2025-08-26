"""应用入口点 - 重构版本"""

import sys
import os
import time
import logging
import threading
import psutil
import gc
from typing import Optional, Dict, Any
from datetime import datetime

# Add the project root to the sys.path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Flask imports
from flask import Flask, jsonify, request
from flask_cors import CORS

# Watchdog imports
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

# Project imports
from modules.utils.path_manager import path_manager
from modules.core.service_factory import service_factory
from modules.presentation.route_registry import register_presentation_routes
from modules.middleware import get_middleware_manager, register_conversation_middlewares
from modules.middleware.base_middleware import MiddlewareContext

# Lazy imports for better startup performance
# These will be imported when needed
# from modules.models import ModelManager, ModelService, ModelSyncService
import modules.auth.strategies

# 应用配置常量
DEFAULT_HOST = '0.0.0.0'
DEFAULT_PORT = 5000
MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB
CONFIG_CHECK_INTERVAL = 1.0  # 秒
PERFORMANCE_MONITOR_INTERVAL = 30  # 性能监控间隔（秒）
MEMORY_THRESHOLD_MB = 500  # 内存使用阈值（MB）


def setup_logging() -> logging.Logger:
    """配置应用日志，支持request_id格式化"""
    from modules.utils.global_logger import configure_app_logging, get_logger
    from modules.utils.request_id_manager import request_id_manager
    
    flask_env = os.environ.get('FLASK_ENV', 'development')
    log_level = logging.DEBUG if flask_env == 'development' else logging.INFO
    
    # 配置全局日志
    configure_app_logging(log_level)
    
    # 初始化应用级别的request_id
    app_request_id = request_id_manager.get_app_request_id()
    
    # 获取应用日志器
    logger = get_logger('app')
    logger.info(f"应用启动，初始化request_id: {app_request_id}")
    
    return logger


# 初始化日志
logger = setup_logging()


class AppPerformanceMonitor:
    """应用性能监控器"""
    
    def __init__(self):
        self.start_time = time.time()
        self.performance_data = {
            'requests_count': 0,
            'memory_usage': [],
            'cpu_usage': [],
            'response_times': []
        }
        self._monitoring_active = False
        self._monitor_thread = None
    
    @staticmethod
    def monitor_startup_time(func):
        """装饰器：监控应用启动时间"""
        def wrapper(*args, **kwargs):
            start_time = time.time()
            try:
                result = func(*args, **kwargs)
                execution_time = time.time() - start_time
                logger.info(f"应用组件 {func.__name__} 初始化耗时: {execution_time:.4f}秒")
                return result
            except Exception as e:
                execution_time = time.time() - start_time
                logger.error(f"应用组件 {func.__name__} 初始化失败，耗时: {execution_time:.4f}秒，错误: {str(e)}")
                raise
        return wrapper
    
    def get_memory_usage(self) -> Dict[str, float]:
        """获取内存使用情况"""
        try:
            process = psutil.Process()
            memory_info = process.memory_info()
            return {
                'rss_mb': memory_info.rss / 1024 / 1024,  # 物理内存
                'vms_mb': memory_info.vms / 1024 / 1024,  # 虚拟内存
                'percent': process.memory_percent()
            }
        except Exception as e:
            logger.warning(f"获取内存使用情况失败: {str(e)}")
            return {'rss_mb': 0, 'vms_mb': 0, 'percent': 0}
    
    def get_cpu_usage(self) -> float:
        """获取CPU使用率"""
        try:
            return psutil.Process().cpu_percent()
        except Exception as e:
            logger.warning(f"获取CPU使用率失败: {str(e)}")
            return 0.0
    
    def check_memory_threshold(self) -> bool:
        """检查内存使用是否超过阈值"""
        memory_info = self.get_memory_usage()
        rss_mb = memory_info.get('rss_mb', 0)
        
        if rss_mb > MEMORY_THRESHOLD_MB:
            logger.warning(f"内存使用超过阈值: {rss_mb:.2f}MB > {MEMORY_THRESHOLD_MB}MB")
            return True
        return False
    
    def optimize_memory(self) -> None:
        """内存优化"""
        try:
            # 强制垃圾回收
            collected = gc.collect()
            logger.info(f"垃圾回收完成，回收对象数: {collected}")
            
            # 记录优化后的内存使用
            memory_info = self.get_memory_usage()
            logger.info(f"内存优化后使用情况: {memory_info['rss_mb']:.2f}MB")
            
        except Exception as e:
            logger.error(f"内存优化失败: {str(e)}")
    
    def start_monitoring(self) -> None:
        """启动性能监控"""
        if self._monitoring_active:
            return
            
        self._monitoring_active = True
        self._monitor_thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self._monitor_thread.start()
        logger.info("性能监控已启动")
    
    def stop_monitoring(self) -> None:
        """停止性能监控"""
        self._monitoring_active = False
        if self._monitor_thread:
            self._monitor_thread.join(timeout=5)
        logger.info("性能监控已停止")
    
    def _monitor_loop(self) -> None:
        """监控循环"""
        while self._monitoring_active:
            try:
                # 收集性能数据
                memory_info = self.get_memory_usage()
                cpu_usage = self.get_cpu_usage()
                
                # 存储数据（保留最近100个数据点）
                self.performance_data['memory_usage'].append({
                    'timestamp': datetime.now().isoformat(),
                    'rss_mb': memory_info['rss_mb'],
                    'percent': memory_info['percent']
                })
                
                self.performance_data['cpu_usage'].append({
                    'timestamp': datetime.now().isoformat(),
                    'percent': cpu_usage
                })
                
                # 限制数据点数量
                if len(self.performance_data['memory_usage']) > 100:
                    self.performance_data['memory_usage'] = self.performance_data['memory_usage'][-100:]
                if len(self.performance_data['cpu_usage']) > 100:
                    self.performance_data['cpu_usage'] = self.performance_data['cpu_usage'][-100:]
                
                # 检查内存阈值
                if self.check_memory_threshold():
                    self.optimize_memory()
                
                time.sleep(PERFORMANCE_MONITOR_INTERVAL)
                
            except Exception as e:
                logger.error(f"性能监控循环出错: {str(e)}")
                time.sleep(PERFORMANCE_MONITOR_INTERVAL)
    
    def get_performance_stats(self) -> Dict[str, Any]:
        """获取性能统计信息"""
        uptime = time.time() - self.start_time
        memory_info = self.get_memory_usage()
        cpu_usage = self.get_cpu_usage()
        
        return {
            'uptime_seconds': uptime,
            'uptime_formatted': f"{int(uptime // 3600)}h {int((uptime % 3600) // 60)}m {int(uptime % 60)}s",
            'current_memory': memory_info,
            'current_cpu': cpu_usage,
            'requests_count': self.performance_data['requests_count'],
            'memory_history': self.performance_data['memory_usage'][-10:],  # 最近10个数据点
            'cpu_history': self.performance_data['cpu_usage'][-10:],
            'avg_response_time': sum(self.performance_data['response_times'][-100:]) / max(len(self.performance_data['response_times'][-100:]), 1)
        }
    
    def record_request(self, response_time: float) -> None:
        """记录请求信息"""
        self.performance_data['requests_count'] += 1
        self.performance_data['response_times'].append(response_time)
        
        # 限制响应时间数据点数量
        if len(self.performance_data['response_times']) > 1000:
            self.performance_data['response_times'] = self.performance_data['response_times'][-1000:]


def create_app(config: Optional[dict] = None) -> Flask:
    """创建Flask应用
    
    Args:
        config: 可选的配置字典，用于覆盖默认配置
    
    Returns:
        配置好的Flask应用实例
    """
    app = Flask(__name__)
    
    # 基础配置
    app.config['MAX_CONTENT_LENGTH'] = MAX_CONTENT_LENGTH
    
    # 根据环境变量配置 Flask 应用
    flask_env = os.environ.get('FLASK_ENV', 'development')
    is_production = flask_env == 'production'
    
    # 环境相关配置
    app.config.update({
        'DEBUG': not is_production,
        'TESTING': False,
        'PROPAGATE_EXCEPTIONS': is_production,
        'ENV': flask_env
    })
    
    # 优化流式响应的配置
    # 禁用模板和响应的自动缓冲，确保流式响应能及时发送
    app.config['JSONIFY_PRETTYPRINT_REGULAR'] = False
    
    # 应用自定义配置
    if config:
        app.config.update(config)
    
    logger.info(f"Flask应用创建完成，环境: {flask_env}, 调试模式: {app.config['DEBUG']}")
    return app


@AppPerformanceMonitor.monitor_startup_time
def init_app_components(app: Flask) -> tuple:
    """初始化应用组件
    
    Args:
        app: Flask应用实例
    
    Returns:
        tuple: (model_manager, model_service, model_sync_service)
    
    Raises:
        Exception: 当组件初始化失败时
    """
    start_time = time.time()
    
    try:
        # 使用服务工厂初始化所有服务
        db_path = f'sqlite:///{path_manager.db_path}'
        logger.info(f"开始初始化服务，数据库路径: {db_path}")
        
        service_factory.initialize_services(db_path=db_path)
        
        # 从服务工厂获取服务实例
        model_manager = service_factory.get_model_manager()
        model_service = service_factory.get_model_service()
        model_sync_service = service_factory.get_model_sync_service()
        conversation_app_service = service_factory.get_conversation_service()
        
        logger.info("核心服务初始化完成")
        
        # 初始化API密钥中间件（使用懒加载）
        _init_middleware()
        
        # 初始化对话中间件
        register_conversation_middlewares()
        logger.info("对话中间件初始化完成")
        
        # 注册Presentation层的所有路由
        _register_routes(app)
        
        # 启动同步服务
        if model_sync_service:
            model_sync_service.start()
            logger.info("模型同步服务启动完成")
        
        total_time = time.time() - start_time
        logger.info(f"应用组件初始化完成，总耗时: {total_time:.4f}秒")
        
        return model_manager, model_service, model_sync_service
    
    except Exception as e:
        total_time = time.time() - start_time
        logger.error(f"应用组件初始化失败，总耗时: {total_time:.4f}秒，错误: {str(e)}")
        logger.exception("详细错误信息:")
        raise


def _init_middleware() -> None:
    """初始化中间件（懒加载）"""
    middleware_configs = [
        {
            'name': 'API密钥中间件',
            'module': 'modules.middleware',
            'function': 'init_api_key_middleware',
            'critical': True  # 生产环境必需
        }
    ]
    
    for config in middleware_configs:
        max_retries = 3
        retry_delay = 1.0
        
        for attempt in range(max_retries):
            try:
                module = __import__(config['module'], fromlist=[config['function']])
                init_func = getattr(module, config['function'])
                init_func()
                logger.info(f"{config['name']}初始化成功")
                break
                
            except ImportError as e:
                logger.warning(f"{config['name']}模块导入失败 (尝试 {attempt + 1}/{max_retries}): {str(e)}")
                if attempt == max_retries - 1:
                    if config.get('critical') and os.environ.get('FLASK_ENV') == 'production':
                        raise RuntimeError(f"{config['name']}初始化失败，生产环境必需: {str(e)}")
                    logger.error(f"{config['name']}初始化最终失败: {str(e)}")
                    
            except AttributeError as e:
                logger.error(f"{config['name']}函数不存在: {str(e)}")
                if config.get('critical') and os.environ.get('FLASK_ENV') == 'production':
                    raise
                break
                
            except Exception as e:
                logger.error(f"{config['name']}初始化失败 (尝试 {attempt + 1}/{max_retries}): {str(e)}")
                if attempt == max_retries - 1:
                    if config.get('critical') and os.environ.get('FLASK_ENV') == 'production':
                        raise
                    logger.error(f"{config['name']}初始化最终失败: {str(e)}")
            
            # 等待后重试
            if attempt < max_retries - 1:
                logger.info(f"等待 {retry_delay} 秒后重试...")
                time.sleep(retry_delay)
                retry_delay *= 2  # 指数退避


def _register_routes(app: Flask) -> None:
    """注册应用路由"""
    max_retries = 3
    retry_delay = 1.0
    
    for attempt in range(max_retries):
        try:
            # 获取对话路由的API前缀配置（可以从配置文件读取）
            conversation_prefixes = ["/api", "/admin"]
            register_presentation_routes(app, conversation_prefixes)
            logger.info("Presentation层路由注册完成")
            return
            
        except ImportError as e:
            logger.error(f"路由模块导入失败 (尝试 {attempt + 1}/{max_retries}): {str(e)}")
            if attempt == max_retries - 1:
                raise RuntimeError(f"路由模块导入失败，已重试 {max_retries} 次: {str(e)}")
                
        except AttributeError as e:
            logger.error(f"路由注册函数不存在 (尝试 {attempt + 1}/{max_retries}): {str(e)}")
            if attempt == max_retries - 1:
                raise RuntimeError(f"路由注册函数不存在，已重试 {max_retries} 次: {str(e)}")
                
        except Exception as e:
            logger.error(f"路由注册失败 (尝试 {attempt + 1}/{max_retries}): {str(e)}")
            if attempt == max_retries - 1:
                raise RuntimeError(f"路由注册失败，已重试 {max_retries} 次: {str(e)}")
        
        # 等待后重试
        if attempt < max_retries - 1:
            logger.info(f"等待 {retry_delay} 秒后重试...")
            time.sleep(retry_delay)
            retry_delay *= 2  # 指数退避


# 初始化性能监控
performance_monitor = AppPerformanceMonitor()

app = create_app()
model_manager, model_service, model_sync_service = init_app_components(app)


@app.route('/')
def index():
    return 'Model Router Backend is running!'


def _execute_with_middleware(handler_func, chain_name='conversation_chain'):
    """使用中间件链执行处理函数"""
    from flask import request as flask_request
    
    try:
        # 获取中间件管理器
        middleware_manager = get_middleware_manager()
        
        # 定义业务处理函数
        def business_handler(context):
            return handler_func()
            
        # 使用中间件管理器执行请求处理
        return middleware_manager.execute_with_middleware(
            request=flask_request,
            handler=business_handler,
            chain_name=chain_name
        )
        
    except Exception as e:
        logger.error(f"中间件执行失败: {str(e)}")
        # 如果中间件失败，直接执行处理函数
        return handler_func()


@app.route('/health')
def health_check():
    """健康检查端点"""
    def _health_check_handler():
        from flask import g
        
        # 获取request_id
        request_id = getattr(g, 'request_id', 'N/A')
        
        try:
            logger.debug(f"[{request_id}] 开始执行健康检查")
            
            health_status = {
                "status": "healthy",
                "timestamp": time.time(),
                "version": "1.0.0",
                "environment": os.environ.get('FLASK_ENV', 'development'),
                "uptime": time.time() - performance_monitor.start_time,
                "memory": performance_monitor.get_memory_usage(),
                "cpu": performance_monitor.get_cpu_usage()
            }
            
            # 检查内存使用是否正常
            memory_info = health_status["memory"]
            if memory_info.get('rss_mb', 0) > MEMORY_THRESHOLD_MB * 1.5:  # 1.5倍阈值为警告
                health_status["status"] = "warning"
                health_status["warnings"] = ["High memory usage detected"]
                logger.warning(f"[{request_id}] 健康检查发现内存使用过高: {memory_info.get('rss_mb', 0)}MB")
            
            logger.debug(f"[{request_id}] 健康检查完成，状态: {health_status['status']}")
            return jsonify(health_status)
            
        except Exception as e:
            logger.error(f"[{request_id}] 健康检查失败: {str(e)}")
            logger.exception(f"[{request_id}] 健康检查详细错误信息:")
            return jsonify({
                "status": "unhealthy",
                "timestamp": time.time(),
                "error": str(e)
            }), 500
    
    return _execute_with_middleware(_health_check_handler, 'health_chain')


@app.route('/ready')
def readiness_check():
    """就绪检查端点"""
    from flask import g
    
    # 获取request_id
    request_id = getattr(g, 'request_id', 'N/A')
    
    try:
        logger.debug(f"[{request_id}] 开始执行就绪检查")
        
        checks = {
            "database": _check_database_connection(),
            "config": _check_config_availability(),
            "services": _check_services_status(),
            "memory": _check_memory_status()
        }
        
        # 记录各项检查结果
        for check_name, check_result in checks.items():
            status = "通过" if check_result else "失败"
            logger.debug(f"[{request_id}] 就绪检查 - {check_name}: {status}")
        
        all_ready = all(checks.values())
        status_code = 200 if all_ready else 503
        
        if not all_ready:
            failed_checks = [name for name, result in checks.items() if not result]
            logger.warning(f"[{request_id}] 就绪检查失败，未通过的检查项: {', '.join(failed_checks)}")
        else:
            logger.debug(f"[{request_id}] 就绪检查全部通过")
        
        return jsonify({
            "status": "ready" if all_ready else "not_ready",
            "timestamp": time.time(),
            "checks": checks
        }), status_code
        
    except Exception as e:
        logger.error(f"就绪检查失败: {str(e)}")
        return jsonify({
            "status": "error",
            "timestamp": time.time(),
            "error": str(e)
        }), 500


def _check_database_connection() -> bool:
    """检查数据库连接"""
    try:
        # 这里应该检查实际的数据库连接
        # 暂时返回True，实际实现时需要根据具体数据库进行检查
        return True
    except Exception as e:
        logger.warning(f"数据库连接检查失败: {str(e)}")
        return False


def _check_config_availability() -> bool:
    """检查配置文件可用性"""
    try:
        config_path = path_manager.config_file
        return config_path.exists() and config_path.is_file()
    except Exception as e:
        logger.warning(f"配置文件检查失败: {str(e)}")
        return False


def _check_services_status() -> bool:
    """检查关键服务状态"""
    try:
        # 检查模型管理器和同步服务是否正常
        return (model_manager is not None and 
                model_sync_service is not None and 
                hasattr(model_sync_service, 'is_running'))
    except Exception as e:
        logger.warning(f"服务状态检查失败: {str(e)}")
        return False


def _check_memory_status() -> bool:
    """检查内存状态"""
    try:
        memory_info = performance_monitor.get_memory_usage()
        return memory_info.get('rss_mb', 0) < MEMORY_THRESHOLD_MB * 2  # 2倍阈值为不可用
    except Exception as e:
        logger.warning(f"内存状态检查失败: {str(e)}")
        return False


@app.route('/performance')
def performance_stats():
    """性能统计端点"""
    from flask import g
    
    # 获取request_id
    request_id = getattr(g, 'request_id', 'N/A')
    
    try:
        logger.debug(f"[{request_id}] 开始获取性能统计数据")
        
        stats = performance_monitor.get_performance_stats()
        
        # 记录关键性能指标
        if stats:
            memory_mb = stats.get('memory', {}).get('rss_mb', 0)
            cpu_percent = stats.get('cpu_percent', 0)
            uptime = stats.get('uptime', 0)
            logger.debug(
                f"[{request_id}] 性能统计获取成功 - "
                f"内存: {memory_mb:.1f}MB, CPU: {cpu_percent:.1f}%, 运行时间: {uptime:.1f}s"
            )
        
        return jsonify({
            "status": "success",
            "data": stats
        })
    except Exception as e:
        logger.error(f"[{request_id}] 获取性能统计失败: {str(e)}")
        logger.exception(f"[{request_id}] 性能统计详细错误信息:")
        return jsonify({
            "status": "error",
            "message": str(e)
        }), 500


@app.before_request
def before_request():
    """请求前处理"""
    from flask import g
    
    # 记录请求开始时间
    request.start_time = time.time()
    
    # 获取request_id（如果中间件已设置）
    request_id = getattr(g, 'request_id', 'N/A')
    
    # 记录请求开始日志
    logger.debug(
        f"[{request_id}] Flask请求开始处理 - "
        f"{request.method} {request.path} | "
        f"IP: {request.remote_addr} | "
        f"Content-Length: {request.content_length or 0}"
    )


@app.after_request
def after_request(response):
    """请求后处理"""
    from flask import g
    
    # 获取request_id
    request_id = getattr(g, 'request_id', 'N/A')
    
    if hasattr(request, 'start_time'):
        response_time = time.time() - request.start_time
        performance_monitor.record_request(response_time)
        
        # 记录请求完成日志
        logger.debug(
            f"[{request_id}] Flask请求处理完成 - "
            f"状态: {response.status_code} | "
            f"耗时: {response_time:.3f}s | "
            f"Content-Type: {response.content_type or 'unknown'}"
        )
        
        # 性能警告
        if response_time > 30:
            logger.warning(
                f"[{request_id}] Flask请求处理时间过长: {response_time:.3f}s - "
                f"{request.method} {request.path}"
            )
    
    return response


class ConfigFileEventHandler(FileSystemEventHandler):
    """配置文件变更监控处理器"""
    
    def __init__(self, model_manager, model_sync_service):
        super().__init__()
        self.model_manager = model_manager
        self.model_sync_service = model_sync_service
        self._last_modified = {}
        self._debounce_interval = 1.0  # 防抖间隔（秒）
        
    def on_modified(self, event):
        """处理文件修改事件"""
        if event.is_directory:
            return
            
        filename = os.path.basename(event.src_path)
        if filename != 'config.json':
            return
            
        # 防抖处理：避免短时间内多次触发
        current_time = time.time()
        if self._should_debounce(event.src_path, current_time):
            return
            
        logger.info(f"检测到配置文件变更: {event.src_path}")
        self._handle_config_change(event.src_path, current_time)
        
    def _should_debounce(self, file_path: str, current_time: float) -> bool:
        """检查是否应该进行防抖处理"""
        last_time = self._last_modified.get(file_path, 0)
        if current_time - last_time < self._debounce_interval:
            logger.debug(f"配置文件变更被防抖过滤: {file_path}")
            return True
        return False
        
    def _handle_config_change(self, file_path: str, current_time: float) -> None:
        """处理配置文件变更"""
        start_time = time.time()
        self._last_modified[file_path] = current_time
        
        try:
            # 获取修改前的提供商配置
            old_providers = getattr(self.model_manager, 'raw_providers', {}).copy()
            
            # 重新加载配置
            self.model_manager.reload()
            logger.info("配置重新加载成功")
            
            # 获取修改后的提供商配置
            new_providers = getattr(self.model_manager, 'raw_providers', {})
            
            # 检查提供商配置是否发生了变化
            if self._providers_changed(old_providers, new_providers):
                logger.info("检测到提供商配置变更，触发模型同步...")
                self._trigger_model_sync(start_time)
            else:
                logger.info("未检测到提供商配置变更")
                
        except Exception as e:
            elapsed_time = time.time() - start_time
            logger.error(f"配置变更处理失败，耗时: {elapsed_time:.4f}秒，错误: {str(e)}")
            logger.exception("详细错误信息:")
            
    def _providers_changed(self, old_providers: dict, new_providers: dict) -> bool:
        """检查提供商配置是否发生变化"""
        try:
            return old_providers != new_providers
        except Exception as e:
            logger.warning(f"提供商配置比较失败: {str(e)}")
            return True  # 出错时假设有变化，触发同步
            
    def _trigger_model_sync(self, start_time: float) -> None:
        """触发模型同步"""
        try:
            if self.model_sync_service:
                self.model_sync_service.sync_models()
                sync_time = time.time() - start_time
                logger.info(f"模型同步触发成功，耗时: {sync_time:.4f}秒")
            else:
                logger.warning("模型同步服务不可用")
        except Exception as e:
            sync_time = time.time() - start_time
            logger.error(f"模型同步触发失败，耗时: {sync_time:.4f}秒，错误: {str(e)}")
            logger.exception("模型同步详细错误信息:")


def start_file_monitoring(model_manager, model_sync_service) -> Observer:
    """启动配置文件监控"""
    try:
        event_handler = ConfigFileEventHandler(model_manager, model_sync_service)
        observer = Observer()
        observer.schedule(event_handler, path_manager.config_dir, recursive=False)
        observer.start()
        logger.info(f"配置文件监控已启动，监控目录: {path_manager.config_dir}")
        return observer
    except Exception as e:
        logger.error(f"配置文件监控启动失败: {str(e)}")
        raise


def shutdown_services(model_sync_service, observer: Optional[Observer] = None) -> None:
    """优雅关闭服务"""
    logger.info("开始关闭应用服务...")
    shutdown_timeout = 30  # 总关闭超时时间（秒）
    start_time = time.time()
    
    # 停止性能监控
    try:
        performance_monitor.stop_monitoring()
        logger.info("性能监控已停止")
    except Exception as e:
        logger.error(f"停止性能监控失败: {str(e)}")
    
    # 停止模型同步服务
    if model_sync_service:
        try:
            model_sync_service.stop()
            logger.info("模型同步服务已停止")
        except Exception as e:
            logger.error(f"停止模型同步服务失败: {str(e)}")
    
    # 停止文件监控
    if observer:
        try:
            observer.stop()
            remaining_time = max(5, shutdown_timeout - (time.time() - start_time))
            observer.join(timeout=remaining_time)
            logger.info("配置文件监控已停止")
        except Exception as e:
            logger.error(f"停止配置文件监控失败: {str(e)}")
    
    # 清理资源和连接
    try:
        _cleanup_resources()
        logger.info("资源清理完成")
    except Exception as e:
        logger.error(f"资源清理失败: {str(e)}")
    
    # 关闭服务工厂
    try:
        service_factory.shutdown()
        logger.info("服务工厂已关闭")
    except Exception as e:
        logger.error(f"关闭服务工厂失败: {str(e)}")
    
    # 强制垃圾回收
    try:
        collected = gc.collect()
        logger.info(f"最终垃圾回收完成，回收对象数: {collected}")
    except Exception as e:
        logger.error(f"最终垃圾回收失败: {str(e)}")
    
    total_time = time.time() - start_time
    logger.info(f"应用服务关闭完成，耗时: {total_time:.2f}秒")


def _cleanup_resources() -> None:
    """清理应用资源"""
    try:
        # 清理临时文件
        import tempfile
        from pathlib import Path

        temp_dir = Path(tempfile.gettempdir())
        app_temp_files = list(temp_dir.glob("model-router-*"))
        
        for temp_file in app_temp_files:
            try:
                if temp_file.is_file():
                    temp_file.unlink()
                elif temp_file.is_dir():
                    import shutil
                    shutil.rmtree(temp_file)
                logger.debug(f"已清理临时文件: {temp_file}")
            except Exception as e:
                logger.warning(f"清理临时文件失败 {temp_file}: {str(e)}")
        
        # 清理缓存
        if hasattr(model_manager, 'clear_cache'):
            model_manager.clear_cache()
            logger.info("模型管理器缓存已清理")
        
        # 关闭数据库连接池（如果存在）
        if hasattr(service_factory, 'close_database_connections'):
            service_factory.close_database_connections()
            logger.info("数据库连接池已关闭")
            
    except Exception as e:
        logger.error(f"资源清理过程中出错: {str(e)}")


def configure_resource_limits() -> None:
    """配置资源限制"""
    try:
        import resource
        
        # 设置内存限制（如果支持）
        try:
            # 设置虚拟内存限制为2GB
            resource.setrlimit(resource.RLIMIT_AS, (2 * 1024 * 1024 * 1024, -1))
            logger.info("虚拟内存限制已设置为2GB")
        except (AttributeError, OSError) as e:
            logger.debug(f"无法设置内存限制: {str(e)}")
        
        # 设置文件描述符限制
        try:
            soft, hard = resource.getrlimit(resource.RLIMIT_NOFILE)
            new_soft = min(hard, 4096)  # 设置为4096或硬限制中的较小值
            resource.setrlimit(resource.RLIMIT_NOFILE, (new_soft, hard))
            logger.info(f"文件描述符限制已设置为: {new_soft}")
        except (AttributeError, OSError) as e:
            logger.debug(f"无法设置文件描述符限制: {str(e)}")
            
    except ImportError:
        logger.debug("resource模块不可用，跳过资源限制配置")
    except Exception as e:
        logger.warning(f"配置资源限制失败: {str(e)}")


if __name__ == "__main__":
    observer = None
    
    try:
        # 配置资源限制
        configure_resource_limits()
        
        # 启用文件监控
        observer = start_file_monitoring(model_manager, model_sync_service)
        
        # 启动性能监控
        performance_monitor.start_monitoring()
        
        # 检查环境变量来决定是否启用调试模式
        flask_env = os.environ.get('FLASK_ENV', 'development')
        debug_mode = flask_env == 'development'
        
        # 获取运行配置
        host = os.environ.get('FLASK_HOST', DEFAULT_HOST)
        port = int(os.environ.get('FLASK_PORT', DEFAULT_PORT))
        
        logger.info(f"应用启动模式: {'开发' if debug_mode else '生产'}")
        logger.info(f"服务地址: http://{host}:{port}")
        logger.info(f"内存阈值: {MEMORY_THRESHOLD_MB}MB")
        logger.info(f"性能监控间隔: {PERFORMANCE_MONITOR_INTERVAL}秒")
        
        # 启动Flask应用
        app.run(debug=debug_mode, host=host, port=port, threaded=True)
        
    except KeyboardInterrupt:
        logger.info("应用被用户中断")
    except Exception as e:
        logger.error(f"应用启动失败: {str(e)}")
        logger.exception("详细错误信息:")
        raise
    finally:
        shutdown_services(model_sync_service, observer)
else:
    # 当作为模块导入时（例如通过 Gunicorn），不自动启动同步服务
    # Gunicorn 会在多个进程中运行应用，这会导致多个同步服务实例
    # 需要通过单独的进程或 Gunicorn 的入口点来管理定时任务
    # 但我们仍然需要定期检查配置变更通知
    import threading
    import time
    
    def check_config_changes():
        """定期检查配置变更"""
        while True:
            try:
                model_manager.check_config_change_notification()
            except Exception as e:
                logger.error(f"Error checking config changes: {e}")
            time.sleep(5)  # 每5秒检查一次
    
    # 在后台线程中启动配置变更检查
    config_check_thread = threading.Thread(target=check_config_changes, daemon=True)
    config_check_thread.start()
    
    logger.info("App imported in production mode. Config change checker started in background thread.")