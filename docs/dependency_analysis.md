# 洋葱架构依赖关系分析

## 当前依赖违反情况

### 1. Presentation层（路由）直接依赖Infrastructure层

**违反位置：**
- `modules/auth/routes.py` 直接导入 `modules.auth.models.UserManager`
- `modules/auth/routes.py` 直接导入 `modules.models.manager.ModelManager`
- `modules/api_keys/routes.py` 直接导入 `modules.api_keys.models.ApiKeyManager`
- `modules/api_keys/routes.py` 直接导入 `modules.models.manager.ModelManager`

**问题：** 路由层（Presentation）应该只依赖Application层，不应该直接访问Infrastructure层的具体实现。

### 2. Application层部分实现仍依赖旧的Infrastructure实现

**违反位置：**
- `modules/core/application/config_management_service.py` 同时导入新旧两套依赖
- `modules/core/application/conversation_service.py` 仍然依赖 `modules.models.service.ModelService`

**问题：** Application层应该只依赖Domain层和Infrastructure接口，不应该依赖具体的Infrastructure实现。

### 3. 入口点（app.py）直接导入Infrastructure层

**违反位置：**
- `app.py` 直接导入 `modules.models.ModelManager, ModelService, ModelSyncService`

**问题：** 应用入口点应该通过依赖注入容器获取服务，而不是直接导入具体实现。

## 修复计划

### 阶段1：修复Presentation层依赖
1. 修改所有路由文件，移除对Infrastructure层的直接导入
2. 通过依赖注入容器获取Application服务
3. 确保路由只调用Application层接口

### 阶段2：完善Application层
1. 移除Application服务对旧Infrastructure实现的依赖
2. 确保所有Application服务只依赖Domain层和Infrastructure接口

### 阶段3：重构应用入口点
1. 修改app.py，移除对具体Infrastructure实现的直接导入
2. 通过服务工厂和依赖注入容器管理所有依赖

### 阶段4：验证依赖方向
1. 确保依赖方向：Presentation → Application → Domain ← Infrastructure
2. 验证没有反向依赖或跨层依赖

## 目标架构

```
Presentation Layer (routes/)
    ↓ (只依赖)
Application Layer (core/application/)
    ↓ (只依赖)
Domain Layer (core/onion/domain.py)
    ↑ (实现接口)
Infrastructure Layer (core/onion/infrastructure/)
```

## 当前状态
- ✅ Domain层已完成
- ✅ Infrastructure层已完成
- 🔄 Application层部分完成，需要清理旧依赖
- ❌ Presentation层存在依赖违反
- ❌ 应用入口点存在依赖违反