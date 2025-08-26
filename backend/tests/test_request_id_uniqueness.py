"""测试 request_id 唯一性

验证每个请求都会生成不同的 request_id。
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
import json
from flask import Flask
from modules.middleware.request_id_middleware import RequestIdMiddleware
from modules.middleware.base_middleware import MiddlewareContext
from modules.utils.request_id_manager import generate_request_id


def test_request_id_generation_uniqueness():
    """测试 request_id 生成的唯一性"""
    # 生成多个 request_id
    request_ids = set()
    for _ in range(100):
        request_id = generate_request_id()
        request_ids.add(request_id)
    
    # 验证所有 request_id 都是唯一的
    assert len(request_ids) == 100, "生成的 request_id 应该都是唯一的"
    
    # 验证 request_id 格式（应该是8位字符串）
    for request_id in request_ids:
        assert len(request_id) == 8, f"request_id 长度应该是8位，实际: {len(request_id)}"
        assert isinstance(request_id, str), "request_id 应该是字符串类型"


def test_request_id_middleware_uniqueness():
    """测试 RequestIdMiddleware 为不同请求生成不同的 request_id"""
    app = Flask(__name__)
    middleware = RequestIdMiddleware()
    
    request_ids = []
    
    # 模拟多个请求
    for i in range(10):
        with app.test_request_context(f'/test/{i}', method='POST', 
                                    json={'model': 'test-model', 'messages': []}):
            from flask import request
            context = MiddlewareContext(request)
            
            # 处理请求
            context = middleware.process_request(context)
            
            # 获取生成的 request_id
            request_id = context.get_shared_data('request_id')
            request_ids.append(request_id)
            
            # 验证 request_id 存在且格式正确
            assert request_id is not None, "request_id 不应该为空"
            assert len(request_id) == 8, f"request_id 长度应该是8位，实际: {len(request_id)}"
    
    # 验证所有 request_id 都是唯一的
    unique_request_ids = set(request_ids)
    assert len(unique_request_ids) == len(request_ids), f"所有 request_id 应该都是唯一的，生成的: {request_ids}"
    
    print(f"生成的唯一 request_id: {request_ids}")


if __name__ == '__main__':
    test_request_id_generation_uniqueness()
    test_request_id_middleware_uniqueness()
    print("所有测试通过！request_id 确实会根据请求不同而变化。")