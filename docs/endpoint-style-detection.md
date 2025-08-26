# 端点风格检测功能说明

## 功能概述

为了更好地支持不同AI提供商的API规范，我们在对话路由中添加了端点风格检测功能。这个功能可以识别当前请求的URL端点对应的API风格，并将该信息传递给后续的处理流程，以便与模型提供商的接口风格进行比较和适配。

## 支持的端点风格

目前支持以下几种API风格：

1. **OpenAI风格** (`openai`) - 默认值
   - 对应端点: `/chat/completions`, `/embeddings`, `/rerank`, `/images/generations`, `/responses`
   - 适用于大多数兼容OpenAI的提供商

2. **Anthropic风格** (`anthropic`)
   - 对应端点: `/messages`
   - 适用于Anthropic的Claude系列模型

3. **Gemini风格** (`gemini`)
   - 对应端点: `/v1beta/models/{model}:generateContent`, `/v1beta/models/{model}:streamGenerateContent`
   - 适用于Google的Gemini系列模型

## 实现细节

### 1. 端点风格映射

在`conversation_routes.py`中定义了端点到风格的映射关系：

```python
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
```

### 2. 风格检测函数

```python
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
```

### 3. 数据传递

在路由处理函数中，风格信息被添加到请求数据中：

```python
# 检测端点风格
endpoint_style = detect_endpoint_style(endpoint_path)

# 将请求的 URL 和风格信息添加到数据中
data['_endpoint_url'] = endpoint_path
data['_endpoint_style'] = endpoint_style
```

## 使用示例

当客户端向以下URL发送请求时：

```
POST /api/v1/chat/completions
```

系统会识别出：
- 端点路径: `chat/completions`
- 端点风格: `openai`

这些信息会被传递给模型服务，供后续处理使用。

## 后续开发

这个功能为以下场景奠定了基础：

1. **API适配**: 根据端点风格和提供商风格进行特定的请求/响应处理
2. **参数转换**: 将请求参数转换为目标提供商期望的格式
3. **错误处理**: 根据不同风格的API规范进行特定的错误处理
4. **功能路由**: 根据风格决定是否支持某些功能