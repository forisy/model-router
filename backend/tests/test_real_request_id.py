"""测试真实环境中的 request_id 变化

模拟真实的 Flask 应用环境，验证每个请求都会生成不同的 request_id。
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import time
from flask import Flask, request, g
from modules.middleware.request_id_middleware import RequestIdMiddleware
from modules.middleware.base_middleware import MiddlewareContext
from modules.utils.request_id_manager import request_id_manager, get_request_id


def test_real_flask_request_id():
    """测试在真实 Flask 环境中的 request_id 变化"""
    app = Flask(__name__)
    middleware = RequestIdMiddleware()
    
    collected_request_ids = []
    
    @app.route('/test', methods=['POST'])
    def test_endpoint():
        # 在路由处理函数中获取 request_id
        current_request_id = get_request_id()
        collected_request_ids.append(current_request_id)
        return {'request_id': current_request_id, 'message': 'success'}
    
    # 模拟多个请求
    with app.test_client() as client:
        for i in range(5):
            with app.test_request_context('/test', method='POST', 
                                        json={'model': f'test-model-{i}', 'messages': []}):
                # 处理中间件
                context = MiddlewareContext(request)
                context = middleware.process_request(context)
                
                # 获取生成的 request_id
                request_id_from_context = context.get_shared_data('request_id')
                request_id_from_manager = get_request_id()
                request_id_from_g = getattr(g, 'request_id', None)
                
                print(f"请求 {i+1}:")
                print(f"  上下文中的 request_id: {request_id_from_context}")
                print(f"  管理器中的 request_id: {request_id_from_manager}")
                print(f"  Flask g 中的 request_id: {request_id_from_g}")
                print(f"  三者是否一致: {request_id_from_context == request_id_from_manager == request_id_from_g}")
                print()
                
                collected_request_ids.append(request_id_from_context)
                
                # 短暂延迟确保时间戳不同
                time.sleep(0.01)
    
    # 验证所有 request_id 都是唯一的
    unique_request_ids = set(collected_request_ids)
    print(f"收集到的 request_id: {collected_request_ids}")
    print(f"唯一的 request_id 数量: {len(unique_request_ids)}")
    print(f"总请求数量: {len(collected_request_ids)}")
    
    assert len(unique_request_ids) == len(collected_request_ids), f"所有 request_id 应该都是唯一的！重复的ID: {[rid for rid in collected_request_ids if collected_request_ids.count(rid) > 1]}"
    
    # 验证每个 request_id 的格式
    for request_id in collected_request_ids:
        assert request_id is not None, "request_id 不应该为空"
        assert len(request_id) == 8, f"request_id 长度应该是8位，实际: {len(request_id)}"
        assert isinstance(request_id, str), "request_id 应该是字符串类型"
    
    print("✅ 所有测试通过！每个请求都生成了不同的 request_id。")


def test_request_id_manager_isolation():
    """测试 request_id_manager 在不同请求间的隔离性"""
    app = Flask(__name__)
    middleware = RequestIdMiddleware()
    
    request_ids_sequence = []
    
    # 模拟连续的请求
    for i in range(3):
        with app.test_request_context(f'/test/{i}', method='POST'):
            # 处理中间件
            context = MiddlewareContext(request)
            context = middleware.process_request(context)
            
            # 记录当前请求的 request_id
            current_id = get_request_id()
            request_ids_sequence.append(current_id)
            
            print(f"请求 {i+1} 的 request_id: {current_id}")
    
    # 验证每个请求的 request_id 都不同
    assert len(set(request_ids_sequence)) == len(request_ids_sequence), f"请求间的 request_id 应该都不同: {request_ids_sequence}"
    
    print("✅ request_id_manager 在不同请求间正确隔离！")


if __name__ == '__main__':
    print("=== 测试真实 Flask 环境中的 request_id 变化 ===")
    test_real_flask_request_id()
    print()
    
    print("=== 测试 request_id_manager 隔离性 ===")
    test_request_id_manager_isolation()
    print()
    
    print("🎉 所有测试完成！request_id 确实会根据请求不同而变化。")