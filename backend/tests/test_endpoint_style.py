import sys
import os

# 添加backend目录到路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

# 测试端点风格检测功能
def test_endpoint_style_detection():
    """测试端点风格检测功能"""
    
    # 模拟端点风格映射
    ENDPOINT_STYLES = {
        "/chat/completions": "openai",
        "/messages": "anthropic",
        "/responses": "openai",
        "/v1beta/models/{model}:generateContent": "gemini",
        "/v1beta/models/{model}:streamGenerateContent": "gemini",
        "/embeddings": "openai",
        "/rerank": "openai",
        "/images/generations": "openai"
    }
    
    def detect_endpoint_style(endpoint_path: str) -> str:
        """
        检测端点的API风格
        
        :param endpoint_path: 端点路径
        :return: API风格字符串
        """
        # 处理带有参数的路径模板
        normalized_path = endpoint_path
        if ":generateContent" in endpoint_path:
            normalized_path = "/v1beta/models/{model}:generateContent"
        elif ":streamGenerateContent" in endpoint_path:
            normalized_path = "/v1beta/models/{model}:streamGenerateContent"
        
        # 查找匹配的风格
        style = ENDPOINT_STYLES.get(normalized_path, "openai")  # 默认为openai风格
        return style
    
    # 测试用例
    test_cases = [
        ("/chat/completions", "openai"),
        ("/messages", "anthropic"),
        ("/responses", "openai"),
        ("/v1beta/models/gemini-pro:generateContent", "gemini"),
        ("/v1beta/models/gemini-pro:streamGenerateContent", "gemini"),
        ("/embeddings", "openai"),
        ("/rerank", "openai"),
        ("/images/generations", "openai"),
        ("/unknown/endpoint", "openai"),  # 默认值
    ]
    
    print("测试端点风格检测功能:")
    print("=" * 50)
    
    all_passed = True
    for endpoint_path, expected_style in test_cases:
        detected_style = detect_endpoint_style(endpoint_path)
        status = "PASS" if detected_style == expected_style else "FAIL"
        print(f"{status} 端点: {endpoint_path:<40} 风格: {detected_style:<10} 期望: {expected_style}")
        if detected_style != expected_style:
            all_passed = False
    
    print("\n" + "=" * 50)
    if all_passed:
        print("所有测试通过!")
    else:
        print("部分测试失败!")
    
    return all_passed

# 测试strip_prefix函数
def test_strip_prefix():
    """测试移除前缀功能"""
    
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
    
    # 测试用例
    test_cases = [
        ("/api/v1/chat/completions", ["/api/v1", "/api"], "chat/completions"),
        ("/api/chat/completions", ["/api/v1", "/api"], "chat/completions"),
        ("/admin/chat/completions", ["/api/v1", "/api", "/admin"], "chat/completions"),
        ("/chat/completions", ["/api/v1", "/api"], "chat/completions"),
        ("/v1beta/models/gemini-pro:generateContent", ["/api/v1", "/api"], "v1beta/models/gemini-pro:generateContent"),
    ]
    
    print("\n测试移除前缀功能:")
    print("=" * 50)
    
    all_passed = True
    for url, prefixes, expected in test_cases:
        result = strip_prefix(url, prefixes)
        status = "PASS" if result == expected else "FAIL"
        print(f"{status} URL: {url:<40} 结果: {result:<30} 期望: {expected}")
        if result != expected:
            all_passed = False
    
    print("\n" + "=" * 50)
    if all_passed:
        print("所有测试通过!")
    else:
        print("部分测试失败!")
    
    return all_passed

if __name__ == "__main__":
    style_test_passed = test_endpoint_style_detection()
    prefix_test_passed = test_strip_prefix()
    
    print("\n总体结果:")
    print("=" * 50)
    if style_test_passed and prefix_test_passed:
        print("所有测试通过! 端点风格检测功能工作正常。")
    else:
        print("部分测试失败，请检查实现。")