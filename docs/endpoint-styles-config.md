# 端点风格配置文件功能说明

## 功能概述

为了提高系统的可维护性和灵活性，我们将端点风格映射配置从代码中移出，放入独立的配置文件中。这样可以在不修改代码的情况下调整端点风格映射关系。

## 配置文件位置

配置文件位于：`data/config/endpoint_styles.json`

## 配置文件格式

```json
{
  "endpoint_styles": {
    "/chat/completions": "openai",
    "/messages": "anthropic",
    "/responses": "openai",
    "/v1beta/models/{model}:generateContent": "gemini",
    "/v1beta/models/{model}:streamGenerateContent": "gemini",
    "/embeddings": "openai",
    "/rerank": "openai",
    "/images/generations": "openai"
  }
}
```

## 配置项说明

### endpoint_styles
定义了URL端点路径到API风格的映射关系：

- `/chat/completions` → `openai`: OpenAI风格的聊天完成端点
- `/messages` → `anthropic`: Anthropic风格的消息端点
- `/responses` → `openai`: OpenAI风格的响应端点
- `/v1beta/models/{model}:generateContent` → `gemini`: Gemini风格的内容生成端点
- `/v1beta/models/{model}:streamGenerateContent` → `gemini`: Gemini风格的流式内容生成端点
- `/embeddings` → `openai`: OpenAI风格的嵌入端点
- `/rerank` → `openai`: OpenAI风格的重排端点
- `/images/generations` → `openai`: OpenAI风格的图像生成端点

## 使用方法

系统会自动从配置文件加载端点风格映射，无需手动操作。

如果配置文件不存在或加载失败，系统会使用默认的映射配置：

```python
{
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

## 扩展性

要添加新的端点风格映射，只需编辑`endpoint_styles.json`文件，添加新的键值对即可：

```json
{
  "endpoint_styles": {
    // ... existing mappings ...
    "/new/endpoint": "new_style"
  }
}
```

## 注意事项

1. 端点路径应以`/`开头
2. 风格名称应使用小写字母
3. 修改配置文件后，需要重启服务才能生效
4. 配置文件应使用UTF-8编码