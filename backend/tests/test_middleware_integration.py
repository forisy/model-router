#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
中间件集成测试
测试所有控制器的通用中间件优化
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from flask import Flask, request
from modules.presentation.base_controller import BaseController
from modules.middleware.middleware_manager import get_middleware_manager
from modules.middleware.common_middleware_chains import get_common_middleware_chains
from modules.middleware.base_middleware import MiddlewareContext
import json


class TestController(BaseController):
    """测试控制器，演示中间件集成"""
    
    def __init__(self, app):
        super().__init__()
        self.app = app
        # 创建蓝图并注册路由
        from flask import Blueprint
        self.blueprint = Blueprint('test', __name__)
        self.register_routes(self.blueprint)
        app.register_blueprint(self.blueprint)
    
    def register_routes(self, blueprint):
        """注册路由"""
        # 使用CRUD API中间件链的路由
        @blueprint.route('/api/test/crud', methods=['POST'])
        def test_crud_endpoint():
            # 使用中间件处理请求
            result = self.process_with_middleware('crud_api', ['name'])
            error_response = self.handle_middleware_result(result)
            if error_response:
                return error_response
            return self._handle_crud_request(result['context'])
        
        # 使用公共API中间件链的路由
        @blueprint.route('/api/test/public', methods=['GET'])
        def test_public_endpoint():
            # 公共API不需要复杂验证
            result = self.process_with_middleware('public_api')
            error_response = self.handle_middleware_result(result)
            if error_response:
                return error_response
            return self._handle_public_request(result['context'])
        
        # 使用管理API中间件链的路由
        @blueprint.route('/api/test/admin', methods=['POST'])
        def test_admin_endpoint():
            result = self.process_with_middleware('admin_api', ['admin_action'])
            error_response = self.handle_middleware_result(result)
            if error_response:
                return error_response
            return self._handle_admin_request(result['context'])
    
    def _handle_crud_request(self, context: MiddlewareContext):
        """处理CRUD请求"""
        # 从中间件上下文获取验证后的数据
        validated_data = context.get_shared_data('validated_json_data')
        request_size = context.get_shared_data('request_size')
        
        return {
            'message': 'CRUD操作成功',
            'data': validated_data,
            'request_size': request_size,
            'processed_by_middleware': True
        }
    
    def _handle_public_request(self, context: MiddlewareContext):
        """处理公共请求"""
        # 公共API通常不需要复杂的数据验证
        return {
            'message': '公共API访问成功',
            'timestamp': context.get_shared_data('request_timestamp'),
            'processed_by_middleware': True
        }
    
    def _handle_admin_request(self, context: MiddlewareContext):
        """处理管理请求"""
        # 从中间件上下文获取验证后的数据
        validated_data = context.get_shared_data('validated_json_data')
        
        return {
            'message': '管理操作成功',
            'admin_data': validated_data,
            'security_level': 'high',
            'processed_by_middleware': True
        }


def test_middleware_integration():
    """测试中间件集成"""
    print("=== 中间件集成测试 ===")
    
    # 创建Flask应用
    app = Flask(__name__)
    
    # 初始化中间件管理器
    middleware_manager = get_middleware_manager()
    
    # 获取通用中间件链
    common_chains = get_common_middleware_chains()
    
    # 创建测试控制器
    controller = TestController(app)
    
    # 注册所有通用中间件链
    print("\n1. 注册通用中间件链:")
    from modules.middleware.common_middleware_chains import register_all_common_chains
    register_all_common_chains()
    print("  - admin_api: 管理API中间件链")
    print("  - public_api: 公共API中间件链")
    print("  - crud_api: CRUD API中间件链")
    print("  - auth_api: 认证API中间件链")
    
    # 测试中间件状态
    print("\n2. 测试中间件状态:")
    status = middleware_manager.get_middleware_status()
    for name, info in status.items():
        print(f"  - {name}: {info['class']} (enabled: {info['enabled']})")
    
    # 模拟请求测试
    print("\n3. 模拟请求测试:")
    
    with app.test_client() as client:
        # 测试CRUD API
        print("\n  测试CRUD API:")
        response = client.post('/api/test/crud', 
                             json={'name': 'test', 'value': 123},
                             content_type='application/json')
        print(f"    状态码: {response.status_code}")
        if response.status_code == 200:
            data = response.get_json()
            print(f"    响应: {json.dumps(data, ensure_ascii=False, indent=2)}")
        else:
            print(f"    错误: {response.get_data(as_text=True)}")
        
        # 测试公共API
        print("\n  测试公共API:")
        response = client.get('/api/test/public')
        print(f"    状态码: {response.status_code}")
        if response.status_code == 200:
            data = response.get_json()
            print(f"    响应: {json.dumps(data, ensure_ascii=False, indent=2)}")
        else:
            print(f"    错误: {response.get_data(as_text=True)}")
        
        # 测试管理API
        print("\n  测试管理API:")
        response = client.post('/api/test/admin',
                             json={'admin_action': 'update_config', 'value': 'new_value'},
                             content_type='application/json')
        print(f"    状态码: {response.status_code}")
        if response.status_code == 200:
            data = response.get_json()
            print(f"    响应: {json.dumps(data, ensure_ascii=False, indent=2)}")
        else:
            print(f"    错误: {response.get_data(as_text=True)}")
    
    print("\n=== 测试完成 ===")


if __name__ == '__main__':
    test_middleware_integration()