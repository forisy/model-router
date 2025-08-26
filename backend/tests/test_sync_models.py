import requests
import json

# 测试同步提供商模型
def test_sync_provider_models():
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
    
    # 使用访问令牌同步提供商模型
    headers = {
        "Authorization": f"Bearer {access_token}"
    }
    
    # 同步 openrouter 提供商的模型
    sync_response = requests.post("http://localhost:5000/api/admin/sync-models/openrouter", headers=headers)
    print("同步模型响应状态码:", sync_response.status_code)
    print("同步模型响应内容:")
    print(json.dumps(sync_response.json(), indent=2, ensure_ascii=False))

if __name__ == "__main__":
    test_sync_provider_models()