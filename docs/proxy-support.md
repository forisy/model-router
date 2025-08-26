# 代理支持文档

## 概述

Model Router 支持通过 HTTP/HTTPS 代理访问外部模型服务，这对于在受限网络环境中使用外部 AI 服务非常有用。

## 配置方式

### 全局代理配置

在 `data/config/config.json` 中，可以为每个提供商配置独立的代理设置：

```json
{
  "providers": {
    "openrouter": {
      "authentication": {
        "type": "bearer",
        "header": "Authorization",
        "token": "${OPENROUTER_API_KEY}"
      },
      "api_base": "https://openrouter.ai/api/v1/",
      "models_url": "https://openrouter.ai/api/v1/models",
      "method": "POST",
      "timeout": 30,
      "proxy": {
        "http": "http://proxy.company.com:8080",
        "https": "https://proxy.company.com:8080"
      }
    }
  }
}
```

### 环境变量代理配置

也可以通过环境变量设置全局代理：

```bash
# HTTP 代理
HTTP_PROXY=http://proxy.company.com:8080
HTTPS_PROXY=https://proxy.company.com:8080

# 不使用代理的地址（可选）
NO_PROXY=localhost,127.0.0.1,localaddress,.localdomain.com
```

## Web 界面配置

在 Web 管理界面中，可以通过以下步骤为提供商配置代理：

1. 进入"提供商管理"页面
2. 点击"编辑"按钮修改现有提供商或"添加提供商"
3. 在提供商配置表单中找到代理设置部分
4. 填入 HTTP 和 HTTPS 代理地址
5. 保存配置

## 代理认证

如果代理服务器需要认证，可以在代理 URL 中包含用户名和密码：

```json
{
  "proxy": {
    "http": "http://username:password@proxy.company.com:8080",
    "https": "https://username:password@proxy.company.com:8080"
  }
}
```

## 测试代理连接

在提供商配置页面，可以使用"测试连接"功能验证代理设置是否正确：

1. 配置代理信息后保存
2. 点击提供商行中的"测试"按钮
3. 系统将尝试通过代理连接到提供商的模型列表接口
4. 测试结果将显示在页面上

## 故障排除

### 常见问题

1. **代理连接超时**
   - 检查代理服务器地址和端口是否正确
   - 确认代理服务器是否可访问
   - 增加提供商的超时设置

2. **代理认证失败**
   - 检查代理用户名和密码是否正确
   - 确认代理服务器是否支持提供的认证方式

3. **SSL 证书错误**
   - 如果使用自签名证书，可能需要配置证书验证选项
   - 可以通过环境变量 `REQUESTS_CA_BUNDLE` 指定自定义 CA 证书

### 日志查看

代理相关问题可以通过查看后端服务日志来诊断：

```bash
# Docker 环境
docker-compose logs backend

# 直接运行环境
# 在 backend 目录下查看 logs/app.log
```

## 安全注意事项

1. **敏感信息保护**
   - 代理用户名和密码属于敏感信息，建议通过环境变量配置
   - 避免在配置文件中明文存储认证信息

2. **网络隔离**
   - 确保代理服务器只允许必要的网络访问
   - 定期审查代理访问日志

3. **证书验证**
   - 生产环境中应始终启用 SSL 证书验证
   - 定期更新 CA 证书

## 高级配置

### SOCKS 代理

目前 Model Router 主要支持 HTTP/HTTPS 代理。如需使用 SOCKS 代理，可以通过以下方式实现：

1. 使用支持 SOCKS 的 HTTP 代理服务器（如 Privoxy）
2. 在系统级别配置透明代理

### 负载均衡

当使用多个代理服务器时，可以通过以下方式实现简单的负载均衡：

1. 在不同时间手动切换代理配置
2. 使用外部负载均衡器分发代理请求
3. 实现自定义代理选择逻辑（需要修改源代码）