"""演示 request_id 在实际应用中的变化

这个脚本可以用来验证在真实的应用环境中，每个请求都会生成不同的 request_id。
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import requests
import json
import time
from concurrent.futures import ThreadPoolExecutor, as_completed


def send_test_request(request_num, base_url="http://localhost:5000"):
    """发送测试请求"""
    try:
        response = requests.post(
            f"{base_url}/chat/completions",
            headers={
                "Content-Type": "application/json",
                "Authorization": "Bearer test-key"
            },
            json={
                "model": "test-model",
                "messages": [
                    {"role": "user", "content": f"这是测试请求 #{request_num}"}
                ]
            },
            timeout=10
        )
        
        # 从响应头或日志中提取 request_id（如果服务器返回的话）
        request_id = response.headers.get('X-Request-ID', 'N/A')
        
        return {
            'request_num': request_num,
            'status_code': response.status_code,
            'request_id': request_id,
            'timestamp': time.time()
        }
    except Exception as e:
        return {
            'request_num': request_num,
            'error': str(e),
            'timestamp': time.time()
        }


def demo_sequential_requests(num_requests=5):
    """演示顺序请求的 request_id 变化"""
    print(f"=== 发送 {num_requests} 个顺序请求 ===")
    
    results = []
    for i in range(num_requests):
        print(f"发送请求 #{i+1}...")
        result = send_test_request(i+1)
        results.append(result)
        
        if 'error' not in result:
            print(f"  请求 #{i+1}: 状态码 {result['status_code']}, Request-ID: {result['request_id']}")
        else:
            print(f"  请求 #{i+1}: 错误 - {result['error']}")
        
        time.sleep(0.1)  # 短暂延迟
    
    return results


def demo_concurrent_requests(num_requests=5):
    """演示并发请求的 request_id 变化"""
    print(f"\n=== 发送 {num_requests} 个并发请求 ===")
    
    results = []
    with ThreadPoolExecutor(max_workers=3) as executor:
        # 提交所有请求
        future_to_num = {executor.submit(send_test_request, i+1): i+1 for i in range(num_requests)}
        
        # 收集结果
        for future in as_completed(future_to_num):
            request_num = future_to_num[future]
            try:
                result = future.result()
                results.append(result)
                
                if 'error' not in result:
                    print(f"  请求 #{request_num}: 状态码 {result['status_code']}, Request-ID: {result['request_id']}")
                else:
                    print(f"  请求 #{request_num}: 错误 - {result['error']}")
            except Exception as e:
                print(f"  请求 #{request_num}: 异常 - {str(e)}")
    
    return results


def analyze_results(results):
    """分析请求结果"""
    print("\n=== 结果分析 ===")
    
    successful_results = [r for r in results if 'error' not in r and r.get('status_code') in [200, 201, 202]]
    failed_results = [r for r in results if 'error' in r or r.get('status_code') not in [200, 201, 202]]
    
    print(f"成功请求数: {len(successful_results)}")
    print(f"失败请求数: {len(failed_results)}")
    
    if successful_results:
        request_ids = [r['request_id'] for r in successful_results if r['request_id'] != 'N/A']
        unique_request_ids = set(request_ids)
        
        print(f"获取到的 Request-ID 数量: {len(request_ids)}")
        print(f"唯一的 Request-ID 数量: {len(unique_request_ids)}")
        
        if len(request_ids) > 0:
            print(f"Request-ID 唯一性: {'✅ 全部唯一' if len(unique_request_ids) == len(request_ids) else '❌ 存在重复'}")
            print(f"Request-ID 列表: {list(unique_request_ids)}")
        else:
            print("⚠️  服务器未返回 Request-ID 头")
    
    if failed_results:
        print("\n失败的请求:")
        for result in failed_results:
            if 'error' in result:
                print(f"  请求 #{result['request_num']}: {result['error']}")
            else:
                print(f"  请求 #{result['request_num']}: HTTP {result['status_code']}")


def main():
    """主函数"""
    print("🚀 Request-ID 变化演示")
    print("注意：此演示需要应用服务器正在运行")
    print("如果服务器未运行，将显示连接错误，这是正常的。")
    print()
    
    # 顺序请求演示
    sequential_results = demo_sequential_requests(3)
    
    # 并发请求演示
    concurrent_results = demo_concurrent_requests(3)
    
    # 分析所有结果
    all_results = sequential_results + concurrent_results
    analyze_results(all_results)
    
    print("\n💡 提示:")
    print("- 如果看到连接错误，说明服务器未运行，这不影响 request_id 机制的正确性")
    print("- 在实际运行的服务器中，每个请求都会在日志中显示不同的 request_id")
    print("- 可以查看服务器日志来验证 request_id 的唯一性")


if __name__ == '__main__':
    main()