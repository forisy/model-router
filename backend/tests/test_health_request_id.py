#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试健康检查端点的request_id变化
"""

import requests
import time
import threading
from concurrent.futures import ThreadPoolExecutor

def test_health_endpoint():
    """测试健康检查端点"""
    base_url = "http://localhost:5000"
    health_url = f"{base_url}/api/admin/health"
    
    print("=== 测试健康检查端点的request_id变化 ===")
    print(f"请求URL: {health_url}")
    print()
    
    # 测试顺序请求
    print("1. 顺序请求测试:")
    for i in range(5):
        try:
            response = requests.get(health_url, timeout=10)
            request_id = response.headers.get('X-Request-ID', 'N/A')
            print(f"  请求 {i+1}: 状态码={response.status_code}, Request-ID={request_id}")
            if response.status_code == 200:
                print(f"    响应内容: {response.text[:100]}...")
            time.sleep(0.1)  # 短暂延迟
        except Exception as e:
            print(f"  请求 {i+1} 失败: {e}")
    
    print()
    
    # 测试并发请求
    print("2. 并发请求测试:")
    def make_request(request_num):
        try:
            response = requests.get(health_url, timeout=10)
            request_id = response.headers.get('X-Request-ID', 'N/A')
            return f"请求 {request_num}: 状态码={response.status_code}, Request-ID={request_id}"
        except Exception as e:
            return f"请求 {request_num} 失败: {e}"
    
    with ThreadPoolExecutor(max_workers=3) as executor:
        futures = [executor.submit(make_request, i+1) for i in range(5)]
        for future in futures:
            print(f"  {future.result()}")
    
    print()
    print("=== 测试完成 ===")

if __name__ == "__main__":
    test_health_endpoint()