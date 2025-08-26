# 单独测试端点风格检测函数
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

# 测试
test_cases = [
    ("messages", "anthropic"),
    ("chat/completions", "openai"),
    ("v1beta/models/gemini-pro:generateContent", "gemini")
]

print("测试端点风格检测:")
print("=" * 40)

all_correct = True
for path, expected in test_cases:
    result = detect_endpoint_style(path)
    is_correct = result == expected
    if not is_correct:
        all_correct = False
    print(f"路径: {path:<40} 结果: {result:<10} 期望: {expected:<10} {'PASS' if is_correct else 'FAIL'}")

print("\n" + "=" * 40)
print(f"所有测试{'通过' if all_correct else '失败'}!")