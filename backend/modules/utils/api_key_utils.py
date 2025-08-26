from .global_logger import get_logger
from flask import request, jsonify
from modules.core.container import get_service
from modules.auth.jwt_handler import JWTHandler

logger = get_logger('utils.api_key_utils')

# 创建JWT处理器实例
jwt_handler = JWTHandler()

def authenticate_api_key(auth_token: str):
    """
    认证API密钥（使用新的洋葱架构服务）
    
    :param auth_token: 认证令牌
    :return: 认证结果，True表示成功，否则返回错误响应
    """
    try:
        # 使用新的洋葱架构API密钥服务
        api_key_service = get_service('api_key_service')
        api_key_info = api_key_service.authenticate_api_key(auth_token)
        
        if not api_key_info:
            logger.warning("API密钥验证失败")
            return jsonify({"error": "无效或过期的API密钥"}), 401
            
        # 将API密钥信息转换为字典格式以保持兼容性
        api_key_dict = {
            'id': api_key_info.id.value,
            'name': api_key_info.name,
            'is_active': api_key_info.is_active,
            'user_id': api_key_info.user_id.value if api_key_info.user_id else None,
            'created_at': api_key_info.created_at.isoformat() if api_key_info.created_at else None,
            'last_used_at': api_key_info.last_used_at.isoformat() if api_key_info.last_used_at else None,
            'expires_at': api_key_info.expires_at.isoformat() if api_key_info.expires_at else None
        }
        
        # 将API密钥信息添加到请求上下文中
        request.current_api_key = api_key_dict
        return True  # 表示认证成功
        
    except Exception as e:
        logger.error(f"API密钥认证过程中发生错误: {str(e)}")
        return jsonify({"error": "API密钥验证失败"}), 500