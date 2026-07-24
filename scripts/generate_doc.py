#!/usr/bin/env python3
"""生成 AI 知识库项目总结文档"""

from docx import Document
from docx.shared import Inches, Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.style import WD_STYLE_TYPE
import os

doc = Document()

# ── 页面设置 ──
for section in doc.sections:
    section.top_margin = Cm(2)
    section.bottom_margin = Cm(2)
    section.left_margin = Cm(2.5)
    section.right_margin = Cm(2.5)

style = doc.styles['Normal']
font = style.font
font.name = '微软雅黑'
font.size = Pt(11)
style.paragraph_format.line_spacing = 1.5

# ── 辅助函数 ──
def h1(text):
    p = doc.add_heading(text, level=1)
    for run in p.runs:
        run.font.size = Pt(18)
    return p

def h2(text):
    p = doc.add_heading(text, level=2)
    for run in p.runs:
        run.font.size = Pt(15)
    return p

def h3(text):
    p = doc.add_heading(text, level=3)
    for run in p.runs:
        run.font.size = Pt(13)
    return p

def para(text, bold_prefix=None):
    p = doc.add_paragraph()
    p.paragraph_format.line_spacing = 1.8
    if bold_prefix:
        r = p.add_run(bold_prefix)
        r.bold = True
        r.font.size = Pt(11)
    r = p.add_run(text)
    r.font.size = Pt(11)
    return p

def code_block(text):
    p = doc.add_paragraph()
    p.paragraph_format.line_spacing = 1.2
    p.paragraph_format.left_indent = Cm(1)
    r = p.add_run(text)
    r.font.name = 'Consolas'
    r.font.size = Pt(9)
    r.font.color.rgb = RGBColor(0x33, 0x33, 0x33)
    return p

def bullet(text, level=0):
    p = doc.add_paragraph(style='List Bullet')
    p.clear()
    r = p.add_run(text)
    r.font.size = Pt(11)
    r.font.name = '微软雅黑'
    p.paragraph_format.line_spacing = 1.6
    if level > 0:
        p.paragraph_format.left_indent = Cm(2 * level)
    return p

# ===================================================================
# 封面
# ===================================================================
for _ in range(6):
    doc.add_paragraph()

title = doc.add_paragraph()
title.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = title.add_run('AI 智能知识库系统')
r.bold = True
r.font.size = Pt(28)
r.font.color.rgb = RGBColor(0x16, 0x77, 0xFF)

subtitle = doc.add_paragraph()
subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = subtitle.add_run('项目总结文档')
r.font.size = Pt(18)
r.font.color.rgb = RGBColor(0x66, 0x66, 0x66)

doc.add_paragraph()

info = doc.add_paragraph()
info.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = info.add_run('基于 RAG 架构的私有知识库管理与智能问答平台\nPython + ChromaDB + BGE + DeepSeek + Docker')
r.font.size = Pt(11)
r.font.color.rgb = RGBColor(0x99, 0x99, 0x99)

doc.add_paragraph()
date_p = doc.add_paragraph()
date_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = date_p.add_run('2026年7月22日')
r.font.size = Pt(12)

doc.add_page_break()

# ===================================================================
# 目录页（手动）
# ===================================================================
h1('目  录')
toc_items = [
    '一、项目概述',
    '二、与通用 AI 软件的区别（为什么需要这个系统）',
    '三、技术栈与选型理由',
    '四、系统架构',
    '五、核心业务逻辑',
    '六、核心代码详解',
    '七、测试流程',
    '八、服务器部署上线详细操作',
    '九、后续运行维护与迭代',
    '十、所有遇到的问题及解决方案',
    '附录：文件清单与代码量统计',
]
for item in toc_items:
    p = doc.add_paragraph()
    p.paragraph_format.line_spacing = 2.0
    r = p.add_run(item)
    r.font.size = Pt(13)

doc.add_page_break()

# ===================================================================
# 一、项目概述
# ===================================================================
h1('一、项目概述')

para('AI 智能知识库系统是一个基于 RAG（Retrieval-Augmented Generation，检索增强生成）架构的私有知识库管理与智能问答平台。用户可以将 PDF、Word、Excel、PPT、Markdown 等文件上传到知识库，也可以输入 URL 自动爬取网页内容，系统将内容向量化存储后，支持自然语言问答——用户用中文提问，系统自动从知识库中检索最相关的内容片段，结合 DeepSeek 大模型生成精准回答，并标注信息来源。')

h2('1.1 核心功能')
bullet('文件上传与管理：支持 PDF / Word / Excel / PPT / TXT / Markdown / CSV 等格式，自动提取文本内容并分块存储')
bullet('网页爬取：输入 URL 自动抓取网页正文，支持 SPA（单页应用）渲染，使用 MD5 哈希去重')
bullet('语义检索：基于 BGE 中文语义向量模型（本地运行），精准匹配用户问题与文档内容')
bullet('流式问答：SSE 按句子边界流式输出 AI 回答，前端单条消息追加渲染，来源标注可追溯')
bullet('文件对话：针对单个文件的深度 RAG 对话，保留会话历史，统一走语义检索')
bullet('Web 管理后台：响应式单页应用，集成文档管理、网页爬取、对话问答、统计看板')
bullet('Android App：基于 Jetpack Compose 的移动端应用，通过 OkHttp 连接后端 API')
bullet('Docker 容器化部署：docker-compose 一键编排 API + Redis + Nginx')

h2('1.2 使用场景')
bullet('技术学习：爬取面试题网站、技术博客，建立个人知识库，随时提问检索')
bullet('企业文档：上传公司规范、合同协议、技术文档，日积月累成为可检索的内部知识库')
bullet('项目归档：项目文档分散在多个 PDF/Word 中，统一存储后一站式查询')
bullet('隐私需求：数据存在自有服务器上，不经过第三方 AI 平台，知识库内容完全可控')

doc.add_page_break()

# ===================================================================
# 二、与通用 AI 软件的区别
# ===================================================================
h1('二、与通用 AI 软件的区别')

para('很多人会问：DeepSeek 网页版、ChatGPT、Kimi 等通用 AI 软件本身就支持上传文件对话，为什么还要搭建这个知识库？以下是核心区别：')

h2('2.1 对比分析')

# 表格
table = doc.add_table(rows=7, cols=3)
table.style = 'Light Grid Accent 1'

headers = ['对比维度', '通用 AI 软件（DeepSeek/ChatGPT）', '本知识库系统']
for i, h in enumerate(headers):
    cell = table.rows[0].cells[i]
    cell.text = h
    for p in cell.paragraphs:
        for r in p.runs:
            r.bold = True
            r.font.size = Pt(10)

rows_data = [
    ('知识来源', '模型训练数据（公开互联网，截止到训练日）', '你自己上传的私有文档 + 爬取的指定网页'),
    ('文件持久化', '单次对话上传一个文件，刷新即丢失', '文件永久存储，自动分块索引，一次上传可反复检索'),
    ('检索方式', '全量塞入 prompt（受上下文窗口限制）', '语义向量检索 → 只取最相关 Top-K 分块 → 精准高效'),
    ('数据隐私', '文件上传到第三方服务器', '数据存储在自有阿里云服务器，不外传'),
    ('可控性', '无法指定检索范围，黑盒模型', '可按文档过滤检索范围，每个答案标注来源分块，可追溯'),
    ('定制化', '通用模型，无法针对特定领域优化', '可替换 Embedding 模型、调整分块策略、定制 prompt'),
]
for i, (dim, gen, us) in enumerate(rows_data):
    for j, text in enumerate([dim, gen, us]):
        cell = table.rows[i+1].cells[j]
        cell.text = text
        for p in cell.paragraphs:
            for r in p.runs:
                r.font.size = Pt(9)
            p.paragraph_format.space_after = Pt(4)

doc.add_paragraph()

h2('2.2 为什么不是多此一举')
para('通用 AI 软件设计目标是"通用对话"，你的系统设计目标是"私有知识库管理"。两者的核心差异在数据所有权和检索精度上。当你积累了上百个文档、成千上万个分块时，通用 AI 无法一次性塞入所有内容（超出上下文窗口），而 RAG 检索每次只取最相关的 5 个分块送入 LLM，精确高效。此外，你的数据不被第三方平台用于模型训练，这一点对企业场景尤为关键。')

doc.add_page_break()

# ===================================================================
# 三、技术栈与选型理由
# ===================================================================
h1('三、技术栈与选型理由')

h2('3.1 后端')
table = doc.add_table(rows=10, cols=3)
table.style = 'Light Grid Accent 1'
for i, h in enumerate(['技术', '版本', '选型理由']):
    table.rows[0].cells[i].text = h
    for r in table.rows[0].cells[i].paragraphs[0].runs:
        r.bold = True
        r.font.size = Pt(10)

backend_tech = [
    ('Python', '3.12', '生态最丰富，LangChain/ChromaDB/sentence-transformers 均强支持'),
    ('FastAPI', '>=0.115', '高性能异步 Web 框架，原生 SSE 支持，自动生成 Swagger 文档'),
    ('Uvicorn', '>=0.34', 'ASGI 服务器，搭配 FastAPI 实现异步流式响应'),
    ('LangChain', '>=0.3.18', '统一 LLM 调用接口，无缝切换 OpenAI / DeepSeek / 其他模型'),
    ('ChromaDB', '>=1.0.12', '轻量级向量数据库，纯 Python 实现，无需额外服务依赖'),
    ('sentence-transformers', '>=3.0', '加载 BAAI/bge-small-zh-v1.5 本地语义模型（95MB），无需 API Key'),
    ('DeepSeek API', 'deepseek-chat', '国产大模型，中文能力强，OpenAI 兼容协议，成本低'),
    ('python-docx / pypdf / openpyxl', '-', '文件解析：Word / PDF / Excel / PPT 文本提取'),
    ('httpx + readability-lxml', '-', '网页爬取：异步 HTTP + 正文提取算法'),
]
for i, (tech, ver, reason) in enumerate(backend_tech):
    for j, text in enumerate([tech, ver, reason]):
        cell = table.rows[i+1].cells[j]
        cell.text = text
        for r in cell.paragraphs[0].runs:
            r.font.size = Pt(9)

doc.add_paragraph()

h2('3.2 前端')
table2 = doc.add_table(rows=5, cols=3)
table2.style = 'Light Grid Accent 1'
for i, h in enumerate(['技术', '说明', '选型理由']):
    table2.rows[0].cells[i].text = h
    for r in table2.rows[0].cells[i].paragraphs[0].runs:
        r.bold = True

frontend_tech = [
    ('原生 HTML/CSS/JS', '单文件 429 行', '零构建步骤，无需 npm/webpack，Nginx 直接托管静态文件'),
    ('SSE 流式读取', 'ReadableStream + requestAnimationFrame', '按句子边界追加到单条消息，无闪烁刷新'),
    ('Nginx', 'alpine 镜像', '反向代理 + HTTP Basic Auth + APK 下载路由'),
    ('Android (Kotlin)', 'Jetpack Compose + OkHttp', 'Material 3 UI，内置服务器 API 地址'),
]
for i, (tech, desc, reason) in enumerate(frontend_tech):
    for j, text in enumerate([tech, desc, reason]):
        cell = table2.rows[i+1].cells[j]
        cell.text = text
        for r in cell.paragraphs[0].runs:
            r.font.size = Pt(9)

doc.add_paragraph()

h2('3.3 关键选型决策')

h3('为什么用本地 BGE 而非 OpenAI Embedding？')
bullet('成本：本地模型免费，无 API 调用费用')
bullet('隐私：文本不离开服务器，不经过第三方')
bullet('可用性：HuggingFace 镜像站解决国内网络问题（HF_ENDPOINT=https://hf-mirror.com）')
bullet('效果：BAAI/bge-small-zh-v1.5 中文语义检索效果优秀，512 维向量，模型仅 95MB')

h3('为什么用 ChromaDB 而非 Milvus/Pinecone？')
bullet('轻量：纯 Python，pip install 即用，无需 Docker 额外容器')
bullet('嵌入式：PersistentClient 直接读写本地文件，适合小规模知识库')
bullet('兼容：原生支持 LangChain 的 EmbeddingFunction 接口')

h3('为什么前端不用 React/Vue？')
bullet('复杂度匹配：单页管理后台不需要组件化框架，原生 JS 429 行即可覆盖全部功能')
bullet('零构建：无 webpack/vite 配置，直接用 Nginx 托管静态文件')
bullet('部署简单：docker build 时 COPY 文件即可，CI 秒级完成')

doc.add_page_break()

# ===================================================================
# 四、系统架构
# ===================================================================
h1('四、系统架构')

h2('4.1 整体架构图')
code_block('''
┌─────────────────────────────────────────────────────────┐
│                    客户端层                              │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  │
│  │ Web 管理后台  │  │ Android App  │  │  第三方 API   │  │
│  │ (Nginx:3000) │  │ (Jetpack)    │  │  (Swagger)   │  │
│  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘  │
│         │                 │                  │           │
├─────────┼─────────────────┼──────────────────┼───────────┤
│         ▼                 ▼                  ▼           │
│  ┌──────────────────────────────────────────────────┐   │
│  │              FastAPI 后端 (Uvicorn :8000)         │   │
│  │                                                   │   │
│  │  ┌───────────┐  ┌───────────┐  ┌─────────────┐  │   │
│  │  │ /api/chat │  │/api/crawl │  │/api/documents│  │   │
│  │  │  对话端点  │  │  爬取端点  │  │  文档管理端点 │  │   │
│  │  └─────┬─────┘  └─────┬─────┘  └──────┬──────┘  │   │
│  │        │               │               │          │   │
│  │        ▼               ▼               ▼          │   │
│  │  ┌──────────────────────────────────────────┐    │   │
│  │  │              核心服务层                     │    │   │
│  │  │  ┌────────┐ ┌────────┐ ┌─────────────┐  │    │   │
│  │  │  │  LLM   │ │Embedding│ │  Chunker    │  │    │   │
│  │  │  │DeepSeek│ │  BGE   │ │Markdown感知 │  │    │   │
│  │  │  └────────┘ └────────┘ └─────────────┘  │    │   │
│  │  │  ┌────────┐ ┌────────┐ ┌─────────────┐  │    │   │
│  │  │  │Crawler │ │  File   │ │  RAG Store  │  │    │   │
│  │  │  │httpx+JS│ │Handler │ │  ChromaDB   │  │    │   │
│  │  │  └────────┘ └────────┘ └─────────────┘  │    │   │
│  │  └──────────────────────────────────────────┘    │   │
│  └──────────────────────────────────────────────────┘   │
│                          │                               │
├──────────────────────────┼───────────────────────────────┤
│                          ▼                               │
│  ┌──────────────────────────────────────────────────┐   │
│  │              数据存储层 (Docker Volumes)           │   │
│  │  ┌────────────┐  ┌────────────┐  ┌────────────┐ │   │
│  │  │  ChromaDB  │  │   Redis    │  │  File Store │ │   │
│  │  │ 向量数据库  │  │ 会话历史   │  │  上传文件   │ │   │
│  │  └────────────┘  └────────────┘  └────────────┘ │   │
│  └──────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────┘
''')

h2('4.2 RAG 检索增强生成流程')
para('这是系统的核心工作流程：')
code_block('''
用户提问
    │
    ▼
┌─────────────────┐
│ 1. 语义向量化      │  BGE 模型将问题转为 512 维向量
└────────┬────────┘
         ▼
┌─────────────────┐
│ 2. 向量相似度检索  │  在 ChromaDB 中查找 Top-5 最相似的分块
└────────┬────────┘
         ▼
┌─────────────────┐
│ 3. 构建上下文      │  拼接检索结果 → "[1] 文档A: ..." + "[2] 文档B: ..."
└────────┬────────┘
         ▼
┌─────────────────┐
│ 4. Prompt 组装    │  System: "你是一个知识库助手..."
│                  │  User: "参考资料: ... \n 用户问题: ..."
└────────┬────────┘
         ▼
┌─────────────────┐
│ 5. LLM 生成回答   │  DeepSeek chat API 流式生成
└────────┬────────┘
         ▼
┌─────────────────┐
│ 6. SSE 流式输出   │  按句子边界发送 delta 事件 + sources 来源标注
└─────────────────┘
''')

doc.add_page_break()

# ===================================================================
# 五、核心业务逻辑
# ===================================================================
h1('五、核心业务逻辑')

h2('5.1 文档入库流程')
para('文档上传 → 文件解析提取文本 → Markdown 感知分块 → BGE 向量化 → ChromaDB 存储')
bullet('文件解析：根据扩展名调用对应的解析库（pypdf、python-docx、openpyxl、python-pptx），统一输出纯文本')
bullet('文本分块：先检测是否为 Markdown（## 标题 / ``` 代码块 / | 表格），Markdown 按 h2 切分、纯文本按段落切分')
bullet('代码块保护：分块时用 __FENCE_N__ 占位符保护围栏代码块和表格，切分后还原')
bullet('向量化：BGE 模型 encode(texts, normalize_embeddings=True) 生成 512 维归一化向量')
bullet('去重：doc_id + chunk_index + content 组合 MD5 作为 chunk id，upsert 自动去重')

h2('5.2 网页爬取流程')
para('URL 输入 → httpx 快速请求 → 如果内容不足 200 字符则 playwright 渲染 → readability-lxml 正文提取 → 清理 HTML 标签保留 img alt → content MD5 哈希 → 更新/新增文档')
bullet('两级策略：httpx 优先（快速），playwright 兜底（SPA 网站）')
bullet('URL MD5 → doc_id 去重：同一 URL 重复爬取会用 update_document 覆盖旧数据')

h2('5.3 对话问答流程')
para('用户提问 → 语义检索（可选按 doc_id 过滤）→ 拼接 context → DeepSeek LLM 流式生成 → SSE 输出。如果检索结果为空，直接返回"知识库中没有找到相关内容"。')
bullet('知识库问答：不加 doc_id 过滤，全库检索')
bullet('文件对话：按选中的 doc_id 过滤，只检索该文档的分块，保留 Redis 会话历史')

h2('5.4 流式输出策略')
para('按句子边界输出而非固定字符数：用正则 [。！？\\n] 匹配句子结尾，buffer 攒够一句就发一次 SSE 事件，保证前端渲染的是完整句子。同时发送 sources 事件告知用户检索到的信息来源块。')

doc.add_page_break()

# ===================================================================
# 六、核心代码详解
# ===================================================================
h1('六、核心代码详解')

h2('6.1 语义向量嵌入（services/embedding.py — 63行）')
para('核心类 BGEEmbedding，实现 ChromaDB 的 EmbeddingFunction 接口（__call__ / embed_documents / embed_query），底层调用 BAAI/bge-small-zh-v1.5，批量编码 + L2 归一化。模块加载时自动设置 HF_ENDPOINT 镜像解决国内网络问题。')
code_block('''
class BGEEmbedding:
    def __init__(self, model_name="BAAI/bge-small-zh-v1.5"):
        self._model = None
        self._batch_size = 32

    def _embed(self, texts):
        model = self._get_model  # 懒加载 SentenceTransformer
        for batch in chunks(texts, self._batch_size):
            embeddings = model.encode(batch, normalize_embeddings=True)
            yield from embeddings.tolist()
''')

h2('6.2 Markdown 感知分块器（services/chunker.py — 156行）')
para('TextChunker 类，核心逻辑：_is_markdown() 检测 ## / ``` / | 标记 → _split_markdown() 按 h2 切分 → _split_long_section() 保护代码块再切分 → _merge_short() 合并短块防碎片化。')
code_block('''
def _split_markdown(self, text):
    sections = re.split(r'(?=^##\\s)', body, flags=re.MULTILINE)
    for section in sections:
        if len(section) <= self.max_chunk_size * 1.2:
            chunks.append(section)  # 短节直接保留
        else:
            chunks.extend(self._split_long_section(section))  # 长节子切分
''')

h2('6.3 RAG 知识库存储（services/rag.py — 117行）')
para('KnowledgeStore 类：初始化 ChromaDB PersistentClient → 创建/获取 collection → 提供 add/update/delete/search 方法。搜索时用 collection.query 做语义相似度检索，返回带 metadata 和 distance 的结果列表。')

h2('6.4 SSE 流式输出（api/chat.py — 355行）')
para('核心协程 sse_stream()：按句子边界攒 buffer，用正则 [。！？\\n] 匹配，攒够一句就 yield SSE 事件。stream_rag_chat() 先检索后调用 sse_stream 输出 LLM 流式回答，同时发送 sources 来源标注。')
code_block('''
SENTENCE_END = re.compile(r'[。！？\\n]')

async def sse_stream(llm_stream, acc_container=None):
    buffer = ""
    for chunk in llm_stream:
        buffer += chunk.content
        if SENTENCE_END.search(buffer):
            yield f"data: {{\\"delta\\": ..., \\"done\\": false}}\\n\\n"
            buffer = ""
    if buffer: yield ...  # 尾巴
    yield f"data: {{\\"done\\": true}}\\n\\n"
''')

h2('6.5 前端 SSE 消费（frontend/admin/index.html — 429行）')
para('核心函数 readSSE()：用 ReadableStream 读取 SSE 响应，解析 data: 前缀的 JSON 事件，分别处理 delta（追加到消息）和 sources（记录来源）。sendChat() 创建一条 typing 占位消息，流式 delta 都追加到同一条，结束后转为 ai 角色。scheduleRender() 用 requestAnimationFrame 节流渲染。')
code_block('''
async function readSSE(url, body, onDelta, onDone, onError, onSources){
    var reader = response.body.getReader();
    var buffer = "";
    while(true){
        var {done, value} = await reader.read();
        buffer += decoder.decode(value, {stream: true});
        // 解析 SSE 行, 分发 delta/sources/done 事件
    }
}
''')

doc.add_page_break()

# ===================================================================
# 七、测试流程
# ===================================================================
h1('七、测试流程')

h2('7.1 本地开发测试')
bullet('启动后端：cd backend && python local_start.py → http://localhost:8000/docs')
bullet('验证健康检查：curl http://localhost:8000/health → {"status":"ok"}')
bullet('爬取网页：curl POST /api/crawl {"url":"https://xiaolincoding.com/interview/java.html"} → 返回 title/content_length')
bullet('验证文档列表：curl GET /api/documents → 确认分块数正确')
bullet('RAG 对话：curl POST /api/chat/stream {"question":"Integer缓存范围是多少"} → 检查 sources + delta')
bullet('文件对话：curl POST /api/chat/file/stream {"question":"测试","session_id":"sess_xxx","doc_id":"xxx"} → 验证 session 持久化')

h2('7.2 前端联调')
bullet('Live Server 打开 frontend/admin/index.html，Ctrl+F5 强制刷新')
bullet('文档管理 → 上传文件 → 确认列表出现，分块数 > 0')
bullet('网页爬取 → 输入 URL → 确认返回成功')
bullet('知识库问答 → 提问 → 验证：① 答案一个完整对话气泡 ② 底部有来源标签 ③ hover 显示内容预览')
bullet('文件对话 → 选择文档 → 提问 → 同上验证 + 多轮对话历史正常')

h2('7.3 服务器验证')
bullet('curl http://47.108.255.165:8000/health')
bullet('curl -sI http://47.108.255.165:3000/apk/app-debug.apk')
bullet('浏览器访问 http://47.108.255.165:3000（输入账号 admin / aibase666）')
bullet('完整走一遍上传 → 爬取 → 问答流程')

h2('7.4 常见测试问题')
bullet('ChromaDB 维度不匹配：清除 data/chroma/* 重新爬取')
bullet('前端 API_BASE 错误：本地用 http://localhost:8000，服务器用 ""（走 nginx 反向代理）')
bullet('CORS 问题：后端 CORS_ORIGINS=["*"] 已全局开放')

doc.add_page_break()

# ===================================================================
# 八、服务器部署上线
# ===================================================================
h1('八、服务器部署上线详细操作')

h2('8.1 服务器信息')
table = doc.add_table(rows=6, cols=2)
table.style = 'Light Grid Accent 1'
info_data = [
    ('IP 地址', '47.108.255.165'),
    ('操作系统', 'Alibaba Cloud Linux 3 (Anolis)'),
    ('配置', '2核 / 1.8GB / 40GB'),
    ('SSH 用户', 'root（密钥已配置 ~/.ssh/id_ed25519）'),
    ('项目路径', '/opt/ai-wtknow'),
]
for i, (k, v) in enumerate(info_data):
    table.rows[i+1].cells[0].text = k
    table.rows[i+1].cells[1].text = v
    for r in table.rows[i+1].cells[0].paragraphs[0].runs:
        r.bold = True

doc.add_paragraph()

h2('8.2 首次部署步骤')
bullet('1. 服务器安装 Docker + docker-compose')
bullet('2. scp 上传项目代码到 /opt/ai-wtknow/')
bullet('3. 创建 backend/.env，配置 DEEPSEEK_API_KEY')
bullet('4. 创建 frontend/admin/htpasswd（HTTP Basic Auth 密码文件）')
bullet('5. 启动：cd /opt/ai-wtknow && docker compose -f docker-compose.light.yml up -d --build')
bullet('6. 阿里云防火墙开放 8000 / 3000 端口')

h2('8.3 更新部署流程（代码修改后）')
para('以本次部署为例：', bold_prefix='实际操作：')
code_block('''
# 1. 上传更新的代码文件
scp backend/api/chat.py root@47.108.255.165:/opt/ai-wtknow/backend/api/
scp backend/services/embedding.py root@47.108.255.165:/opt/ai-wtknow/backend/services/
scp frontend/admin/index.html root@47.108.255.165:/opt/ai-wtknow/frontend/admin/
# ... 等所有变更文件

# 2. 重建 Docker 容器（API 需要重新 pip install + 下载模型）
ssh root@47.108.255.165
cd /opt/ai-wtknow
docker compose -f docker-compose.light.yml up -d --build api
docker compose -f docker-compose.light.yml up -d --build web-admin

# 3. 验证
curl http://localhost:8000/health
docker logs --tail 20 kb-api
''')

h2('8.4 容器配置说明')
para('docker-compose.light.yml（轻量版，不含 MySQL）包含三个服务：')
bullet('kb-api：Python 3.12-slim 镜像，单 worker uvicorn，内存限制 1.2GB')
bullet('kb-redis：Redis 7-alpine，128MB 内存，LRU 淘汰策略')
bullet('kb-web-admin：Nginx alpine，反向代理 /api/ → kb-api:8000，HTTP Basic Auth')

h2('8.5 APK 构建与分发')
para('APK 构建命令：')
code_block('''
cd frontend/android
export JAVA_HOME="D:/dev-tools/jdk21/jdk21.0.11_10"
export ANDROID_HOME="D:/adroid studio sdk"
java --class-path "gradle/wrapper/gradle-wrapper.jar" \\
  org.gradle.wrapper.GradleWrapperMain assembleDebug \\
  -PapiBaseUrl=http://47.108.255.165:8000

# 产物：app/build/outputs/apk/debug/app-debug.apk (17MB)
''')
para('APK 通过 Nginx 分发：http://47.108.255.165:3000/apk/app-debug.apk（无需密码，Content-Type 正确，手机浏览器打开直接下载安装）')

h2('8.6 常用运维命令')
code_block('''
# 查看状态
docker compose -f docker-compose.light.yml ps
docker stats --no-stream

# 查看日志
docker logs --tail 50 kb-api
docker logs -f kb-api     # 实时跟踪

# 重启
docker compose -f docker-compose.light.yml restart
docker compose -f docker-compose.light.yml up -d --build api  # 代码改动后

# 数据备份
cp -r /opt/ai-wtknow/data/ /opt/backup/data_$(date +%Y%m%d)/
''')

doc.add_page_break()

# ===================================================================
# 九、后续维护与迭代
# ===================================================================
h1('九、后续运行维护与迭代')

h2('9.1 日常维护')
bullet('监控容器状态：每天检查 docker ps 确认三个容器都在 Up')
bullet('监控内存使用：docker stats --no-stream 关注 kb-api 内存是否接近 1.2GB')
bullet('磁盘空间：df -h / 检查根分区，ChromaDB 数据约 1-2MB / 100 分块，增长很慢')
bullet('定期备份：crontab 定时执行 backup 脚本，备份 data/chroma 和 storage/files 目录')
bullet('日志轮转：Docker 日志会持续增长，配置 max-size 限制')

h2('9.2 性能优化方向')
bullet('Embedding 模型升级：bge-small → bge-base 或 bge-m3（效果更好但模型更大）')
bullet('分块策略优化：调整 CHUNK_SIZE / OVERLAP 参数，小分块减少噪声、大分块增加上下文')
bullet('检索优化：引入重排序（reranker）提升 Top-K 结果精准度')
bullet('缓存层：热门问题的答案缓存到 Redis，减少 LLM 调用')

h2('9.3 功能迭代方向')
bullet('多模态检索：支持图片/音频的语义检索（需替换为多模态 embedding 模型）')
bullet('权限系统：多用户、文档级别的访问控制')
bullet('定时爬虫：crawl_scheduler.py 完善为定时检测页面更新')
bullet('对话增强：引用高亮、答案对比、追问建议')
bullet('监控面板：Grafana 接入，可视化 API 调用量、检索耗时、LLM 消耗')
bullet('HTTPS 支持：配置 SSL 证书，避免浏览器安全警告')

h2('9.4 服务器迁移')
bullet('备份数据目录：data/chroma/ + storage/files/ + backend/.env')
bullet('scp 到新服务器，docker compose up -d 即可恢复')
bullet('如换 embedding 模型需清空 ChromaDB 重新入库')

h2('9.5 升级注意事项')
bullet('更换 embedding 模型 → 必须删除 data/chroma/* 重新生成向量（维度不同会报 InvalidArgumentError）')
bullet('Python 或依赖版本升级 → 先在本地 .codex-test-venv2 测试，确认兼容后再部署')
bullet('DeepSeek API Key 余额 → 定期检查，Key 泄露立即更换')

doc.add_page_break()

# ===================================================================
# 十、所有遇到的问题与解决方案
# ===================================================================
h1('十、所有遇到的问题及解决方案')

problems = [
    {
        'title': 'P0: MD5 哈希伪向量 → 替换为 BGE 语义模型',
        'symptom': '使用 MD5 哈希生成 384 维假向量，检索结果随机，无实际语义匹配能力。',
        'root_cause': '原始代码直接用 hashlib.md5().digest() 伪造向量。',
        'solution': '完全重写 services/embedding.py，使用 BAAI/bge-small-zh-v1.5 通过 sentence-transformers 加载本地模型，生成 512 维归一化向量。国内环境自动配置 HF_ENDPOINT 镜像。',
    },
    {
        'title': 'P1-1: SSE 流式输出断断续续',
        'symptom': '50 字符固定批大小输出，句子被截断，前端显示不流畅。',
        'root_cause': '旧版 sse_stream 按 50 字符切割，不考虑句子边界。',
        'solution': '重写 sse_stream：用正则 [。！？\\n] 按句子边界输出，积累完整句子后一次发送，前端改为单条消息追加模式。',
    },
    {
        'title': 'P1-2: 文本分块破坏 Markdown 结构',
        'symptom': '代码块、表格被从中间切开，检索结果包含残缺的代码片段。',
        'root_cause': '旧版按固定字符数 + 换行切分，不感知 Markdown 语法。',
        'solution': '重写 services/chunker.py：检测 Markdown → 按 h2 切分 → 保护代码块和表格（占位符替换）→ 合并短块。',
    },
    {
        'title': 'P1-3: 文件对话不统一走 RAG 检索',
        'symptom': '文件对话模式要么把全文塞进 prompt（超窗口），要么只传摘要（信息丢失）。',
        'root_cause': '旧版 create_session 读取文件全文生成摘要，对话时直接传摘要而非检索。',
        'solution': '统一文件对话走 RAG 检索：按 doc_id 过滤，只检索 Top-K 相关分块。简化 create_session，去掉文件读取和摘要生成。',
    },
    {
        'title': 'P1-4: 网页爬取无效 / 爬虫调度失效',
        'symptom': 'SPA 网站爬取返回空内容，定时爬虫脚本只有 3 行 stub。',
        'root_cause': '旧版只用 httpx 请求 HTML，无法执行 JS。调度脚本未实现。',
        'solution': '重写 services/crawler.py：httpx 优先 + playwright 兜底（渲染 JS），保留 img alt 文本。重写 scripts/crawl_scheduler.py 为完整增量检查脚本。',
    },
    {
        'title': 'HuggingFace 被墙 → embedding 模型下载失败',
        'symptom': '服务器上 sentence-transformers 下载模型报 Remote host forcibly closed。',
        'root_cause': 'HuggingFace 在国内被 DNS 污染，直连下载失败。',
        'solution': '在 embedding.py 模块级设置 os.environ["HF_ENDPOINT"] = "https://hf-mirror.com"，强制所有下载走国内镜像。',
    },
    {
        'title': 'Python 解释器问题 → 本地跑不起来',
        'symptom': 'VS Code Code Runner 执行报 exit code 9009，终端 python 也找不到。',
        'root_cause': '系统安装的 Python 是 Windows Store 存根，不含真实的 python.exe。Code Runner 使用 PATH 中的 python 而非 VS Code 选中的解释器。',
        'solution': '使用项目自带的 .codex-test-venv2 虚拟环境，终端直接调用 .codex-test-venv2\\Scripts\\python.exe。配置 VS Code 右下角选择该解释器，并在 terminal 中运行。',
    },
    {
        'title': 'PowerShell rm 语法错误',
        'symptom': 'Windows PowerShell 中执行 rm -rf data/chroma/* 报错。',
        'root_cause': 'PowerShell 不支持 Linux 的 rm -rf 语法。',
        'solution': '使用 Remove-Item -Recurse -Force data/chroma/*（PowerShell 语法）。',
    },
    {
        'title': 'CORS 跨域 → 前端请求失败',
        'symptom': 'Live Server (端口 3000) 打开前端，fetch localhost:8000 报 CORS 错误。',
        'root_cause': '前端 API_BASE 设为相对路径 ""，但 Live Server 无法代理到后端。',
        'solution': '本地开发时 API_BASE="http://localhost:8000"（直连后端），服务器部署时 API_BASE=""（走 Nginx 反向代理 /api/ → kb-api:8000）。后端 CORS_ORIGINS=["*"] 已全局开放。',
    },
    {
        'title': 'Crawl 端点重复入库',
        'symptom': '同一 URL 每次爬取都在 ChromaDB 创建新 doc_id，产生 5 份重复数据、450+ 分块。',
        'root_cause': '旧版用 add_document + uuid 随机生成 doc_id，不做去重。',
        'solution': '改用 content-hash 生成 doc_id（crawl_{url_md5_前12位}），调用 update_document 覆盖旧数据。先 delete 旧分块再重新 add。',
    },
    {
        'title': '前端流式输出创建多个独立消息气泡',
        'symptom': '后端每发一个 SSE delta 事件，前端就创建一条新的 AI 消息，一个回答被拆成 5-8 个对话气泡。',
        'root_cause': '旧代码在 onDelta 回调中直接 chatMessages.push({role:"ai", ...})。',
        'solution': 'sendChat() 在流开始前创建一条 typing 占位消息，所有 delta 追加到同一条的 content 字段，流结束后将 role 从 typing 改为 ai。搭配 requestAnimationFrame 节流渲染。',
    },
    {
        'title': 'API 容器 OOM → worker 进程被 kill',
        'symptom': '流式对话请求返回空或中断，docker logs 显示 Child process [8] died。',
        'root_cause': 'torch + transformers 加载后占用 790MB，2 个 worker 各需一份模型副本，800MB 内存上限不够用。',
        'solution': '① Dockerfile 改为单 worker (--workers 1) ② 设置 OMP_NUM_THREADS=1 / MKL_NUM_THREADS=1 / TOKENIZERS_PARALLELISM=false ③ docker-compose 内存上限提高到 1200MB。结果：内存从 790MB 降到 269MB。',
    },
    {
        'title': 'ChromaDB 维度不匹配',
        'symptom': '服务器上 API 报 InvalidArgumentError: Collection expecting 384, got 512。',
        'root_cause': '服务器 ChromaDB 存的是旧版 MD5 哈希生成的 384 维向量，新版 BGE 输出 512 维，维度不兼容。',
        'solution': 'docker compose stop api → rm -rf data/chroma/* → docker compose start api → 重新爬取网页入库。数据目录只存向量索引，没有原始文档，清空无实际数据损失。',
    },
    {
        'title': 'Redis 连接超时 → 文件对话报错 Network Error',
        'symptom': '前端文件对话报 "请求失败: network error"，后端日志显示 redis.exceptions.TimeoutError。',
        'root_cause': '.env 中缺少 REDIS_URL 配置，config.py 默认值 redis://192.168.159.136:6379/0 是一台废弃的旧测试服务器 IP，生产服务器连接不到。',
        'solution': '在 .env 中加入 REDIS_URL=redis://redis:6379/0，使用 Docker Compose 内部网络的服务名 "redis" 而非固定 IP。重建 API 容器后文件对话恢复。',
    },
    {
        'title': 'Nginx 配置丢失 → APK 下载 404',
        'symptom': '上传 nginx.conf 时被简化版覆盖，丢失 /apk/ 路由和 auth_basic 认证配置。',
        'root_cause': '单独 scp 时用了本地缺少 /apk/ 区块的旧版 nginx.conf。',
        'solution': '写回完整 nginx.conf：包含 auth_basic 全局认证、/api/ 无认证代理、/apk/ 无认证静态文件路由。重建 web-admin 容器。',
    },
    {
        'title': 'Gradle wrapper 属性文件缺失',
        'symptom': '构建 APK 时报 Wrapper properties file does not exist。',
        'root_cause': 'gradle/wrapper/ 目录下只有 gradle-wrapper.jar，缺少 gradle-wrapper.properties。',
        'solution': '手动创建 gradle-wrapper.properties，指定 distributionUrl 和 Gradle 8.11.1 版本。',
    },
]

for i, prob in enumerate(problems):
    h2(f'问题{i+1}：{prob["title"]}')
    para(f'现象：{prob["symptom"]}', bold_prefix='')
    para(f'根因：{prob["root_cause"]}', bold_prefix='')
    para(f'解决：{prob["solution"]}', bold_prefix='')

doc.add_page_break()

# ===================================================================
# 附录
# ===================================================================
h1('附录：文件清单与代码量统计')

para('核心代码总计约 1970+ 行（不含依赖和配置文件）：')

table = doc.add_table(rows=12, cols=3)
table.style = 'Light Grid Accent 1'
for i, h in enumerate(['文件', '行数', '职责']):
    table.rows[0].cells[i].text = h
    for r in table.rows[0].cells[i].paragraphs[0].runs:
        r.bold = True

files = [
    ('backend/api/chat.py', '355', '对话API：RAG/文件流式端点、SSE输出、Redis会话'),
    ('backend/api/documents.py', '206', '文档API：上传/删除/列表、网页爬取、统计'),
    ('backend/services/rag.py', '117', '知识库存储：ChromaDB CRUD、语义搜索'),
    ('backend/services/embedding.py', '63', 'BGE模型封装：本地向量嵌入、批量编码'),
    ('backend/services/chunker.py', '156', '文本分块：Markdown感知、代码块保护'),
    ('backend/services/crawler.py', '80', '网页爬取：httpx+playwright、正文提取'),
    ('backend/services/file_handler.py', '89', '文件解析：PDF/Word/Excel/PPT/TXT'),
    ('backend/config.py', '39', '配置管理：pydantic-settings、环境变量'),
    ('backend/main.py', '31', 'FastAPI应用入口：CORS、路由注册'),
    ('frontend/admin/index.html', '429', '管理后台：SPA单页、SSE流式、文档/爬取/对话'),
    ('frontend/android/app/...', '~400', 'Android App：Jetpack Compose、OkHttp'),
]
for i, (fpath, lines, desc) in enumerate(files):
    for j, text in enumerate([fpath, lines, desc]):
        table.rows[i+1].cells[j].text = text
        for r in table.rows[i+1].cells[j].paragraphs[0].runs:
            r.font.size = Pt(9)

doc.add_paragraph()

para('完整项目文件还包括：Dockerfile、docker-compose.yml、nginx.conf、requirements.txt、.env、scripts/crawl_scheduler.py、scripts/init.sql、DEPLOY.md、README.md 等。')

para('', bold_prefix='')
para(f'文档生成时间：2026年7月22日', bold_prefix='')

# ── 保存 ──
desktop = os.path.join(os.path.expanduser("~"), "Desktop")
filepath = os.path.join(desktop, "AI知识库项目总结文档.docx")
doc.save(filepath)
print(f"文档已保存到: {filepath}")
