# 模型适配器配置说明

## 概述

`model_adapter_config.json` 文件用于配置模型适配器的重试策略和模型禁用策略。通过将这些配置项提取到独立的配置文件中，可以方便地维护和扩展检测规则，而无需修改代码。

## 配置结构

配置文件包含两个主要部分：

### retry (重试配置)

定义在哪些情况下不应重试请求：

- `no_retry_keywords`: 错误文本中包含这些关键词时不应重试
- `no_retry_status_codes`: 返回这些 HTTP 状态码时不应重试

### disable (禁用配置)

定义在哪些情况下应禁用模型：

- `disable_keywords`: 错误文本中包含这些关键词时应禁用模型
- `disable_status_codes`: 返回这些 HTTP 状态码时应禁用模型

## 默认配置

```json
{
  "retry": {
    "no_retry_keywords": [
      "Payment Required",
      "余额不足",
      "insufficient_quota",
      "invalid_api_key"
    ],
    "no_retry_status_codes": [
      402
    ]
  },
  "disable": {
    "disable_keywords": [
      "quota_exceeded",
      "rate_limit_exceeded",
      "insufficient_quota",
      "billing_quota_exceeded",
      "model_overloaded",
      "model_not_available"
    ],
    "disable_status_codes": [
      429,
      503
    ]
  }
}
```

## 使用方法

1. 复制 `model_adapter_config.example.json` 为 `model_adapter_config.json`
2. 根据需要修改配置项
3. 重启服务使配置生效

## 扩展性

通过这种配置方式，可以轻松添加新的关键词或状态码来适应不同提供商的错误响应格式，而无需修改代码。