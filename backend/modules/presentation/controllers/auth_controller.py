"""认证控制器

处理用户认证相关的HTTP请求。
"""

from typing import Dict, Any, Tuple
from flask import Blueprint
from modules.presentation.base_controller import BaseController
from modules.middleware.auth_middleware import require_admin, require_auth
from modules.auth.jwt_handler import JWTHandler


class AuthController(BaseController):
    """认证控制器
    
    负责处理用户注册、登录、令牌刷新等认证相关操作。
    """
    
    def __init__(self):
        super().__init__()
        self.jwt_handler = JWTHandler()
    
    def register_routes(self, blueprint: Blueprint):
        """注册认证相关路由"""
        blueprint.route('/api/admin/auth/register', methods=['POST'])(self._register)
        blueprint.route('/api/admin/auth/login', methods=['POST'])(self._login)
        blueprint.route('/api/admin/auth/refresh', methods=['POST'])(self._refresh_token)
        blueprint.route('/api/admin/auth/profile', methods=['GET'], endpoint='get_profile')(require_auth(self._get_profile))
        blueprint.route('/api/admin/auth/me', methods=['GET'], endpoint='get_me')(require_auth(self._get_profile))
        blueprint.route('/api/admin/auth/change-password', methods=['POST'])(require_auth(self._change_password))
        blueprint.route('/api/admin/auth/users', methods=['GET'])(require_admin(self._list_users))
        blueprint.route('/api/admin/auth/users/<int:user_id>', methods=['PUT'])(require_admin(self._update_user))
        blueprint.route('/api/admin/auth/users/<int:user_id>', methods=['DELETE'])(require_admin(self._delete_user))
    
    def _register(self):
        """用户注册"""
        def handler():
            data = self.validate_json_request(['username', 'email', 'password'])
            
            username = data['username']
            email = data['email']
            password = data['password']
            
            # 验证密码强度
            if len(password) < 6:
                raise ValueError("密码长度至少为6位")
            
            # 创建用户
            user_service = self.get_service('user_application_service')
            user = user_service.create_user(username, email, password)
            
            # 生成令牌
            token_data = {
                "user_id": user["id"],
                "username": user["username"],
                "email": user["email"],
                "is_admin": user["is_admin"]
            }
            
            access_token = self.jwt_handler.create_access_token(token_data)
            refresh_token = self.jwt_handler.create_refresh_token(token_data)
            
            self.logger.info(f"用户注册成功: {username}")
            
            return {
                "user": user,
                "access_token": access_token,
                "refresh_token": refresh_token,
                "token_type": "bearer"
            }, 201
        
        return self.handle_request(handler)
    
    def _login(self):
        """用户登录"""
        def handler():
            data = self.validate_json_request(['username', 'password'])
            
            username = data['username']
            password = data['password']
            
            # 验证用户凭据
            user_service = self.get_service('user_application_service')
            user = user_service.authenticate_user(username, password)
            
            if not user:
                raise ValueError("用户名或密码错误")
            
            # 生成令牌
            token_data = {
                "user_id": user["id"],
                "username": user["username"],
                "email": user["email"],
                "is_admin": user["is_admin"]
            }
            
            access_token = self.jwt_handler.create_access_token(token_data)
            refresh_token = self.jwt_handler.create_refresh_token(token_data)
            
            self.logger.info(f"用户登录成功: {username}")
            
            return {
                "user": user,
                "access_token": access_token,
                "refresh_token": refresh_token,
                "token_type": "bearer"
            }
        
        return self.handle_request(handler)
    
    def _refresh_token(self):
        """刷新访问令牌"""
        def handler():
            data = self.validate_json_request(['refresh_token'])
            
            refresh_token_str = data['refresh_token']
            
            # 验证刷新令牌并生成新的访问令牌
            new_access_token = self.jwt_handler.refresh_access_token(refresh_token_str)
            if not new_access_token:
                raise ValueError("无效或过期的刷新令牌")
            
            self.logger.info("令牌刷新成功")
            
            return {
                "access_token": new_access_token,
                "token_type": "bearer"
            }
        
        return self.handle_request(handler)
    
    def _get_profile(self):
        """获取当前用户信息"""
        def handler():
            from flask import request
            user_id = request.current_user['user_id']
            
            user_service = self.get_service('user_application_service')
            user = user_service.get_user_by_id(user_id)
            
            if not user:
                raise ValueError("用户不存在")
            
            return user
        
        return self.handle_request(handler)
    
    def _change_password(self):
        """修改密码"""
        def handler():
            from flask import request
            data = self.validate_json_request(['old_password', 'new_password'])
            
            user_id = request.current_user['user_id']
            old_password = data['old_password']
            new_password = data['new_password']
            
            # 验证新密码强度
            if len(new_password) < 6:
                raise ValueError("新密码长度至少为6位")
            
            user_service = self.get_service('user_application_service')
            success = user_service.change_password(user_id, old_password, new_password)
            
            if not success:
                raise ValueError("密码修改失败")
            
            return {"message": "密码修改成功"}
        
        return self.handle_request(handler)
    
    def _list_users(self):
        """获取用户列表（仅管理员）"""
        def handler():
            user_service = self.get_service('user_application_service')
            users = user_service.get_all_users()
            return users
        
        return self.handle_request(handler)
    
    def _update_user(self, user_id: int):
        """更新用户信息（仅管理员）"""
        def handler():
            data = self.validate_json_request()
            
            user_service = self.get_service('user_application_service')
            user = user_service.update_user(user_id, data)
            
            if not user:
                raise ValueError("用户不存在")
            
            self.logger.info(f"管理员更新用户 {user_id} 信息")
            
            return user
        
        return self.handle_request(handler)
    
    def _delete_user(self, user_id: int):
        """删除用户（仅管理员）"""
        def handler():
            user_service = self.get_service('user_application_service')
            success = user_service.delete_user(user_id)
            
            if not success:
                raise ValueError("用户不存在或删除失败")
            
            self.logger.info(f"管理员删除用户 {user_id}")
            
            return {"message": "用户删除成功"}
        
        return self.handle_request(handler)