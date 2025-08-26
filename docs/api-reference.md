# API 参考文档

## 概述

本文档详细描述了 Model Router 提供的所有 API 端点，包括管理 API 和开放 API。

## 认证

请参考 [认证 API 文档](authentication-api.md) 了解认证机制和相关 API。

## 管理 API

管理 API 用于系统配置和管理，需要管理员权限并通过 JWT Token 认证。

### 提供商管理

#### 获取提供商列表
**GET** `/api/admin/providers`

获取所有提供商的列表。

##### 响应
```json
[
  {
    "id": "string",
    "name": "string",
    "api_base": "string",
    "models_url": "string",
    "method": "string",
    "timeout": "integer",
    "enabled": "boolean",
    "created_at": "datetime",
    "updated_at": "datetime"
  }
]
```

#### 获取单个提供商
**GET** `/api/admin/providers/{provider_id}`

获取指定提供商的详细信息。

##### 响应
```json
{
  "id": "string",
  "name": "string",
  "api_base": "string",
  "models_url": "string",
  "method": "string",
  "timeout": "integer",
  "enabled": "boolean",
  "authentication": {
    "type": "string",
    "header": "string",
    "token": "string"
  },
  "proxy": {
    "http": "string",
    "https": "string"
  },
  "created_at": "datetime",
  "updated_at": "datetime"
}
```

#### 创建提供商
**POST** `/api/admin/providers`

创建新的提供商。

##### 请求参数
```json
{
  "id": "string",
  "name": "string",
  "api_base": "string",
  "models_url": "string",
  "method": "string",
  "timeout": "integer",
  "enabled": "boolean",
  "authentication": {
    "type": "string",
    "header": "string",
    "token": "string"
  },
  "proxy": {
    "http": "string",
    "https": "string"
  }
}
```

##### 响应
```json
{
  "id": "string",
  "name": "string",
  "api_base": "string",
  "models_url": "string",
  "method": "string",
  "timeout": "integer",
  "enabled": "boolean",
  "authentication": {
    "type": "string",
    "header": "string",
    "token": "string"
  },
  "proxy": {
    "http": "string",
    "https": "string"
  },
  "created_at": "datetime",
  "updated_at": "datetime"
}
```

#### 更新提供商
**PUT** `/api/admin/providers/{provider_id}`

更新指定提供商的信息。

##### 请求参数
```json
{
  "name": "string",
  "api_base": "string",
  "models_url": "string",
  "method": "string",
  "timeout": "integer",
  "enabled": "boolean",
  "authentication": {
    "type": "string",
    "header": "string",
    "token": "string"
  },
  "proxy": {
    "http": "string",
    "https": "string"
  }
}
```

##### 响应
```json
{
  "id": "string",
  "name": "string",
  "api_base": "string",
  "models_url": "string",
  "method": "string",
  "timeout": "integer",
  "enabled": "boolean",
  "authentication": {
    "type": "string",
    "header": "string",
    "token": "string"
  },
  "proxy": {
    "http": "string",
    "https": "string"
  },
  "created_at": "datetime",
  "updated_at": "datetime"
}
```

#### 删除提供商
**DELETE** `/api/admin/providers/{provider_id}`

删除指定提供商。

##### 响应
```json
{
  "message": "Provider deleted successfully"
}
```

#### 同步提供商模型
**POST** `/api/admin/sync-models/{provider_id}`

同步指定提供商的模型列表。

##### 响应
```json
{
  "message": "Models synchronized successfully",
  "added": "integer",
  "updated": "integer"
}
```

### 模型管理

#### 获取模型列表
**GET** `/api/admin/models`

获取所有模型的列表。

##### 查询参数
- `provider` (string, optional): 筛选指定提供商的模型
- `search_query` (string, optional): 搜索关键词
- `include_virtual` (boolean, optional): 是否包含虚拟模型

##### 响应
```json
{
  "data": [
    {
      "id": "string",
      "name": "string",
      "provider": "string",
      "type": "string",
      "enabled": "boolean",
      "deleted": "boolean",
      "max_tokens": "integer",
      "stream": "boolean",
      "created_at": "datetime",
      "updated_at": "datetime"
    }
  ]
}
```

#### 获取单个模型
**GET** `/api/admin/models/{model_id}`

获取指定模型的详细信息。

##### 响应
```json
{
  "id": "string",
  "name": "string",
  "provider": "string",
  "type": "string",
  "enabled": "boolean",
  "deleted": "boolean",
  "max_tokens": "integer",
  "stream": "boolean",
  "created_at": "datetime",
  "updated_at": "datetime"
}
```

#### 创建模型
**POST** `/api/admin/models`

创建新的模型。

##### 请求参数
```json
{
  "id": "string",
  "name": "string",
  "provider": "string",
  "type": "string",
  "enabled": "boolean",
  "max_tokens": "integer",
  "stream": "boolean"
}
```

##### 响应
```json
{
  "id": "string",
  "name": "string",
  "provider": "string",
  "type": "string",
  "enabled": "boolean",
  "deleted": "boolean",
  "max_tokens": "integer",
  "stream": "boolean",
  "created_at": "datetime",
  "updated_at": "datetime"
}
```

#### 更新模型
**PUT** `/api/admin/models/{model_id}`

更新指定模型的信息。

##### 请求参数
```json
{
  "name": "string",
  "provider": "string",
  "type": "string",
  "enabled": "boolean",
  "max_tokens": "integer",
  "stream": "boolean"
}
```

##### 响应
```json
{
  "id": "string",
  "name": "string",
  "provider": "string",
  "type": "string",
  "enabled": "boolean",
  "deleted": "boolean",
  "max_tokens": "integer",
  "stream": "boolean",
  "created_at": "datetime",
  "updated_at": "datetime"
}
```

#### 删除模型
**DELETE** `/api/admin/models/{model_id}`

删除指定模型。

##### 响应
```json
{
  "message": "Model deleted successfully"
}
```

#### 启用/禁用模型
**POST** `/api/admin/models/{model_id}/toggle`

切换模型的启用状态。

##### 请求参数
```json
{
  "enabled": "boolean"
}
```

##### 响应
```json
{
  "message": "Model enabled/disabled successfully"
}
```

### API 密钥管理

请参考 [认证 API 文档](authentication-api.md) 了解 API 密钥管理相关 API。

### 虚拟模型管理

#### 获取虚拟模型列表
**GET** `/api/admin/virtual-models`

获取所有虚拟模型的列表。

##### 响应
```json
[
  {
    "id": "string",
    "name": "string",
    "description": "string",
    "strategy": "string",
    "models": [
      {
        "model_id": "string",
        "weight": "integer"
      }
    ],
    "enabled": "boolean",
    "created_at": "datetime",
    "updated_at": "datetime"
  }
]
```

#### 获取单个虚拟模型
**GET** `/api/admin/virtual-models/{virtual_model_id}`

获取指定虚拟模型的详细信息。

##### 响应
```json
{
  "id": "string",
  "name": "string",
  "description": "string",
  "strategy": "string",
  "models": [
    {
      "model_id": "string",
      "weight": "integer"
    }
  ],
  "enabled": "boolean",
  "created_at": "datetime",
  "updated_at": "datetime"
}
```

#### 创建虚拟模型
**POST** `/api/admin/virtual-models`

创建新的虚拟模型。

##### 请求参数
```json
{
  "id": "string",
  "name": "string",
  "description": "string",
  "strategy": "string",
  "models": [
    {
      "model_id": "string",
      "weight": "integer"
    }
  ],
  "enabled": "boolean"
}
```

##### 响应
```json
{
  "id": "string",
  "name": "string",
  "description": "string",
  "strategy": "string",
  "models": [
    {
      "model_id": "string",
      "weight": "integer"
    }
  ],
  "enabled": "boolean",
  "created_at": "datetime",
  "updated_at": "datetime"
}
```

#### 更新虚拟模型
**PUT** `/api/admin/virtual-models/{virtual_model_id}`

更新指定虚拟模型的信息。

##### 请求参数
```json
{
  "name": "string",
  "description": "string",
  "strategy": "string",
  "models": [
    {
      "model_id": "string",
      "weight": "integer"
    }
  ],
  "enabled": "boolean"
}
```

##### 响应
```json
{
  "id": "string",
  "name": "string",
  "description": "string",
  "strategy": "string",
  "models": [
    {
      "model_id": "string",
      "weight": "integer"
    }
  ],
  "enabled": "boolean",
  "created_at": "datetime",
  "updated_at": "datetime"
}
```

#### 删除虚拟模型
**DELETE** `/api/admin/virtual-models/{virtual_model_id}`

删除指定虚拟模型。

##### 响应
```json
{
  "message": "Virtual model deleted successfully"
}
```

#### 启用/禁用虚拟模型
**POST** `/api/admin/virtual-models/{virtual_model_id}/toggle`

切换虚拟模型的启用状态。

##### 请求参数
```json
{
  "enabled": "boolean"
}
```

##### 响应
```json
{
  "message": "Virtual model enabled/disabled successfully"
}
```

#### 选择虚拟模型
**POST** `/api/admin/virtual-models/{virtual_model_id}/select`

将指定虚拟模型设置为当前使用的虚拟模型。

##### 响应
```json
{
  "message": "Virtual model selected successfully"
}
```

### 系统信息

#### 获取系统信息
**GET** `/api/admin/system_info`

获取系统运行信息。

##### 响应
```json
{
  "cpu": {
    "percent": "float",
    "cores": "integer",
    "freq": {
      "current": "float",
      "min": "float",
      "max": "float"
    }
  },
  "memory": {
    "total": "integer",
    "available": "integer",
    "percent": "float",
    "used": "integer",
    "free": "integer"
  },
  "disk": {
    "total": "integer",
    "used": "integer",
    "free": "integer",
    "percent": "float"
  },
  "network": {
    "bytes_sent": "integer",
    "bytes_recv": "integer"
  },
  "system": {
    "boot_time": "datetime",
    "python_version": "string",
    "platform": "string"
  }
}
```

### 用量统计

#### 获取用量记录
**GET** `/api/admin/usage`

获取用量记录列表。

##### 查询参数
- `start_date` (string, optional): 开始日期 (YYYY-MM-DD)
- `end_date` (string, optional): 结束日期 (YYYY-MM-DD)
- `model_name` (string, optional): 模型名称筛选
- `provider_id` (string, optional): 提供商ID筛选
- `limit` (integer, optional): 限制返回记录数，默认100
- `offset` (integer, optional): 偏移量，默认0

##### 响应
```json
{
  "records": [
    {
      "id": "integer",
      "model_name": "string",
      "virtual_model_name": "string",
      "provider_id": "string",
      "user_id": "string",
      "prompt_tokens": "integer",
      "completion_tokens": "integer",
      "cached_tokens": "integer",
      "audio_tokens": "integer",
      "reasoning_tokens": "integer",
      "total_tokens": "integer",
      "cost": "float",
      "timestamp": "datetime",
      "request_id": "string"
    }
  ],
  "count": "integer"
}
```

#### 获取用量统计摘要
**GET** `/api/admin/usage/summary`

获取用量统计摘要。

##### 查询参数
- `start_date` (string, optional): 开始日期 (YYYY-MM-DD)
- `end_date` (string, optional): 结束日期 (YYYY-MM-DD)
- `model_name` (string, optional): 模型名称筛选
- `provider_id` (string, optional): 提供商ID筛选

##### 响应
```json
{
  "summary": {
    "total_requests": "integer",
    "total_prompt_tokens": "integer",
    "total_completion_tokens": "integer",
    "total_cached_tokens": "integer",
    "total_audio_tokens": "integer",
    "total_reasoning_tokens": "integer",
    "total_tokens": "integer",
    "total_cost": "float",
    "avg_prompt_tokens": "float",
    "avg_completion_tokens": "float",
    "avg_cached_tokens": "float",
    "avg_audio_tokens": "float",
    "avg_reasoning_tokens": "float",
    "avg_total_tokens": "float",
    "avg_cost": "float"
  },
  "by_model": [
    {
      "model_name": "string",
      "requests": "integer",
      "prompt_tokens": "integer",
      "completion_tokens": "integer",
      "cached_tokens": "integer",
      "audio_tokens": "integer",
      "reasoning_tokens": "integer",
      "total_tokens": "integer",
      "cost": "float"
    }
  ],
  "by_provider": [
    {
      "provider_id": "string",
      "requests": "integer",
      "prompt_tokens": "integer",
      "completion_tokens": "integer",
      "cached_tokens": "integer",
      "audio_tokens": "integer",
      "reasoning_tokens": "integer",
      "total_tokens": "integer",
      "cost": "float"
    }
  ]
}
```

#### 删除旧用量记录
**DELETE** `/api/admin/usage`

删除指定天数之前的用量记录。

##### 查询参数
- `days` (integer, optional): 保留天数，默认30

##### 响应
```json
{
  "message": "string",
  "deleted_count": "integer"
}
```

### 成本策略

#### 获取成本策略
**GET** `/api/admin/pricing`

获取所有成本策略。

##### 响应
```json
{
  "providers": {
    "provider_id": {
      "models": [
        {
          "model_name": "string",
          "mode": "string",
          "token_pricing": [
            {
              "token_type": "string",
              "tiers": [
                {
                  "limit": "integer",
                  "price_per_1k": "float"
                }
              ]
            }
          ]
        }
      ]
    }
  }
}
```

#### 更新成本策略
**PUT** `/api/admin/pricing`

更新成本策略配置。

##### 请求参数
```json
{
  "providers": {
    "provider_id": {
      "models": [
        {
          "model_name": "string",
          "mode": "string",
          "token_pricing": [
            {
              "token_type": "string",
              "tiers": [
                {
                  "limit": "integer",
                  "price_per_1k": "float"
                }
              ]
            }
          ]
        }
      ]
    }
  }
}
```

##### 响应
```json
{
  "message": "Pricing configuration updated successfully"
}
```

#### 删除提供商成本策略
**DELETE** `/api/admin/pricing/providers/{provider_id}`

删除指定提供商的成本策略。

##### 响应
```json
{
  "message": "Provider pricing deleted successfully"
}
```

#### 计算成本
**POST** `/api/admin/pricing/calculate`

计算使用成本。

##### 请求参数
```json
{
  "provider_id": "string",
  "model_name": "string",
  "mode": "string",
  "token_usage": {
    "prompt": "integer",
    "completion": "integer",
    "cached": "integer",
    "audio": "integer",
    "reasoning": "integer"
  }
}
```

##### 响应
```json
{
  "cost": "float",
  "breakdown": {
    "prompt": "float",
    "completion": "float",
    "cached": "float",
    "audio": "float",
    "reasoning": "float"
  }
}
```

## 开放 API

开放 API 用于模型调用，通过 API Key 认证。

### 聊天完成

**POST** `/api/v1/chat/completions`

创建聊天完成。

#### 请求参数
```json
{
  "model": "string",
  "messages": [
    {
      "role": "string",
      "content": "string"
    }
  ],
  "temperature": "float (optional)",
  "top_p": "float (optional)",
  "max_tokens": "integer (optional)",
  "stream": "boolean (optional)",
  "mode": "string (optional)"
}
```

#### 响应
非流式响应：
```json
{
  "id": "string",
  "object": "string",
  "created": "integer",
  "model": "string",
  "choices": [
    {
      "index": "integer",
      "message": {
        "role": "string",
        "content": "string"
      },
      "finish_reason": "string"
    }
  ],
  "usage": {
    "prompt_tokens": "integer",
    "completion_tokens": "integer",
    "total_tokens": "integer"
  }
}
```

流式响应：
```
data: {"id":"chatcmpl-123","object":"chat.completion.chunk","created":1694268190,"model":"gpt-3.5-turbo-0613","choices":[{"index":0,"delta":{"role":"assistant","content":""},"finish_reason":null}]}

data: {"id":"chatcmpl-123","object":"chat.completion.chunk","created":1694268190,"model":"gpt-3.5-turbo-0613","choices":[{"index":0,"delta":{"content":"Hello"},"finish_reason":null}]}

data: {"id":"chatcmpl-123","object":"chat.completion.chunk","created":1694268190,"model":"gpt-3.5-turbo-0613","choices":[{"index":0,"delta":{},"finish_reason":"stop"}]}

data: [DONE]
```

### 嵌入

**POST** `/api/v1/embeddings`

创建嵌入。

#### 请求参数
```json
{
  "model": "string",
  "input": "string or array",
  "encoding_format": "string (optional)"
}
```

#### 响应
```json
{
  "object": "list",
  "data": [
    {
      "object": "embedding",
      "embedding": [
        "float"
      ],
      "index": "integer"
    }
  ],
  "model": "string",
  "usage": {
    "prompt_tokens": "integer",
    "total_tokens": "integer"
  }
}
```

### 重排

**POST** `/api/v1/rerank`

重排文档。

#### 请求参数
```json
{
  "model": "string",
  "query": "string",
  "documents": [
    "string"
  ],
  "top_n": "integer (optional)",
  "return_documents": "boolean (optional)"
}
```

#### 响应
```json
{
  "id": "string",
  "results": [
    {
      "index": "integer",
      "relevance_score": "float",
      "document": "string (optional)"
    }
  ]
}
```

### 图像生成

**POST** `/api/v1/images/generations`

生成图像。

#### 请求参数
```json
{
  "model": "string",
  "prompt": "string",
  "n": "integer (optional)",
  "size": "string (optional)",
  "response_format": "string (optional)"
}
```

#### 响应
```json
{
  "created": "integer",
  "data": [
    {
      "url": "string",
      "b64_json": "string (optional)"
    }
  ]
}
```

## 错误响应

所有 API 在出错时都会返回标准的错误响应格式：

```json
{
  "error": {
    "message": "string",
    "type": "string",
    "param": "string",
    "code": "string"
  }
}
```

### 常见错误码

- `400 Bad Request`: 请求参数错误
- `401 Unauthorized`: 认证失败
- `403 Forbidden`: 权限不足
- `404 Not Found`: 资源不存在
- `429 Too Many Requests`: 请求过于频繁
- `500 Internal Server Error`: 服务器内部错误
- `503 Service Unavailable`: 服务不可用

## 速率限制

为了保证服务的稳定性，API 对请求频率有一定的限制：

- 管理 API: 每分钟最多 60 次请求
- 开放 API: 每分钟最多 600 次请求

超过限制时会返回 `429 Too Many Requests` 错误。