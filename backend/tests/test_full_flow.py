import sys
import os
import json

# 添加backend目录到路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

def test_full_flow_with_config():
    """测试使用配置文件的完整流程"""
    
    # 从配置文件加载端点风格配置
    def load_endpoint_styles_config():
        try:
            config_path = os.path.join("data", "config", "endpoint_styles.json")
            with open(config_path, 'r', encoding='utf-8') as f:
                config = json.load(f)
                return config.get('endpoint_styles', {})
        except Exception as e:
            print(f"加载端点风格配置失败: {str(e)}")
            # 返回默认配置
            return {
                "/chat/completions": "openai",
                "/messages": "anthropic",
                "/responses": "openai",
                "/v1beta/models/{model}:generateContent": "gemini",
                "/v1beta/models/{model}:streamGenerateContent": "gemini",
                "/embeddings": "openai",
                "/rerank": "openai",
                "/images/generations": "openai"
            }
    
    ENDPOINT_STYLES = load_endpoint_styles_config()
    
    def detect_endpoint_style(endpoint_path: str) -> str:
        """
        检测端点的API风格
        
        :param endpoint_path: 端点路径
        :return: API风格字符串
        """
        # 确保路径以/开头
        if not endpoint_path.startswith("/"):
            endpoint_path = "/" + endpoint_path
        
        # 处理带有参数的路径模板
        normalized_path = endpoint_path
        if ":generateContent" in endpoint_path:
            normalized_path = "/v1beta/models/{model}:generateContent"
        elif ":streamGenerateContent" in endpoint_path:
            normalized_path = "/v1beta/models/{model}:streamGenerateContent"
        
        # 查找匹配的风格
        style = ENDPOINT_STYLES.get(normalized_path, "openai")  # 默认为openai风格
        return style
    
    def strip_prefix(url: str, prefixes: list) -> str:
        """从URL中移除前缀，优先匹配较长的前缀"""
        # 按长度排序前缀，优先匹配较长的前缀
        sorted_prefixes = sorted(prefixes, key=len, reverse=True)
        for prefix in sorted_prefixes:
            if prefix and url.startswith(f"{prefix}/"):
                return url[len(f"{prefix}/"):]
        # 如果没有匹配的前缀，移除开头的斜杠
        if url.startswith('/'):
            return url[1:]
        return url
    
    # 模拟路由处理流程
    api_prefixes = ["/api/v1", "/api", "/admin"]
    
    # 模拟请求数据
    test_requests = [
        {
            "url": "/api/v1/chat/completions",
            "model": "gpt-3.5-turbo",
            "expected_style": "openai"
        },
        {
            "url": "/api/messages",
            "model": "claude-3-haiku",
            "expected_style": "anthropic"
        },
        {
            "url": "/api/v1beta/models/gemini-pro:generateContent",
            "model": "gemini-pro",
            "expected_style": "gemini"
        }
    ]
    
    print("测试使用配置文件的完整流程:")
    print("=" * 60)
    
    request_data_list = []
    
    for request in test_requests:
        url = request["url"]
        model = request["model"]
        expected_style = request["expected_style"]
        
        # 模拟路由处理
        endpoint_path = strip_prefix(url, api_prefixes)
        endpoint_style = detect_endpoint_style(endpoint_path)
        
        # 模拟传递给模型服务的数据
        request_data = {
            "model": model,
            "_endpoint_url": endpoint_path,
            "_endpoint_style": endpoint_style
        }
        request_data_list.append(request_data)
        
        print(f"请求URL: {url}")
        print(f"  端点路径: {endpoint_path}")
        print(f"  端点风格: {endpoint_style} (期望: {expected_style})")
        print(f"  模型: {model}")
        print(f"  检测正确: {'是' if endpoint_style == expected_style else '否'}")
        print()
    
    # 模拟模型服务处理
    print("模拟模型服务处理:")
    print("-" * 40)
    
    # 模拟提供商设置
    provider_settings_examples = [
        {"id": "openai", "api_style": "openai"},
        {"id": "anthropic", "api_style": "anthropic"},
        {"id": "gemini", "api_style": "gemini"},
        {"id": "custom", "api_style": "openai"}  # 默认情况
    ]
    
    for i, provider in enumerate(provider_settings_examples):
        provider_id = provider["id"]
        provider_style = provider["api_style"]
        
        # 获取对应的请求数据
        if i < len(request_data_list):
            request_data = request_data_list[i]
            endpoint_style = request_data["_endpoint_style"]
        else:
            endpoint_style = "openai"  # 默认情况
        
        # 模拟适配器配置构建
        adapter_config = {
            "endpoint_style": endpoint_style,  # 从请求数据中获取
            "provider_style": provider_style
        }
        
        print(f"提供商: {provider_id}")
        print(f"  提供商风格: {provider_style}")
        print(f"  端点风格: {adapter_config['endpoint_style']}")
        print(f"  风格匹配: {'是' if adapter_config['endpoint_style'] == provider_style else '否'}")
        print()
    
    print("测试完成!")

if __name__ == "__main__":
    test_full_flow_with_config()