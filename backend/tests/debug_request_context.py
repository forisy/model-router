#!/usr/bin/env python3
"""调试请求上下文和 request_id 设置"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from flask import Flask, g, has_request_context
from modules.utils.request_id_manager import request_id_manager
from modules.middleware.request_id_middleware import RequestIdMiddleware
from modules.middleware.base_middleware import MiddlewareContext

def test_request_context():
    """测试请求上下文中的 request_id 设置"""
    app = Flask(__name__)
    
    @app.route('/test')
    def test_endpoint():
        print(f"在端点中 - has_request_context(): {has_request_context()}")
        print(f"在端点中 - g.request_id: {getattr(g, 'request_id', 'NOT_SET')}")
        print(f"在端点中 - get_current_request_id(): {request_id_manager.get_current_request_id()}")
        return "OK"
    
    # 创建中间件实例
    middleware = RequestIdMiddleware()
    
    with app.test_client() as client:
        with app.test_request_context('/test'):
            print(f"在请求上下文中 - has_request_context(): {has_request_context()}")
            
            # 模拟中间件处理
            from flask import request
            context = MiddlewareContext(request)
            
            print(f"中间件处理前 - g.request_id: {getattr(g, 'request_id', 'NOT_SET')}")
            print(f"中间件处理前 - get_current_request_id(): {request_id_manager.get_current_request_id()}")
            
            # 处理请求
            context = middleware.process_request(context)
            
            print(f"中间件处理后 - g.request_id: {getattr(g, 'request_id', 'NOT_SET')}")
            print(f"中间件处理后 - get_current_request_id(): {request_id_manager.get_current_request_id()}")
            
            # 测试多次调用
            context2 = MiddlewareContext(request)
            context2 = middleware.process_request(context2)
            
            print(f"第二次处理后 - g.request_id: {getattr(g, 'request_id', 'NOT_SET')}")
            print(f"第二次处理后 - get_current_request_id(): {request_id_manager.get_current_request_id()}")

if __name__ == '__main__':
    test_request_context()