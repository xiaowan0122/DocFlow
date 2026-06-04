# DocFlow (xwDocFlow) — 智能文档翻译与内容提取平台

多功能文档处理 Web 应用，支持多格式文档翻译、批量图片 OCR 和网页内容提取。

## 技术栈

| 层次 | 技术 |
|------|------|
| 前端 | React 18 + TypeScript + Ant Design 5 + Vite |
| 后端 | Python FastAPI + Celery + Redis |
| 数据库 | PostgreSQL 16 + SQLAlchemy 2.0 (async) |
| 文件存储 | MinIO (S3 兼容) |
| 翻译 | LibreTranslate（默认） + Google Translate / DeepL（可选） |
| OCR | PaddleOCR（默认） + Google Vision（可选） |

## 快速开始

### 前置条件

- Docker & Docker Compose
- Node.js 22+ (本地开发)
- Python 3.12+ (本地开发)

### 一键启动

```bash
# 启动所有服务（首次启动会拉取镜像，需要几分钟）
docker-compose up -d

# 查看服务状态
docker-compose ps

# 查看日志
docker-compose logs -f
```

### 服务端口

| 服务 | 端口 | 说明 |
|------|------|------|
| 前端 (Vite) | http://localhost:5173 | React 开发服务器 |
| 后端 (FastAPI) | http://localhost:8000 | API 服务 |
| API 文档 | http://localhost:8000/docs | Swagger UI |
| MinIO API | http://localhost:9000 | 对象存储 API |
| MinIO Console | http://localhost:9001 | 存储管理界面 |
| LibreTranslate | http://localhost:5000 | 翻译服务 |
| PaddleOCR | http://localhost:8866 | OCR 服务 |

### 本地开发

**后端：**
```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:create_app --factory --reload --port 8000
```

**Celery Worker：**
```bash
cd backend
celery -A app.tasks.celery_app worker --loglevel=info --concurrency=4
```

**前端：**
```bash
cd frontend
npm install
npm run dev
```

## 项目结构

```
├── docker-compose.yml          # 完整开发环境
├── backend/                    # FastAPI 后端
│   ├── app/
│   │   ├── main.py            # 应用入口
│   │   ├── config.py          # 配置管理
│   │   ├── database.py        # 数据库连接
│   │   ├── models/            # SQLAlchemy 模型
│   │   ├── schemas/           # Pydantic 请求/响应模型
│   │   ├── routers/           # API 路由
│   │   ├── services/          # 业务逻辑层
│   │   │   ├── translation/   # 翻译引擎
│   │   │   ├── ocr/          # OCR 引擎
│   │   │   ├── extraction/   # 网页提取
│   │   │   └── export/       # 文档导出
│   │   ├── tasks/            # Celery 异步任务
│   │   └── utils/            # 工具函数
│   └── alembic/              # 数据库迁移
├── frontend/                  # React 前端
│   └── src/
│       ├── pages/            # 页面组件
│       ├── components/       # 可复用组件
│       ├── hooks/            # 自定义 Hooks
│       ├── store/            # Zustand 状态管理
│       ├── api/              # API 调用层
│       └── router/           # 路由配置
├── paddleocr-service/        # PaddleOCR HTTP 服务
└── minio/                    # MinIO 初始化脚本
```

## 核心功能

### 1. 智能文档翻译
- 支持 PDF、Word、Markdown、TXT、JPG/PNG 格式
- 多语种互译（中/英/韩/日）+ 自动语言检测
- 保留原文档排版和段落结构

### 2. 批量图片 OCR
- 支持多图片或 ZIP/RAR 压缩包上传
- 按文件名排序依次处理
- 识别标题、列表、表格结构
- 导出为 Word、PDF、Markdown、TXT

### 3. 网页内容提取
- 输入 URL 自动提取正文
- 过滤广告和导航栏
- 转换为结构化文档下载

## API 端点概览

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | /api/health | 健康检查 |
| POST | /api/translation/document | 文档翻译 |
| POST | /api/translation/text | 文本翻译 |
| POST | /api/translation/detect-language | 语言检测 |
| POST | /api/ocr/batch | 批量 OCR |
| POST | /api/extraction/url | 网页提取 |
| GET | /api/tasks/{id}/status | 任务状态轮询 |
| GET/PUT | /api/config | 用户配置 |
