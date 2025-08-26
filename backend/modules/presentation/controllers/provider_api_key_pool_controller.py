"""供应商API密钥池控制器

处理供应商API密钥池管理相关的HTTP请求。
供应商密钥池用于管理各个AI提供商的API密钥，与应用自身的API密钥管理分离。
"""

from modules.utils.global_logger import get_logger
from flask import Blueprint, request, jsonify
from typing import Dict, Any, Optional, List
import uuid

from modules.presentation.base_controller import BaseController
from modules.core.container import get_service
from modules.middleware.auth_middleware import require_auth, require_admin


class ProviderApiKeyPoolController(BaseController):
    """供应商API密钥池控制器
    
    处理供应商API密钥池的CRUD操作，包括：
    - 密钥池列表查询
    - 密钥池创建和更新
    - 密钥池删除
    - 密钥池状态管理
    """
    
    def __init__(self):
        super().__init__()
        self.model_manager = get_service('model_manager')
        self.logger = get_logger(f'presentation.{self.__class__.__name__}')

    def register_routes(self, blueprint: Blueprint):
        """注册路由"""
        # 供应商密钥池管理路由
        blueprint.route('/api/admin/api_key_pools', methods=['GET'])(require_auth(self._list_api_key_pools))
        blueprint.route('/api/admin/api_key_pools', methods=['POST'])(require_auth(require_admin(self._create_api_key_pool)))
        blueprint.route('/api/admin/api_key_pools/<path:pool_id>', methods=['GET'])(require_auth(self._get_api_key_pool))
        blueprint.route('/api/admin/api_key_pools/<path:pool_id>', methods=['PUT'])(require_auth(require_admin(self._update_api_key_pool)))
        blueprint.route('/api/admin/api_key_pools/<path:pool_id>', methods=['DELETE'])(require_auth(require_admin(self._delete_api_key_pool)))
        
        # 批量操作路由
        blueprint.route('/api/admin/api_key_pools/batch', methods=['PUT'])(require_auth(require_admin(self._batch_update_api_key_pools)))
        blueprint.route('/api/admin/api_key_pools/batch', methods=['DELETE'])(require_auth(require_admin(self._batch_delete_api_key_pools)))
        
        # 密钥池状态管理
        blueprint.route('/api/admin/api_key_pools/<path:pool_id>/toggle', methods=['POST'])(require_auth(require_admin(self._toggle_api_key_pool)))
        blueprint.route('/api/admin/api_key_pools/<path:pool_id>/test', methods=['POST'])(require_auth(self._test_api_key_pool))

    def _list_api_key_pools(self):
        """获取供应商密钥池列表"""
        try:
            # 直接从数据库查询API密钥记录
            session = self.model_manager.Session()
            try:
                from modules.models.manager import ApiKeyDB
                db_keys = session.query(ApiKeyDB).all()
                
                # 构建密钥池列表，每个数据库记录一行
                api_key_pools = []
                for db_key in db_keys:
                    # 获取对应的提供商配置
                    provider = self.model_manager.get_provider(db_key.provider_id)
                    
                    # 构建密钥池信息
                    pool_info = {
                        'id': db_key.id,
                        'provider_id': db_key.provider_id,
                        'provider_name': provider.get('name', db_key.provider_id) if provider else db_key.provider_id,
                        'api_key': db_key.api_key,
                        'enabled': db_key.enabled,
                    }
                    api_key_pools.append(pool_info)
                
                return self.success_response(api_key_pools)
                
            finally:
                session.close()
            
        except Exception as e:
            self.logger.error(f"获取供应商密钥池列表失败: {str(e)}")
            return self.error_response("获取供应商密钥池列表失败", 500)

    def _get_api_key_pool(self, pool_id: str):
        """获取单个供应商密钥池信息"""
        try:
            # 从数据库中查找API密钥记录，获取对应的provider_id
            session = self.model_manager.Session()
            try:
                from modules.models.manager import ApiKeyDB
                db_key = session.query(ApiKeyDB).filter_by(id=pool_id).first()
                if not db_key:
                    session.close()
                    return self.error_response("供应商密钥池不存在", 404)
                
                provider_id = db_key.provider_id
            finally:
                session.close()
            
            provider = self.model_manager.get_provider(provider_id)
            if not provider:
                return self.error_response("供应商密钥池不存在", 404)
            
            pool_info = {
                'id': pool_id,
                'provider_id': provider_id,
                'provider_name': provider.get('name', provider_id),
                'api_key': db_key.api_key,
                'enabled': db_key.enabled,
            }
            
            return self.success_response(pool_info)
            
        except Exception as e:
            self.logger.error(f"获取供应商密钥池信息失败: {str(e)}")
            return self.error_response("获取供应商密钥池信息失败", 500)

    def _create_api_key_pool(self):
        """创建供应商密钥池"""
        try:
            data = self.validate_json_request()
            
            # 验证必要字段
            required_fields = ['provider_id', 'api_key']
            for field in required_fields:
                if field not in data:
                    return self.error_response(f"缺少必要字段: {field}", 400)
            
            provider_id = data['provider_id']
            api_key_value = data['api_key']
            enabled = data.get('enabled', True)
            
            # 检查提供商是否存在
            provider = self.model_manager.get_provider(provider_id)
            if not provider:
                return self.error_response("指定的提供商不存在", 400)
            
            # 解析API Key，支持多行输入，每行一个或多个API Key，用逗号或空格分隔
            api_keys = self._parse_api_keys(api_key_value)
            
            # 为每个API Key创建数据库记录
            created_keys = []
            for key in api_keys:
                key_data = {
                    "api_key": key,
                    "enabled": enabled
                }
                self.model_manager.add_api_key_to_db(provider_id, key_data)
                created_keys.append(key_data)
            
            # 构建返回结果
            result = {
                "provider_id": provider_id,
                "provider_name": provider.get('name', provider_id),
                "api_keys": created_keys,
                "count": len(created_keys)
            }
            
            return self.success_response(result, "供应商密钥池创建成功", 201)
            
        except Exception as e:
            self.logger.error(f"创建供应商密钥池失败: {str(e)}")
            return self.error_response("创建供应商密钥池失败", 500)

    def _update_api_key_pool(self, pool_id: str):
        """更新供应商密钥池"""
        try:
            data = self.validate_json_request()
            
            # 从数据库中查找API密钥记录
            session = self.model_manager.Session()
            try:
                from modules.models.manager import ApiKeyDB
                db_key = session.query(ApiKeyDB).filter_by(id=pool_id).first()
                if not db_key:
                    session.close()
                    return self.error_response("供应商密钥池不存在", 404)
                
                provider_id = db_key.provider_id
            finally:
                session.close()
            
            # 检查提供商是否存在
            provider = self.model_manager.get_provider(provider_id)
            if not provider:
                return self.error_response("指定的提供商不存在", 400)
            
            # 更新API密钥信息
            update_data = {}
            if 'api_key' in data:
                update_data['api_key'] = data['api_key']
            if 'enabled' in data:
                update_data['enabled'] = data['enabled']
            
            self.model_manager.update_api_key_in_db(pool_id, provider_id, update_data)
            
            # 获取更新后的信息
            updated_key = self.model_manager.get_api_key_by_id(pool_id)
            
            return self.success_response(updated_key, "供应商密钥池更新成功")
            
        except Exception as e:
            self.logger.error(f"更新供应商密钥池失败: {str(e)}")
            return self.error_response("更新供应商密钥池失败", 500)

    def _delete_api_key_pool(self, pool_id: str):
        """删除供应商密钥池"""
        try:
            # 从数据库中查找API密钥记录
            session = self.model_manager.Session()
            try:
                from modules.models.manager import ApiKeyDB
                db_key = session.query(ApiKeyDB).filter_by(id=pool_id).first()
                if not db_key:
                    session.close()
                    return self.error_response("供应商密钥池不存在", 404)
            finally:
                session.close()
            
            # 删除API密钥
            self.model_manager.delete_api_key_from_db(pool_id)
            
            return self.success_response(None, "供应商密钥池删除成功")
            
        except Exception as e:
            self.logger.error(f"删除供应商密钥池失败: {str(e)}")
            return self.error_response("删除供应商密钥池失败", 500)

    def _batch_update_api_key_pools(self):
        """批量更新供应商密钥池"""
        try:
            data = self.validate_json_request()
            if not data or 'pools' not in data:
                return self.error_response("请求数据格式不正确", 400)
            
            results = []
            for pool_data in data['pools']:
                pool_id = pool_data.get('id')
                if not pool_id:
                    continue
                    
                try:
                    # 检查API密钥是否存在
                    api_key = self.model_manager.get_api_key_by_id(pool_id)
                    if api_key:
                        # 更新API密钥信息
                        provider_id = api_key['provider_id']
                        self.model_manager.update_api_key_in_db(pool_id, provider_id, pool_data)
                        updated_key = self.model_manager.get_api_key_by_id(pool_id)
                        results.append({'id': pool_id, 'status': 'updated', 'data': updated_key})
                    else:
                        results.append({'id': pool_id, 'status': 'not_found'})
                except Exception as e:
                    results.append({'id': pool_id, 'status': 'error', 'error': str(e)})
            
            return self.success_response(results, "批量更新供应商密钥池完成")
            
        except Exception as e:
            self.logger.error(f"批量更新供应商密钥池失败: {str(e)}")
            return self.error_response("批量更新供应商密钥池失败", 500)

    def _batch_delete_api_key_pools(self):
        """批量删除供应商密钥池"""
        try:
            data = self.validate_json_request()
            if not data or 'pool_ids' not in data:
                return self.error_response("请求数据格式不正确", 400)
            
            results = []
            for pool_id in data['pool_ids']:
                try:
                    # 检查API密钥是否存在
                    api_key = self.model_manager.get_api_key_by_id(pool_id)
                    if api_key:
                        self.model_manager.delete_api_key_from_db(pool_id)
                        results.append({'id': pool_id, 'status': 'deleted'})
                    else:
                        results.append({'id': pool_id, 'status': 'not_found'})
                except Exception as e:
                    results.append({'id': pool_id, 'status': 'error', 'error': str(e)})
            
            return self.success_response(results, "批量删除供应商密钥池完成")
            
        except Exception as e:
            self.logger.error(f"批量删除供应商密钥池失败: {str(e)}")
            return self.error_response("批量删除供应商密钥池失败", 500)

    def _toggle_api_key_pool(self, pool_id: str):
        """切换供应商密钥池状态"""
        try:
            # 获取当前API密钥信息
            api_key = self.model_manager.get_api_key_by_id(pool_id)
            if not api_key:
                return self.error_response("供应商密钥池不存在", 404)
            
            # 切换启用状态
            new_enabled = not api_key.get('enabled', True)
            update_data = {'enabled': new_enabled}
            
            provider_id = api_key['provider_id']
            self.model_manager.update_api_key_in_db(pool_id, provider_id, update_data)
            
            # 获取更新后的信息
            updated_key = self.model_manager.get_api_key_by_id(pool_id)
            
            status = "启用" if new_enabled else "禁用"
            return self.success_response(updated_key, f"供应商密钥池已{status}")
            
        except Exception as e:
            self.logger.error(f"切换供应商密钥池状态失败: {str(e)}")
            return self.error_response("切换供应商密钥池状态失败", 500)

    def _test_api_key_pool(self, pool_id: str):
        """测试供应商密钥池连接"""
        try:
            # 获取API密钥信息
            api_key = self.model_manager.get_api_key_by_id(pool_id)
            if not api_key:
                return self.error_response("供应商密钥池不存在", 404)
            
            provider_id = api_key['provider_id']
            provider = self.model_manager.get_provider(provider_id)
            if not provider:
                return self.error_response("对应的提供商不存在", 404)
            
            # 这里可以实现实际的连接测试逻辑
            # 目前返回模拟结果
            test_result = {
                'pool_id': pool_id,
                'provider_id': provider_id,
                'status': 'success',
                'message': '连接测试成功',
                'response_time': 150,  # 毫秒
            }
            
            return self.success_response(test_result, "供应商密钥池测试完成")
            
        except Exception as e:
            self.logger.error(f"测试供应商密钥池失败: {str(e)}")
            return self.error_response("测试供应商密钥池失败", 500)

    def _parse_api_keys(self, api_key_input: str) -> List[str]:
        """解析API Key输入，支持多行输入，每行一个或多个API Key，用逗号或空格分隔"""
        if not api_key_input:
            return []
        
        keys = []
        lines = api_key_input.strip().split('\n')
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            # 按逗号或空格分割
            parts = line.replace(',', ' ').split()
            for part in parts:
                part = part.strip()
                if part:
                    keys.append(part)
        
        return keys