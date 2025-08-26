# Qwen Code 开发指导手册

## 项目概述
本项目是一个基于 Flask 和 React 的 AI 模型管理与路由服务，名为 Model Router。它旨在简化 AI 模型的集成和使用，提供统一的 API 接口，并支持多提供商、模型管理、认证、用量统计和成本策略等功能。

## 技术栈
- **后端**: Python 3.11+, Flask 3.0.3, SQLAlchemy 2.0.41
- **前端**: React 18.2.0, Ant Design 5.26.7, Recharts 3.1.2, Vite 7.1.0
- **数据库**: SQLite (通过 SQLAlchemy)
- **部署**: Docker, Docker Compose

## 项目结构
- `backend/`: 后端 Flask 应用（采用洋葱架构）
  - `modules/`: 核心功能模块
    - `core/`: 核心层
      - `domain/`: 领域层（实体、值对象、领域服务）
      - `application/`: 应用层（应用服务、用例）
      - `infrastructure/`: 基础设施层（数据访问、外部服务）
      - `interfaces/`: 接口层（抽象接口定义）
      - `container.py`: 依赖注入容器
      - `service_factory.py`: 服务工厂
    - `presentation/`: 表现层
      - `controllers/`: 控制器（处理HTTP请求）
      - `route_registry.py`: 路由注册器
    - `auth/`: 认证模块（遗留，逐步迁移中）
    - `models/`: 模型管理、同步和服务模块
    - `middleware/`: 中间件
    - `utils/`: 工具函数
  - `app.py`: Flask 应用入口
  - `requirements.txt`: Python 依赖
- `frontend/`: 前端 React 应用
  - `src/`: 源代码
    - `components/`: React 组件
    - `pages/`: 页面组件
    - `services/`: API 服务调用
    - `utils/`: 工具函数
    - `App.tsx`: 主应用组件
    - `main.tsx`: 应用入口
  - `package.json`: Node.js 依赖
- `data/`: 数据和配置文件
  - `config/`: 配置 JSON 文件
  - `models.db`: SQLite 数据库文件
- `docs/`: 项目文档
- `tests/`: 测试文件

## 核心功能模块

### 后端架构（洋葱架构）

#### 核心层 (Core)
1. **领域层 (Domain)**
   - 路径: `backend/modules/core/domain/`
   - 功能: 定义业务实体、值对象和领域服务
   - 主要文件: `entities/`, `value_objects/`, `services/`

2. **应用层 (Application)**
   - 路径: `backend/modules/core/application/`
   - 功能: 应用服务和用例实现
   - 主要文件: `*_service.py` (各种应用服务)

3. **基础设施层 (Infrastructure)**
   - 路径: `backend/modules/core/infrastructure/`
   - 功能: 数据访问、外部服务集成
   - 主要文件: `repositories/`, `external_services/`

4. **接口层 (Interfaces)**
   - 路径: `backend/modules/core/interfaces/`
   - 功能: 定义抽象接口
   - 主要文件: `*_interface.py`

#### 表现层 (Presentation)
1. **认证控制器 (AuthController)**
   - 路径: `backend/modules/presentation/controllers/auth_controller.py`
   - 功能: 用户注册、登录、JWT 令牌生成与验证
   - 相关 API: `/api/admin/auth/*`

2. **API密钥控制器 (ApiKeyController)**
   - 路径: `backend/modules/presentation/controllers/api_key_controller.py`
   - 功能: 应用自身 API 密钥的创建、查询、更新、删除
   - 相关 API: `/api/admin/api-keys/*`

3. **供应商密钥池控制器 (ProviderApiKeyPoolController)**
   - 路径: `backend/modules/presentation/controllers/provider_api_key_pool_controller.py`
   - 功能: 供应商 API 密钥池管理，包括 CRUD 操作、批量管理、状态切换和连接测试
   - 相关 API: `/api/admin/api_key_pools/*`

4. **配置控制器 (ConfigController)**
   - 路径: `backend/modules/presentation/controllers/config_controller.py`
   - 功能: 系统配置管理
   - 相关 API: `/config/*`

5. **提供商控制器 (ProviderController)**
   - 路径: `backend/modules/presentation/controllers/provider_controller.py`
   - 功能: AI 提供商管理和模型同步
   - 相关 API: `/api/admin/providers/*`, `/api/admin/sync-models/*`

6. **模型控制器 (ModelController)**
   - 路径: `backend/modules/presentation/controllers/model_controller.py`
   - 功能: 模型信息管理、配置、启用/禁用
   - 相关 API: `/models/*`

7. **虚拟模型控制器 (VirtualModelController)**
   - 路径: `backend/modules/presentation/controllers/virtual_model_controller.py`
   - 功能: 虚拟模型管理
   - 相关 API: `/virtual-models/*`

8. **对话控制器 (ConversationController)**
   - 路径: `backend/modules/presentation/controllers/conversation_controller.py`
   - 功能: 处理模型调用 API（聊天、嵌入等）
   - 相关 API: `/api/v1/*`, `/api/*`, `/admin/*`

9. **系统控制器 (SystemController)**
   - 路径: `backend/modules/presentation/controllers/system_controller.py`
   - 功能: 系统监控和健康检查
   - 相关 API: `/api/admin/system_info`, `/api/admin/health`

10. **使用统计控制器 (UsageController)**
    - 路径: `backend/modules/presentation/controllers/usage_controller.py`
    - 功能: 用量记录和统计查询
    - 相关 API: `/api/admin/usage/*`, `/usage/*`

11. **定价控制器 (PricingController)**
    - 路径: `backend/modules/presentation/controllers/pricing_controller.py`
    - 功能: 成本策略管理和计算
    - 相关 API: `/pricing/*`

#### 路由管理
- **路由注册器**: `backend/modules/presentation/route_registry.py`
- **功能**: 统一管理所有控制器的路由注册，采用 Blueprint 模式
- **优势**: 职责分离、代码组织清晰、易于维护和扩展

### 前端模块
1. **页面 (pages)**
   - 路径: `frontend/src/pages/`
   - 功能: 各个功能页面的实现，如提供商管理、模型配置、API 密钥管理、供应商密钥池管理、系统监控、用量统计、成本策略等。
   - 主要文件: `ProvidersPage.tsx`, `ModelsPage.tsx`, `ApiKeysPage.tsx`, `ProviderApiKeyPoolPage.tsx`, `SystemMonitorPage.tsx`, `UsagePage.tsx`, `PricingPage.tsx`

2. **组件 (components)**
   - 路径: `frontend/src/components/`
   - 功能: 可复用的 UI 组件，如表格、表单、图表等。
   - 主要文件: `ModelTable.tsx`, `ApiKeyTable.tsx`, `ProviderApiKeyPoolTable.tsx`, `UsageChart.tsx`, `PricingCalculator.tsx`

3. **服务 (services)**
   - 路径: `frontend/src/services/`
   - 功能: 封装对后端 API 的调用。
   - 主要文件: `api.ts`, `authService.ts`, `configService.ts`, `modelService.ts`, `apiKeyService.ts`, `providerApiKeyPoolService.ts`, `systemService.ts`, `usageService.ts`, `pricingService.ts`

## 最近修复和改进

### 流式响应优化
1. **问题**: 流式响应在传输过程中存在延迟，客户端需要等待所有数据接收完毕才显示。
2. **修复**: 
   - 在`backend/modules/models/response_handlers.py`中为流式响应添加了`Transfer-Encoding: chunked`头部和`direct_passthrough=True`参数
   - 在`backend/app.py`中添加了`JSONIFY_PRETTYPRINT_REGULAR = False`配置
   - 在`backend/production_entry.py`中优化了Gunicorn配置，使用gevent worker并调整了keep-alive和timeout参数
   - 在`backend/modules/middleware/middleware_manager.py`中添加了对流式响应的特殊处理
3. **效果**: 流式响应现在能够及时输出到客户端，提升用户体验。

### 提供商配置编辑修复
1. **问题**: 编辑提供商时，如果不展开认证配置或代理配置面板，原有的配置会丢失。
2. **修复**:
   - 在`frontend/src/pages/ConfigPage.jsx`中修改了`handleEdit`和`handleOk`函数，确保即使面板未展开也会保留原有配置
   - 在`backend/modules/models/manager.py`中更新了`update_provider`方法，添加了保留原有认证和代理配置的逻辑
3. **效果**: 编辑提供商配置时不会再丢失原有的认证和代理配置。

### Ant Design Collapse组件警告修复
1. **问题**: 使用了已弃用的Collapse组件API，控制台显示警告信息。
2. **修复**: 
   - 在`frontend/src/components/admin/PricingCalculator/PricingCalculatorForm.jsx`中将Collapse组件的`children`属性替换为`items`属性
   - 在`frontend/src/components/admin/PricingCalculator/InstructionsCard.jsx`中进行了同样的修改
   - 在`frontend/src/pages/VirtualModelsPage.jsx`中进行了同样的修改
3. **效果**: 消除了控制台警告，使用了最新的Ant Design API。

## 开发流程

### 后端开发（洋葱架构）
1. **环境搭建**
   - 确保已安装 Python 3.11+。
   - 在 `backend/` 目录下运行 `pip install -r requirements.txt` 安装依赖。
   - 复制 `.env.example` 为 `.env` 并配置必要的环境变量。

2. **运行服务**
   - 在 `backend/` 目录下运行 `python app.py` 启动 Flask 服务。
   - 服务启动后会自动注册所有控制器路由，并启动模型同步服务。

3. **添加新功能（遵循洋葱架构）**
   - **领域层**: 在 `backend/modules/core/domain/` 中定义业务实体和领域服务
   - **应用层**: 在 `backend/modules/core/application/` 中实现应用服务和用例
   - **基础设施层**: 在 `backend/modules/core/infrastructure/` 中实现数据访问和外部服务
   - **表现层**: 在 `backend/modules/presentation/controllers/` 中创建新的控制器
   - **路由注册**: 在 `route_registry.py` 中注册新控制器的路由
   - **依赖注入**: 在 `service_factory.py` 中配置服务依赖

4. **控制器开发规范**
   - 继承 `BaseController` 基类
   - 实现 `register_routes(blueprint)` 方法注册路由
   - 使用依赖注入获取应用服务
   - 遵循 RESTful API 设计原则

5. **代码规范**
   - 遵循 PEP 8 代码风格和洋葱架构原则
   - 为关键函数和类添加类型注解
   - 保持层次间的依赖方向正确（外层依赖内层）
   - 为新功能编写单元测试，并放在 `tests/` 目录下

### 前端开发
1. **环境搭建**
   - 确保已安装 Node.js 18+ 和 npm。
   - 在 `frontend/` 目录下运行 `npm install` 安装依赖。

2. **运行服务**
   - 在 `frontend/` 目录下运行 `npm run dev` 启动 Vite 开发服务器。

3. **添加新功能**
   - 如果需要添加新的页面，在 `frontend/src/pages/` 目录下创建新的页面组件。
   - 如果需要添加新的可复用组件，在 `frontend/src/components/` 目录下创建。
   - 如果需要调用新的后端 API，在 `frontend/src/services/` 目录下封装 API 调用。
   - 在 `frontend/src/App.tsx` 或相关路由配置文件中添加新页面的路由。

4. **代码规范**
   - 遵循项目中已有的 TypeScript 和 React 代码风格。
   - 使用 Ant Design 组件库进行 UI 开发。
   - 为组件添加适当的类型定义。
   - 使用 `@tanstack/react-query` 进行服务端状态管理。

## 测试与部署

### 测试
- 运行后端测试: 在 `tests/` 目录下执行相应的测试脚本。
- 运行前端测试: 可以使用 Jest 和 React Testing Library 编写和运行测试 (如果项目配置了的话)。

### 部署
- 使用 Docker Compose 进行部署是推荐的方式。
- 构建和启动服务: `docker-compose up --build -d`
- 停止服务: `docker-compose down`

## 注意事项
- **架构迁移**: 项目正在从传统架构迁移到洋葱架构，部分模块（如 `auth/`, `api_keys/`）仍在迁移过程中。
- **功能分离**: API 密钥管理已分离为两个独立功能：
  - `ApiKeyController`: 管理应用自身的 API 密钥（`/api/admin/api-keys/*`）
  - `ProviderApiKeyPoolController`: 管理供应商的密钥池（`/api/admin/api_key_pools/*`）
- **路由管理**: 所有新的 API 路由都通过控制器和路由注册器管理，避免直接修改旧的路由文件。
- **依赖注入**: 使用服务工厂和依赖注入容器管理服务依赖，避免硬编码依赖关系。
- **数据库**: 项目使用 SQLite 作为数据库，数据文件位于 `data/models.db`。
- **配置管理**: 配置文件位于 `data/config/` 目录下，修改后会自动重新加载。
- **安全性**: 注意保护敏感信息，如 API 密钥，应通过环境变量或安全的方式进行配置。
- **代码规范**: 在开发过程中，请遵循洋葱架构原则和项目已有的代码结构。
- **测试**: 新功能应该包含相应的单元测试，特别是应用服务和控制器层。