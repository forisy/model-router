import requests
import json

# 测试更新API密钥池
def test_update_api_key_pool():
    # 首先登录获取访问令牌
    login_data = {
        "username": "admin",
        "password": "admin123"
    }
    
    login_response = requests.post("http://localhost:5000/api/admin/auth/login", json=login_data)
    if login_response.status_code != 200:
        print("登录失败:", login_response.text)
        return
        
    access_token = login_response.json()["access_token"]
    print("登录成功，访问令牌:", access_token)
    
    # 使用访问令牌获取API密钥池列表
    headers = {
        "Authorization": f"Bearer {access_token}"
    }
    
    api_key_pools_response = requests.get("http://localhost:5000/api/admin/api_key_pools", headers=headers)
    print("API密钥池列表响应状态码:", api_key_pools_response.status_code)
    
    if api_key_pools_response.status_code == 200:
        api_key_pools = api_key_pools_response.json()
        print("API密钥池列表:")
        print(json.dumps(api_key_pools, indent=2, ensure_ascii=False))
        
        # 如果有API密钥池，尝试更新第一个
        # 注意：API密钥池列表现在直接返回数组而不是包含data字段的对象
        if isinstance(api_key_pools, list) and len(api_key_pools) > 0:
            first_pool = api_key_pools[0]
            pool_id = first_pool["id"]
            provider_id = first_pool["provider_id"]
            print(f"\n尝试更新API密钥池，ID: {pool_id}, 提供商: {provider_id}")
            
            # 更新数据
            update_data = {
                "api_key": "sk-test-update-key-1234567890",
                "enabled": True
            }
            
            update_response = requests.put(
                f"http://localhost:5000/api/admin/api_key_pools/{pool_id}", 
                headers=headers, 
                json=update_data
            )
            print("更新响应状态码:", update_response.status_code)
            print("更新响应内容:")
            print(json.dumps(update_response.json(), indent=2, ensure_ascii=False))
        else:
            print("没有找到API密钥池")
    else:
        print("获取API密钥池列表失败:", api_key_pools_response.text)

if __name__ == "__main__":
    test_update_api_key_pool()