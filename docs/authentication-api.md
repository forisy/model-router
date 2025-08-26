# 认证 API 文档

## 概述

Model Router 提供了完整的用户认证和 API 密钥管理功能，确保系统安全访问。

## 认证机制

系统支持两种认证方式：

1. **JWT Token 认证** - 用于管理界面和管理员 API
2. **API Key 认证** - 用于模型调用 API

## 用户认证 API

### 用户注册

**POST** `/api/admin/auth/register`

注册新用户。

#### 请求参数
```json
{
  "username": "string",
  "email": "string",
  "password": "string"
}
```

#### 响应
```json
{
  "id": "integer",
  "username": "string",
  "email": "string",
  "is_admin": "boolean",
  "created_at": "datetime"
}
```

### 用户登录

**POST** `/api/admin/auth/login`

用户登录获取访问令牌。

#### 请求参数
```json
{
  "username": "string",
  "password": "string"
}
```

#### 响应
```json
{
  "access_token": "string",
  "refresh_token": "string",
  "token_type": "bearer",
  "user": {
    "id": "integer",
    "username": "string",
    "email": "string",
    "is_admin": "boolean"
  }
}
```

### 刷新令牌

**POST** `/api/admin/auth/refresh`

使用刷新令牌获取新的访问令牌。

#### 请求参数
```json
{
  "refresh_token": "string"
}
```

#### 响应
```json
{
  "access_token": "string",
  "refresh_token": "string",
  "token_type": "bearer"
}
```

### 获取当前用户信息

**GET** `/api/admin/auth/me`

获取当前认证用户的信息。

#### 请求头
```
Authorization: Bearer <access_token>
```

#### 响应
```json
{
  "id": "integer",
  "username": "string",
  "email": "string",
  "is_admin": "boolean",
  "created_at": "datetime"
}
```

### 更新用户信息

**PUT** `/api/admin/auth/profile`

更新当前用户的信息。

#### 请求头
```
Authorization: Bearer <access_token>
```

#### 请求参数
```json
{
  "username": "string",
  "email": "string"
}
```

#### 响应
```json
{
  "id": "integer",
  "username": "string",
  "email": "string",
  "is_admin": "boolean",
  "updated_at": "datetime"
}
```

### 修改密码

**POST** `/api/admin/auth/change-password`

修改用户密码。

#### 请求头
```
Authorization: Bearer <access_token>
```

#### 请求参数
```json
{
  "current_password": "string",
  "new_password": "string"
}
```

#### 响应
```json
{
  "message": "Password updated successfully"
}
```

## API 密钥管理 API

### 创建 API 密钥

**POST** `/api/admin/api-keys`

创建新的 API 密钥。

#### 请求头
```
Authorization: Bearer <admin_access_token>
```

#### 请求参数
```json
{
  "name": "string",
  "expires_at": "datetime (optional)"
}
```

#### 响应
```json
{
  "id": "string",
  "name": "string",
  "key": "string",
  "is_active": "boolean",
  "created_at": "datetime",
  "last_used": "datetime",
  "expires_at": "datetime"
}
```

### 获取 API 密钥列表

**GET** `/api/admin/api-keys`

获取所有 API 密钥列表。

#### 请求头
```
Authorization: Bearer <admin_access_token>
```

#### 响应
```json
[
  {
    "id": "string",
    "name": "string",
    "is_active": "boolean",
    "created_at": "datetime",
    "last_used": "datetime",
    "expires_at": "datetime"
  }
]
```

### 获取单个 API 密钥

**GET** `/api/admin/api-keys/{key_id}`

获取特定 API 密钥的详细信息。

#### 请求头
```
Authorization: Bearer <admin_access_token>
```

#### 响应
```json
{
  "id": "string",
  "name": "string",
  "is_active": "boolean",
  "created_at": "datetime",
  "last_used": "datetime",
  "expires_at": "datetime"
}
```

### 更新 API 密钥

**PUT** `/api/admin/api-keys/{key_id}`

更新 API 密钥信息。

#### 请求头
```
Authorization: Bearer <admin_access_token>
```

#### 请求参数
```json
{
  "name": "string",
  "is_active": "boolean"
}
```

#### 响应
```json
{
  "id": "string",
  "name": "string",
  "is_active": "boolean",
  "updated_at": "datetime"
}
```

### 删除 API 密钥

**DELETE** `/api/admin/api-keys/{key_id}`

删除指定的 API 密钥。

#### 请求头
```
Authorization: Bearer <admin_access_token>
```

#### 响应
```json
{
  "message": "API key deleted successfully"
}
```

## 使用示例

### 用户认证流程

```bash
# 1. 用户登录
curl -X POST http://localhost:5000/api/admin/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "username": "admin",
    "password": "password"
  }'

# 2. 使用访问令牌调用管理员 API
curl -X GET http://localhost:5000/api/admin/providers \
  -H "Authorization: Bearer your_access_token_here"
```

### API 密钥使用

```bash
# 1. 管理员创建 API 密钥
curl -X POST http://localhost:5000/api/admin/api-keys \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer admin_access_token" \
  -d '{
    "name": "My App Key"
  }'

# 2. 使用 API 密钥调用模型 API
curl -X POST http://localhost:5000/api/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer your_api_key_here" \
  -d '{
    "model": "openrouter/mistralai/mistral-7b-instruct",
    "messages": [{"role": "user", "content": "Hello!"}]
  }'
```

## 安全建议

1. **密码安全**
   - 使用强密码策略
   - 定期更换密码
   - 启用多因素认证（如可用）

2. **令牌管理**
   - 妥善保管访问令牌和刷新令牌
   - 设置合适的令牌过期时间
   - 在安全的环境中存储令牌

3. **API 密钥安全**
   - 为不同的应用创建独立的 API 密钥
   - 定期轮换 API 密钥
   - 立即禁用泄露的 API 密钥

4. **传输安全**
   - 始终使用 HTTPS 进行通信
   - 避免在 URL 参数中传递敏感信息
   - 验证服务器 SSL 证书