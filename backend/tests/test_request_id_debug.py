#!/usr/bin/env python3

import requests
import json

def test_health_endpoint():
    """测试健康检查端点的Request-ID"""
    url = "http://localhost:5000/api/admin/health"
    
    print("=== 调试健康检查端点的Request-ID ===")
    print(f"请求URL: {url}")
    
    try:
        response = requests.get(url)
        
        print(f"\n状态码: {response.status_code}")
        print(f"所有响应头:")
        for header, value in response.headers.items():
            print(f"  {header}: {value}")
        
        print(f"\n查找Request-ID相关头部:")
        request_id_headers = [
            'X-Request-ID', 'X-Request-Id', 'Request-ID', 'Request-Id'
        ]
        
        found_request_id = False
        for header in request_id_headers:
            if header in response.headers:
                print(f"  找到: {header} = {response.headers[header]}")
                found_request_id = True
        
        if not found_request_id:
            print("  未找到任何Request-ID相关头部")
        
        print(f"\n响应内容 (前200字符):")
        print(response.text[:200] + "..." if len(response.text) > 200 else response.text)
        
    except Exception as e:
        print(f"请求失败: {str(e)}")

if __name__ == "__main__":
    test_health_endpoint()