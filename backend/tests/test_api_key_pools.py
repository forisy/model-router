import requests
import json

# 测试获取API密钥池列表
def test_get_api_key_pools():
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
    print("API密钥池列表响应内容:")
    print(json.dumps(api_key_pools_response.json(), indent=2, ensure_ascii=False))

if __name__ == "__main__":
    test_get_api_key_pools()