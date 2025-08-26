#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
创建一个简单的测试端点来验证request_id中间件
"""

from flask import Flask, g, request
from modules.middleware.request_id_middleware import RequestIdMiddleware
from modules.middleware.base_middleware import MiddlewareContext
from modules.utils.request_id_manager import get_request_id, set_request_id
import uuid

def create_test_app():
    """创建测试Flask应用"""
    app = Flask(__name__)
    
    # 创建RequestId中间件实例
    request_id_middleware = RequestIdMiddleware()
    
    @app.before_request
    def before_request():
        """在每个请求前执行中间件"""
        try:
            # 创建中间件上下文
            context = MiddlewareContext(request)
            
            # 执行RequestId中间件
            context = request_id_middleware.process_request(context)
            
            # 检查是否有错误
            if context.has_error():
                print(f"中间件错误: {context.get_error()}")
            
        except Exception as e:
            print(f"中间件执行异常: {e}")
            # 如果中间件失败，手动设置一个request_id
            fallback_id = str(uuid.uuid4())[:8]
            set_request_id(fallback_id)
            g.request_id = fallback_id
    
    @app.after_request
    def after_request(response):
        """在每个请求后添加Request-ID头"""
        try:
            # 尝试从Flask的g对象获取request_id
            request_id = getattr(g, 'request_id', None)
            if not request_id:
                # 如果g中没有，尝试从request_id_manager获取
                request_id = get_request_id()
            
            if request_id:
                response.headers['Request-ID'] = request_id
                print(f"设置Response头 Request-ID: {request_id}")
            else:
                print("警告: 无法获取request_id")
                
        except Exception as e:
            print(f"设置Response头异常: {e}")
        
        return response
    
    @app.route('/test', methods=['GET', 'POST'])
    def test_endpoint():
        """测试端点"""
        current_request_id = get_request_id()
        g_request_id = getattr(g, 'request_id', 'N/A')
        
        return {
            'message': 'Test endpoint',
            'request_id_from_manager': current_request_id,
            'request_id_from_g': g_request_id,
            'method': request.method
        }
    
    return app

if __name__ == '__main__':
    app = create_test_app()
    print("启动测试服务器在端口5001...")
    app.run(host='0.0.0.0', port=5001, debug=True)