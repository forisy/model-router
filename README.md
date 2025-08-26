# Model Router

[![License](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.11%2B-blue.svg)](https://www.python.org/)
[![React](https://img.shields.io/badge/react-18.2.0-blue.svg)](https://reactjs.org/)

Model Router 是一个现代化的 AI 模型管理与路由服务，提供统一的 API 接口，支持多提供商、模型管理、认证、用量统计和成本策略等功能。该项目采用洋葱架构设计，具有良好的可扩展性和维护性。

## 🌟 核心特性

### 多提供商支持
- 支持 OpenRouter、Moonshot、DashScope、SiliconFlow、DeepSeek 等多个 AI 服务提供商
- 可动态添加、更新和删除 AI 模型提供方
- 支持为每个提供商配置独立的认证信息和 API 地址
- 支持为每个提供商配置代理设置

### 模型管理
- 自动同步提供商的模型列表
- 支持模型继承机制，可基于现有模型创建自定义配置
- 提供 Web UI 界面进行模型配置管理
- 支持模型启用/禁用状态管理

### 统一 API 接口
- 兼容 OpenAI API 格式，支持聊天、嵌入、重排、图像生成等多种能力
- 支持流式和非流式响应
- 自动处理不同提供商 API 的差异
- 支持通过模型ID直接调用模型

### 认证与安全
- 支持 Bearer Token 和 API Key 两种认证策略
- 提供密钥池管理，支持多个密钥轮询使用
- 支持从环境变量中安全地读取敏感信息
- 提供用户注册、登录和JWT令牌认证机制
- 管理员权限控制

### 系统监控
- 实时监控系统 CPU、内存、磁盘和网络使用情况
- 提供 Web UI 界面展示系统运行状态

### 用量统计
- 自动记录模型使用情况，包括提示词和完成token数
- 支持按时间、模型、提供商等维度筛选查询
- 提供图表化展示用量统计信息
- 支持用量数据导出功能

### 成本策略
- 支持为不同提供商和模型配置成本策略
- 支持多级价格阶梯，可根据使用量提供不同价格
- 支持多种Token类型定价（prompt、completion、image等）
- 支持不同模式定价（standard、thinking等）
- 提供成本计算器，可实时计算使用成本

### 虚拟模型
- 支持创建虚拟模型，将多个实际模型组合在一起
- 支持轮询和随机两种路由策略
- 自动排除最近有错误的实际模型
- 提供 Web UI 界面进行虚拟模型配置管理

## 🚀 快速开始

### 使用 Docker Compose (推荐)

```bash
# 1. 克隆项目
git clone https://github.com/your-username/model-router.git
cd model-router

# 2. 创建 .env 文件并配置环境变量
cp .env.example .env
# 编辑 .env 文件，添加您的 API 密钥

# 3. 启动整个服务栈
docker-compose up --build -d

# 4. 访问应用
# 后端管理界面: http://localhost:5000
# 前端应用界面: http://localhost:3000
```

### 直接运行 (开发环境)

#### 后端服务
```bash
cd backend
pip install -r requirements.txt
python app.py
```

#### 前端服务
```bash
cd frontend
npm install
npm run dev
```

## 📖 用户指南

### 访问 Web 管理界面
- 后端管理界面: `http://localhost:5000`
- 前端应用界面: `http://localhost:3000`

### 调用模型 API

#### 聊天模型调用
```bash
curl -X POST http://localhost:5000/api/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer your_bearer_token_here" \
  -d '{
    "model": "openrouter/mistralai/mistral-7b-instruct",
    "messages": [{"role": "user", "content": "Hello, world!"}]
  }'
```

#### 嵌入模型调用
```bash
curl -X POST http://localhost:5000/api/v1/embeddings \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer your_bearer_token_here" \
  -d '{
    "model": "openrouter/text-embedding-ada-002",
    "input": "Hello, world!"
  }'
```

### 环境变量配置

项目使用 `.env` 文件来配置环境变量。请将 `.env.example` 文件复制为 `.env` 并根据需要修改其中的值。

```bash
cp .env.example .env
```

主要环境变量说明：
- `OPENROUTER_API_KEY`: OpenRouter API 密钥
- `MOONSHOT_API_KEY`: Moonshot API 密钥
- `DASHSCOPE_API_KEY`: DashScope API 密钥
- `SILICONFLOW_API_KEY`: SiliconFlow API 密钥
- `DEEPSEEK_API_KEY`: DeepSeek API 密钥
- `JWT_SECRET_KEY`: JWT 密钥，用于用户认证
- `ACCESS_TOKEN_EXPIRE_MINUTES`: 访问令牌过期时间（分钟）
- `REFRESH_TOKEN_EXPIRE_DAYS`: 刷新令牌过期时间（天）
- `DEFAULT_ADMIN_USERNAME`: 默认管理员用户名
- `DEFAULT_ADMIN_EMAIL`: 默认管理员邮箱
- `DEFAULT_ADMIN_PASSWORD`: 默认管理员密码

## 🛠️ 开发者指南

### 项目结构

```
model-router/
├── backend/                 # 后端服务 (Flask)
│   ├── modules/             # 功能模块
│   │   ├── core/            # 核心洋葱架构层
│   │   │   ├── domain/      # 领域层（实体、值对象、领域服务）
│   │   │   ├── application/ # 应用层（应用服务、用例）
│   │   │   ├── infrastructure/ # 基础设施层（数据访问、外部服务）
│   │   │   └── interfaces/  # 接口层（抽象接口定义）
│   │   ├── presentation/    # 表现层（控制器、路由注册）
│   │   ├── auth/            # 认证模块（遗留，逐步迁移中）
│   │   ├── models/          # 模型管理、同步和服务模块
│   │   ├── middleware/      # 中间件
│   │   └── utils/           # 工具函数
│   ├── app.py               # 应用入口
│   └── requirements.txt     # Python依赖
├── frontend/                # 前端应用 (React)
│   ├── src/                 # 源代码
│   │   ├── components/      # UI组件
│   │   ├── pages/           # 页面组件
│   │   └── services/        # API服务
│   └── package.json         # Node.js依赖
├── data/                    # 数据和配置
│   ├── config/              # 配置文件
│   └── models.db            # SQLite数据库
├── docs/                    # 文档
└── tests/                   # 测试
```

### 洋葱架构说明

本项目采用洋葱架构（Onion Architecture）设计，从内到外分为以下几个层次：

1. **核心层 (Core)**：包含领域层、应用层、基础设施层和接口层
   - **领域层 (Domain)**：定义业务实体、值对象和领域服务
   - **应用层 (Application)**：实现应用服务和用例
   - **基础设施层 (Infrastructure)**：实现数据访问和外部服务
   - **接口层 (Interfaces)**：定义抽象接口

2. **表现层 (Presentation)**：包含控制器和路由注册
   - **控制器 (Controllers)**：处理HTTP请求
   - **路由注册 (Route Registry)**：统一管理所有控制器的路由注册

### 开发环境设置

#### 后端开发
```bash
# 进入后端目录
cd backend

# 安装依赖
pip install -r requirements.txt

# 运行服务
python app.py
```

#### 前端开发
```bash
# 进入前端目录
cd frontend

# 安装依赖
npm install

# 运行开发服务器
npm run dev
```

### API 文档

#### 管理 API
- `/api/admin/*` - 需要 JWT Token 认证
- 用于系统管理和配置

#### 开放 API
- `/api/v1/*` - 需要 API Key 认证
- 用于模型调用

### 添加新提供商

1. 在管理界面的提供商配置页面添加新的提供商配置
2. (可选) 实现新的认证策略（如果现有策略不满足）

### 扩展能力支持

1. 在 `data/config/endpoints.json` 中添加新的能力配置
2. 在 `modules/models/service.py` 和 `modules/models/adapter.py` 中实现对应的处理方法

### 测试

```bash
# 运行所有测试
cd backend && python -m pytest tests/

# 运行特定测试文件
cd backend && python -m pytest tests/test_model_sync.py
```

## 🐳 Docker 部署

### Docker Compose 服务架构
- `backend`: Flask 后端服务（使用 Gunicorn 作为生产级 WSGI 服务器）
- `frontend`: React 前端应用

### 构建和运行命令
```bash
# 构建并启动所有服务（生产环境）
docker-compose up --build -d

# 停止所有服务
docker-compose down

# 查看服务日志
docker-compose logs -f backend
docker-compose logs -f frontend

# 重新构建特定服务
docker-compose build backend
docker-compose build frontend

# 运行单个服务
docker-compose up -d backend
```

### 部署选项

#### 1. 生产环境部署（默认）
使用 Gunicorn 作为 WSGI 服务器，适用于生产环境：
- Docker Compose 默认使用 `Dockerfile.prod` 构建后端服务
- 配置了多进程工作模式以提高性能
- 禁用了调试模式并优化了日志记录
- 使用单独的进程管理定时任务，避免多实例问题

#### 2. 开发环境部署
使用 PyInstaller 构建独立可执行文件，适用于开发和测试：
```bash
# 使用默认 Dockerfile（开发模式）
docker build -t model-router-backend -f backend/Dockerfile backend
```

### 数据持久化
- 配置文件和数据库存储在 `data/` 目录下，该目录被挂载到容器中以实现数据持久化
- 所有数据（包括模型配置和用量统计）都存储在单一的 `data/models.db` SQLite数据库中

### 环境变量
通过 `.env` 文件传递环境变量到容器：
```env
FLASK_ENV=production
NODE_ENV=production
OPENROUTER_API_KEY=your_api_key
```

## 🤝 贡献

我们欢迎任何形式的贡献！请遵循以下步骤：

1. Fork 项目
2. 创建您的特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交您的更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 开启一个 Pull Request

### 开发流程

1. 确保您的代码遵循项目的编码规范
2. 添加适当的测试用例
3. 确保所有测试都通过
4. 更新相关文档

## 📄 许可证

本项目采用 MIT 许可证。详情请见 [LICENSE](LICENSE) 文件。

## 📞 支持

- 如果您发现 bug，请在 GitHub 上提交 [issue](https://github.com/your-username/model-router/issues)
- 如需新功能，请提交 feature request
- 欢迎加入我们的讨论

## 🙏 致谢

感谢所有为该项目做出贡献的人！

特别感谢以下开源项目：
- [Flask](https://flask.palletsprojects.com/)
- [React](https://reactjs.org/)
- [Ant Design](https://ant.design/)
- [SQLite](https://www.sqlite.org/)