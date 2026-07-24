# AI 智能知识库

基于 RAG（检索增强生成）的 AI 智能知识库系统。

## 功能

- **文件上传**：支持 PDF / Word / Excel / PPT / TXT / Markdown / CSV
- **网页爬取**：自动提取网页正文，去重去广告
- **智能问答**：基于知识库的语义检索 + LLM 生成
- **数据更新检测**：自动识别内容变化，只更新变动的部分
- **安卓 App**：原生 Kotlin + Jetpack Compose 移动端，支持随时提问和文档管理
- **Web 管理后台**：文档管理、爬取、对话一站式

## 技术栈

| 层 | 技术 |
|---|---|
| 后端 | Python FastAPI + LangChain |
| 向量库 | ChromaDB (本地持久化) |
| LLM | DeepSeek (兼容 OpenAI API) |
| 数据库 | MySQL 8.0 |
| 缓存/队列 | Redis 7 |
| 前端 Web | React (单页 HTML) |
| 前端 移动端 | Android 原生 Kotlin + Jetpack Compose |

## 快速开始

### 1. 配置 API Key

```bash
cd backend
cp .env.example .env
# 编辑 .env，填入你的 DeepSeek API Key
```

### 2. 一键部署

```bash
# 在虚拟机上执行
sudo docker compose up -d
```

### 3. 访问

- API 文档: http://localhost:8000/docs
- Web 管理后台: http://localhost:3000
- 安卓 App: 用 Android Studio 打开 `frontend/android/`（运行说明见 `frontend/android/README.md`）

## 项目结构

```
├── backend/          # FastAPI 后端
│   ├── api/         # API 路由
│   ├── services/    # RAG、爬虫、文件处理
│   └── main.py      # 入口
├── frontend/
│   ├── admin/       # Web 管理后台 (React)
│   ├── miniapp/     # 原微信小程序（保留兼容）
│   └── android/     # Android 原生 App
├── scripts/          # 初始化 SQL、爬虫调度
└── docker-compose.yml
```

## API 接口

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/documents/upload` | 上传文件到知识库 |
| GET | `/api/documents` | 列出所有文档 |
| DELETE | `/api/documents/{doc_id}` | 删除文档 |
| POST | `/api/crawl` | 爬取单个 URL |
| POST | `/api/chat` | 对话问答 |
| GET | `/api/stats` | 知识库统计 |
