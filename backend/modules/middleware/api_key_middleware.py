from modules.utils.global_logger import get_logger
from functools import wraps
from flask import request, jsonify
from modules.models.manager import ModelManager
from modules.auth.jwt_handler import JWTHandler
from modules.core.container import get_service

logger = get_logger('middleware.api_key_middleware')

# 创建JWT处理器实例
jwt_handler = JWTHandler()

# 全局API密钥应用服务实例
api_key_service = None

def init_api_key_middleware():
    """初始化API密钥中间件"""
    global api_key_service
    try:
        api_key_service = get_service('api_key_application_service')
        logger.info("API密钥中间件初始化完成")
    except Exception as e:
        logger.error(f"API密钥中间件初始化失败: {str(e)}")
        raise

def require_api_key(f):
    """API密钥认证装饰器 - 支持多种认证方式"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        # 获取认证信息
        auth_header = request.headers.get('Authorization')
        api_key_header = request.headers.get('X-API-Key')
        query_api_key = request.args.get('api_key') or request.args.get('key')
        
        # 确定使用的认证信息
        auth_token = None
        auth_type = None
        
        # 优先级: Authorization header > X-API-Key header > query parameter
        if auth_header:
            try:
                # 处理Bearer令牌
                if auth_header.startswith('Bearer '):
                    auth_token = auth_header[7:]  # 移除 'Bearer ' 前缀
                    auth_type = 'bearer'
                # 处理API Key格式
                elif auth_header.startswith('Api-Key '):
                    auth_token = auth_header[8:]  # 移除 'Api-Key ' 前缀
                    auth_type = 'apikey'
                else:
                    # 如果是简单的令牌格式，尝试作为Bearer令牌处理
                    auth_token = auth_header
                    auth_type = 'bearer'
            except Exception as e:
                logger.warning(f"解析Authorization头部时出错: {str(e)}")
        elif api_key_header:
            auth_token = api_key_header
            auth_type = 'apikey'
        elif query_api_key:
            auth_token = query_api_key
            auth_type = 'query_key'
        
        # 如果没有任何认证信息
        if not auth_token:
            logger.warning("缺少认证信息")
            return jsonify({"error": "缺少认证信息"}), 401

        # 统一处理认证逻辑，减少重复代码
        if request.path.find('/admin') > -1:
            # 管理员接口处理
            return _handle_admin_auth(auth_token, auth_type)
        else:
            # 模型调用接口处理
            return _handle_model_auth(auth_token, auth_type, f, args, kwargs)
        
    return decorated_function


def _handle_admin_auth(auth_token, auth_type):
    """处理管理员接口认证"""
    # 管理员接口只接受Bearer令牌认证
    if auth_type != 'bearer':
        logger.warning("管理员接口只接受Bearer令牌认证")
        return jsonify({"error": "管理员接口只接受Bearer令牌认证"}), 401
        
    # 验证JWT令牌
    payload = jwt_handler.verify_token(auth_token)
    if not payload:
        logger.warning("JWT令牌验证失败")
        return jsonify({"error": "无效或过期的令牌"}), 401
        
    # 检查管理员权限
    if not payload.get('is_admin', False):
        logger.warning(f"用户 {payload.get('username')} 尝试访问管理员接口")
        return jsonify({"error": "需要管理员权限"}), 403

    # 将用户信息添加到请求上下文中
    request.current_user = payload
    return None  # 表示认证成功


def _handle_model_auth(auth_token, auth_type, f, args, kwargs):
    """处理模型接口认证"""
    # 根据认证类型处理不同的认证方式
    if auth_type == 'bearer':
        # 对于Bearer令牌，检查是否是有效的JWT令牌
        # 如果不是，则将其视为API密钥
        payload = jwt_handler.verify_token(auth_token)
        if payload:
            # 是有效的JWT令牌，检查是否是管理员
            if payload.get('is_admin', False):
                logger.warning("不允许使用管理员令牌访问模型接口")
                return jsonify({"error": "不允许使用管理员令牌访问模型接口"}), 403
            # 将用户信息添加到请求上下文中
            request.current_user = payload
        else:
            # 不是有效的JWT令牌，将其视为API密钥
            result = _authenticate_api_key(auth_token)
            if result is not True:  # 如果认证失败，返回错误响应
                return result
    elif auth_type in ['apikey', 'query_key']:
        # 直接使用API密钥认证
        result = _authenticate_api_key(auth_token)
        if result is not True:  # 如果认证失败，返回错误响应
            return result
    else:
        logger.warning(f"不支持的认证类型: {auth_type}")
        return jsonify({"error": "不支持的认证类型"}), 401

    # 调用原始函数
    return f(*args, **kwargs)

def _authenticate_api_key(auth_token):
    """认证API密钥"""
    try:
        # 使用新的应用服务进行API密钥认证
        api_key_data = api_key_service.authenticate_api_key(auth_token)
        if api_key_data:
            return True
        else:
            logger.warning("API密钥认证失败")
            from flask import jsonify
            return jsonify({"error": "无效的API密钥"}), 401
    except Exception as e:
        logger.error(f"API密钥认证异常: {str(e)}")
        from flask import jsonify
        return jsonify({"error": "认证服务异常"}), 500