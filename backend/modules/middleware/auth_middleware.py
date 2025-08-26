from modules.utils.global_logger import get_logger
from functools import wraps
from flask import request, jsonify
from modules.auth.jwt_handler import JWTHandler

logger = get_logger('middleware.auth_middleware')

# 创建JWT处理器实例
jwt_handler = JWTHandler()

def require_auth(f):
    """认证装饰器"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        # 检查Authorization头部
        auth_header = request.headers.get('Authorization')
        if not auth_header:
            logger.warning("缺少Authorization头部")
            return jsonify({"error": "缺少认证信息"}), 401
            
        # 检查Bearer令牌格式
        try:
            token_type, token = auth_header.split(' ', 1)
            if token_type.lower() != 'bearer':
                logger.warning("无效的令牌类型")
                return jsonify({"error": "无效的认证类型"}), 401
        except ValueError:
            logger.warning("无效的Authorization头部格式")
            return jsonify({"error": "无效的认证信息"}), 401
            
        # 验证令牌
        payload = jwt_handler.verify_token(token)
        if not payload:
            logger.warning("令牌验证失败")
            return jsonify({"error": "无效或过期的令牌"}), 401
            
        # 将用户信息添加到请求上下文中
        request.current_user = payload
        
        # 调用原始函数
        return f(*args, **kwargs)
        
    return decorated_function
    
def require_admin(f):
    """管理员权限装饰器"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        # 首先进行认证检查
        auth_header = request.headers.get('Authorization')
        if not auth_header:
            logger.warning("缺少Authorization头部")
            return jsonify({"error": "缺少认证信息"}), 401
            
        try:
            token_type, token = auth_header.split(' ', 1)
            if token_type.lower() != 'bearer':
                logger.warning("无效的令牌类型")
                return jsonify({"error": "无效的认证类型"}), 401
        except ValueError:
            logger.warning("无效的Authorization头部格式")
            return jsonify({"error": "无效的认证信息"}), 401
            
        # 验证令牌
        payload = jwt_handler.verify_token(token)
        if not payload:
            logger.warning("令牌验证失败")
            return jsonify({"error": "无效或过期的令牌"}), 401
            
        # 检查管理员权限
        if not payload.get('is_admin', False):
            logger.warning(f"用户 {payload.get('username')} 尝试访问管理员接口")
            return jsonify({"error": "需要管理员权限"}), 403
            
        # 将用户信息添加到请求上下文中
        request.current_user = payload
        
        # 调用原始函数
        return f(*args, **kwargs)
        
    return decorated_function

def get_current_user():
    """获取当前认证用户的信息"""
    if hasattr(request, 'current_user'):
        return request.current_user
    return None