"""API密钥控制器

处理API密钥管理相关的HTTP请求。"""

from typing import Dict, Any, Optional
from datetime import datetime, timedelta
from flask import Blueprint, request
from modules.presentation.base_controller import BaseController
from modules.middleware.auth_middleware import require_admin, require_auth
from modules.utils.global_logger import get_logger


class ApiKeyController(BaseController):
    """API密钥控制器
    
    负责处理API密钥的创建、查询、更新、删除等操作。
    """
    
    def __init__(self):
        super().__init__()
        self.logger = get_logger('presentation.api_key_controller')
    
    def register_routes(self, blueprint: Blueprint):
        """注册API密钥相关路由"""
        # API密钥管理路由
        blueprint.route('/api/admin/api-keys', methods=['POST'])(require_auth(self._create_api_key))
        blueprint.route('/api/admin/api-keys', methods=['GET'])(require_auth(self._list_api_keys))
        blueprint.route('/api/admin/api-keys/<api_key_id>', methods=['GET'])(require_auth(self._get_api_key))
        blueprint.route('/api/admin/api-keys/<api_key_id>', methods=['PUT'])(require_auth(self._update_api_key))
        blueprint.route('/api/admin/api-keys/<api_key_id>', methods=['DELETE'])(require_auth(self._delete_api_key))
        blueprint.route('/api/admin/api-keys/<api_key_id>/toggle', methods=['POST'])(require_auth(self._toggle_api_key))
        

    
    def _create_api_key(self):
        """创建新的API密钥"""
        def handler():
            data = self.validate_json_request(['name'])
            
            name = data['name']
            
            # 处理过期时间
            expires_at = None
            expires_in_days = data.get('expires_in_days')
            if expires_in_days:
                try:
                    expires_in_days = int(expires_in_days)
                    if expires_in_days > 0:
                        expires_at = datetime.utcnow() + timedelta(days=expires_in_days)
                except (ValueError, TypeError):
                    raise ValueError("expires_in_days 必须是一个正整数")
            
            # 创建API密钥
            api_key_service = self.get_service('api_key_application_service')
            api_key = api_key_service.create_api_key(name, expires_at)
            
            self.logger.info(f"创建API密钥成功: {name}")
            
            return api_key, 201
        
        return self.handle_request(handler)
    
    def _list_api_keys(self):
        """获取API密钥列表"""
        def handler():
            from flask import g
            
            # 获取查询参数
            page = request.args.get('page', 1, type=int)
            per_page = request.args.get('per_page', 20, type=int)
            search = request.args.get('search', '')
            is_active = request.args.get('is_active')
            
            # 限制每页数量
            per_page = min(per_page, 100)
            
            # 计算偏移量
            offset = (page - 1) * per_page
            
            # 非管理员只能查看自己的API密钥
            api_key_service = self.get_service('api_key_application_service')
            if not request.current_user.get('is_admin', False):
                user_id = request.current_user['user_id']
                api_keys = api_key_service.get_user_api_keys(user_id)
            else:
                # 管理员可以查看所有API密钥
                api_keys = api_key_service.get_all_api_keys(limit=per_page, offset=offset)
            
            # 过滤结果
            filtered_keys = []
            for api_key in api_keys:
                # 应用搜索过滤
                if search and search.lower() not in api_key.name.lower():
                    continue
                
                # 应用激活状态过滤
                if is_active is not None:
                    active_filter = is_active.lower() == 'true'
                    if api_key.is_active != active_filter:
                        continue
                
                # 转换为字典格式
                key_dict = {
                    "id": api_key.id.value,
                    "name": api_key.name,
                    "key": api_key.key[:8] + "...",  # 只显示前8位
                    "is_active": api_key.is_active,
                    "created_at": api_key.created_at.isoformat() if api_key.created_at else None,
                    "last_used_at": api_key.last_used_at.isoformat() if api_key.last_used_at else None
                }
                filtered_keys.append(key_dict)
            
            # 返回分页数据结构以匹配前端期望
            return {
                "data": filtered_keys,
                "pagination": {
                    "page": page,
                    "per_page": per_page,
                    "total": len(filtered_keys)
                }
            }
        
        return self.handle_request(handler)
    
    def _get_api_key(self, api_key_id: str):
        """获取单个API密钥详情"""
        def handler():
            from flask import g
            
            api_key_service = self.get_service('api_key_application_service')
            api_key = api_key_service.get_api_key(api_key_id)
            
            if not api_key:
                raise ValueError("API密钥不存在")
            
            # 非管理员只能查看自己的API密钥
            if not request.current_user.get('is_admin', False) and api_key.get('user_id') != request.current_user['user_id']:
                raise ValueError("无权访问此API密钥")
            
            return api_key
        
        return self.handle_request(handler)
    
    def _update_api_key(self, api_key_id: str):
        """更新API密钥"""
        def handler():
            from flask import g
            
            data = self.validate_json_request()
            
            api_key_service = self.get_service('api_key_application_service')
            
            # 检查API密钥是否存在及权限
            api_key = api_key_service.get_api_key(api_key_id)
            if not api_key:
                raise ValueError("API密钥不存在")
            
            # 非管理员只能更新自己的API密钥
            if not request.current_user.get('is_admin', False) and api_key.get('user_id') != request.current_user['user_id']:
                raise ValueError("无权修改此API密钥")
            
            # 处理过期时间更新
            if 'expires_in_days' in data:
                expires_in_days = data['expires_in_days']
                if expires_in_days:
                    try:
                        expires_in_days = int(expires_in_days)
                        if expires_in_days > 0:
                            data['expires_at'] = datetime.utcnow() + timedelta(days=expires_in_days)
                        else:
                            data['expires_at'] = None
                    except (ValueError, TypeError):
                        raise ValueError("expires_in_days 必须是一个正整数")
                else:
                    data['expires_at'] = None
                del data['expires_in_days']
            
            updated_api_key = api_key_service.update_api_key(api_key_id, **data)
            
            self.logger.info(f"更新API密钥成功: {api_key_id}")
            
            return updated_api_key
        
        return self.handle_request(handler)
    
    def _delete_api_key(self, api_key_id: str):
        """删除API密钥"""
        def handler():
            from flask import g
            
            api_key_service = self.get_service('api_key_application_service')
            
            # 检查API密钥是否存在及权限
            api_key = api_key_service.get_api_key(api_key_id)
            if not api_key:
                raise ValueError("API密钥不存在")
            
            # 非管理员只能删除自己的API密钥
            if not request.current_user.get('is_admin', False) and api_key.get('user_id') != request.current_user['user_id']:
                raise ValueError("无权删除此API密钥")
            
            success = api_key_service.delete_api_key(api_key_id)
            
            if not success:
                raise ValueError("删除API密钥失败")
            
            self.logger.info(f"删除API密钥成功: {api_key_id}")
            
            return {"message": "API密钥删除成功"}
        
        return self.handle_request(handler)
    
    def _toggle_api_key(self, api_key_id: str):
        """切换API密钥状态（启用/禁用）"""
        def handler():
            from flask import g
            
            api_key_service = self.get_service('api_key_application_service')
            
            # 检查API密钥是否存在及权限
            api_key = api_key_service.get_api_key(api_key_id)
            if not api_key:
                raise ValueError("API密钥不存在")
            
            # 非管理员只能切换自己的API密钥状态
            if not request.current_user.get('is_admin', False) and api_key.get('user_id') != request.current_user['user_id']:
                raise ValueError("无权修改此API密钥状态")
            
            new_status = not api_key.get('is_active', True)
            updated_api_key = api_key_service.update_api_key(api_key_id, is_active=new_status)
            
            status_text = "启用" if new_status else "禁用"
            self.logger.info(f"{status_text}API密钥成功: {api_key_id}")
            
            return {
                "message": f"API密钥已{status_text}",
                "api_key": updated_api_key
            }
        
        return self.handle_request(handler)