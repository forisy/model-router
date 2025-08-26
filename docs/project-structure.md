# 项目结构说明

## 后端结构 (backend/)

```
backend/
├── app.py                 # Flask 应用入口点
├── requirements.txt       # Python 依赖列表
├── modules/               # 功能模块
│   ├── auth/              # 用户认证模块
│   │   ├── routes.py      # 认证相关路由
│   │   └── strategies.py  # 认证策略实现
│   ├── api_keys/          # API 密钥管理模块
│   │   ├── models.py      # API 密钥数据模型
│   │   ├── service.py     # API 密钥业务逻辑
│   │   └── routes.py      # API 密钥相关路由
│   ├── config_management/ # 配置管理模块
│   │   ├── models.py      # 配置数据模型
│   │   ├── service.py     # 配置业务逻辑
│   │   └── routes.py      # 配置相关路由
│   ├── models/            # 模型管理模块
│   │   ├── models.py      # 模型数据模型
│   │   ├── service.py     # 模型业务逻辑
│   │   ├── sync_service.py# 模型同步服务
│   │   ├── model_adapter.py# 模型适配器
│   │   └── model_service.py# 模型服务
│   ├── routes/            # 核心 API 路由
│   │   └── conversation.py# 对话相关路由
│   ├── system/            # 系统监控模块
│   │   └── routes.py      # 系统信息路由
│   ├── usage/             # 用量统计模块
│   │   ├── models.py      # 用量数据模型
│   │   ├── service.py     # 用量业务逻辑
│   │   └── routes.py      # 用量相关路由
│   ├── pricing/           # 成本策略模块
│   │   ├── models.py      # 定价数据模型
│   │   ├── service.py     # 定价业务逻辑
│   │   └── routes.py      # 定价相关路由
│   ├── middleware/        # 中间件
│   │   └── auth_middleware.py # 认证中间件
│   └── utils/             # 工具函数
└── data/                  # 数据文件
    ├── config/            # 配置文件
    └── models.db          # SQLite 数据库
```

## 前端结构 (frontend/)

```
frontend/
├── package.json           # Node.js 依赖和脚本
├── vite.config.js         # Vite 配置
├── index.html             # HTML 入口文件
└── src/                   # 源代码
    ├── main.jsx           # React 应用入口
    ├── App.jsx            # 主应用组件
    ├── App.css            # 应用样式
    ├── index.css          # 全局样式
    ├── contexts/          # React Context
    ├── components/        # 可复用组件
    │   ├── admin/         # 管理界面组件
    │   │   ├── Config/    # 配置管理组件
    │   │   ├── Models/    # 模型管理组件
    │   │   ├── ApiKeys/   # API密钥管理组件
    │   │   ├── Chat/      # 聊天测试组件
    │   │   ├── Usage/     # 用量统计组件
    │   │   ├── Pricing/   # 成本策略组件
    │   │   ├── System/    # 系统监控组件
    │   │   └── VirtualModels/ # 虚拟模型组件
    │   └── common/        # 通用组件
    ├── pages/             # 页面组件
    ├── services/          # API 服务调用
    └── utils/             # 工具函数
```

## 配置文件结构 (data/config/)

```
data/config/
├── config.json                  # 提供商配置
├── endpoints.json               # API 端点配置
├── pricing.json                 # 成本策略配置
├── virtual_models.json          # 虚拟模型配置
└── model_adapter_config.json    # 模型适配器重试和禁用策略配置
```

## 文档结构 (docs/)

```
docs/
├── project-structure.md   # 项目结构说明
├── proxy-support.md       # 代理支持文档
├── authentication-api.md  # 认证 API 文档
└── api-reference.md       # API 参考文档
```

## 测试结构 (tests/)

```
tests/
├── test_model_sync.py     # 模型同步测试
├── test_pricing.py        # 成本策略测试
├── test_auth.py          # 认证测试
└── run_tests.py          # 测试运行器
```