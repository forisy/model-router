import requests
import json

# 测试获取所有提供商（包括禁用的）
def test_get_all_providers():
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
    
    # 使用访问令牌获取所有提供商
    headers = {
        "Authorization": f"Bearer {access_token}"
    }
    
    providers_response = requests.get("http://localhost:5000/api/admin/providers", headers=headers)
    print("提供商列表响应状态码:", providers_response.status_code)
    print("提供商列表响应内容:")
    print(json.dumps(providers_response.json(), indent=2, ensure_ascii=False))

if __name__ == "__main__":
    test_get_all_providers()