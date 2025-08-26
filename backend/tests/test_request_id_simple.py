#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试简单端点的request_id变化
"""

import requests
import time
import threading
from concurrent.futures import ThreadPoolExecutor

def test_simple_endpoint():
    """测试简单测试端点"""
    base_url = "http://localhost:5001"
    test_url = f"{base_url}/test"
    
    print("=== 测试简单端点的request_id变化 ===")
    print(f"请求URL: {test_url}")
    print()
    
    # 测试顺序请求
    print("1. 顺序请求测试:")
    for i in range(5):
        try:
            response = requests.get(test_url, timeout=10)
            request_id = response.headers.get('Request-ID', 'N/A')
            print(f"  请求 {i+1}: 状态码={response.status_code}, Request-ID={request_id}")
            if response.status_code == 200:
                data = response.json()
                print(f"    Manager ID: {data.get('request_id_from_manager', 'N/A')}")
                print(f"    Flask g ID: {data.get('request_id_from_g', 'N/A')}")
            time.sleep(0.1)  # 短暂延迟
        except Exception as e:
            print(f"  请求 {i+1} 失败: {e}")
    
    print()
    
    # 测试并发请求
    print("2. 并发请求测试:")
    def make_request(request_num):
        try:
            response = requests.get(test_url, timeout=10)
            request_id = response.headers.get('Request-ID', 'N/A')
            data = response.json() if response.status_code == 200 else {}
            manager_id = data.get('request_id_from_manager', 'N/A')
            g_id = data.get('request_id_from_g', 'N/A')
            return f"请求 {request_num}: 状态码={response.status_code}, Header-ID={request_id}, Manager-ID={manager_id}, g-ID={g_id}"
        except Exception as e:
            return f"请求 {request_num} 失败: {e}"
    
    with ThreadPoolExecutor(max_workers=3) as executor:
        futures = [executor.submit(make_request, i+1) for i in range(5)]
        for future in futures:
            print(f"  {future.result()}")
    
    print()
    
    # 测试POST请求
    print("3. POST请求测试:")
    for i in range(3):
        try:
            response = requests.post(test_url, json={'test': 'data'}, timeout=10)
            request_id = response.headers.get('Request-ID', 'N/A')
            print(f"  POST请求 {i+1}: 状态码={response.status_code}, Request-ID={request_id}")
            if response.status_code == 200:
                data = response.json()
                print(f"    Manager ID: {data.get('request_id_from_manager', 'N/A')}")
                print(f"    Flask g ID: {data.get('request_id_from_g', 'N/A')}")
            time.sleep(0.1)
        except Exception as e:
            print(f"  POST请求 {i+1} 失败: {e}")
    
    print()
    print("=== 测试完成 ===")

if __name__ == "__main__":
    test_simple_endpoint()