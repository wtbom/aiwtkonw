import json
import asyncio
import re
import redis
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from services.rag import KnowledgeStore
from services.llm import get_llm
from config import get_settings
from langchain_core.prompts import ChatPromptTemplate

router = APIRouter(prefix="/chat", tags=["chat"])
store = KnowledgeStore()


# ── Redis 会话存储 ──────────────────────────────────────

class SessionStore:
    """基于 Redis 的对话会话管理"""

    def __init__(self):
        settings = get_settings()
        redis_url = settings.REDIS_URL.replace("redis://", "redis://")
        self.client = redis.from_url(redis_url, decode_responses=True)
        self.ttl = 86400  # 24小时过期

    def _key(self, session_id: str) -> str:
        return f"session:{session_id}"

    def get_history(self, session_id: str) -> list:
        raw = self.client.get(self._key(session_id))
        if raw is None:
            return None
        return json.loads(raw)

    def set_history(self, session_id: str, history: list):
        key = self._key(session_id)
        pipe = self.client.pipeline()
        pipe.setex(key, self.ttl, json.dumps(history, ensure_ascii=False))
        pipe.execute()

    def create_session(self, session_id: str, doc_id: str = None, title: str = None):
        """创建新会话，关联文件"""
        meta = {"doc_id": doc_id, "title": title}
        meta["created_at"] = __import__("time").time()
        pipe = self.client.pipeline()
        pipe.setex(f"session_meta:{session_id}", self.ttl, json.dumps(meta, ensure_ascii=False))
        pipe.setex(self._key(session_id), self.ttl, json.dumps([], ensure_ascii=False))
        pipe.execute()
        return meta


session_store = SessionStore()


# ── SSE 流式输出 ──────────────────────────────────────

SENTENCE_END = re.compile(r'[。！？\n]')

async def sse_stream(llm_stream, acc_container=None):
    """按句子边界流式输出 SSE 事件。
    如果传入 acc_container (list)，会在流结束后将完整文本存入 acc_container[0]."""
    accumulated = ""
    buffer = ""
    for chunk in llm_stream:
        if hasattr(chunk, "content"):
            text_chunk = chunk.content if chunk.content is not None else ""
        else:
            text_chunk = str(chunk) if chunk else ""
        accumulated += text_chunk
        buffer += text_chunk
        if SENTENCE_END.search(buffer):
            yield f"data: {{\"delta\": {json.dumps(buffer, ensure_ascii=False)}, \"done\": false}}\n\n"
            await asyncio.sleep(0.01)
            buffer = ""
        await asyncio.sleep(0)
    if buffer:
        yield f"data: {{\"delta\": {json.dumps(buffer, ensure_ascii=False)}, \"done\": false}}\n\n"
    yield f"data: {{\"done\": true}}\n\n"
    if acc_container is not None:
        acc_container.append(accumulated)


async def stream_rag_chat(question: str, doc_id: str = None):
    """RAG 对话流式生成器"""
    filters = {}
    if doc_id:
        filters["doc_id"] = doc_id

    results = store.search(question, filters=filters)
    if not results:
        delta = "知识库中没有找到相关内容。请尝试换个问法，或先上传相关文档。"
        yield f"data: {{\"delta\": {json.dumps(delta, ensure_ascii=False)}, \"done\": false}}\n\n"
        yield f"data: {{\"done\": true}}\n\n"
        return

    context_parts = []
    for i, r in enumerate(results):
        context_parts.append(f"[{i+1}] {r['title']} (来源: {r['doc_id']}):\n{r['content']}")
    context = "\n\n".join(context_parts)

    # 发送 sources info（retrieval 信息）
    sources_data = [
        {"title": r["title"], "doc_id": r["doc_id"], "chunk_index": r["chunk_index"], "content_preview": r["content"][:120]}
        for r in results
    ]
    yield f"data: {{\"sources\": {json.dumps(sources_data, ensure_ascii=False)}}}\n\n"

    messages = [
        {"role": "system", "content": "你是一个智能知识库助手。请基于以下参考资料回答用户的问题。\n\n要求：\n1. 只基于参考资料回答，不要编造信息\n2. 如果资料中找不到答案，如实说\"知识库中没有找到相关信息\"\n3. 回答要简洁、有条理\n4. 在回答末尾标注引用的资料来源编号 [1] [2]"},
        {"role": "user", "content": f"参考资料：\n{context}\n\n用户问题：{question}"},
    ]
    acc = []
    async for event in sse_stream(get_llm().stream(messages), acc):
        yield event


async def stream_file_chat(session_id: str, question: str, doc_id: str = None):
    """文件对话流式生成器 — 统一走 RAG 检索"""
    history = session_store.get_history(session_id)

    if history is None:
        meta = session_store.create_session(session_id, doc_id)
        history = []

    # 统一走 RAG 检索
    filters = {"doc_id": doc_id} if doc_id else {}
    results = store.search(question, filters=filters)
    if not results:
        delta = "知识库中没有找到相关内容。请尝试换个问法，或先上传相关文档。"
        yield f"data: {{\"delta\": {json.dumps(delta, ensure_ascii=False)}, \"done\": false}}\n\n"
        yield f"data: {{\"done\": true}}\n\n"
        return

    context_parts = []
    for i, r in enumerate(results):
        context_parts.append(f"[{i+1}] {r['title']} (来源: {r['doc_id']}):\n{r['content']}")
    context = "\n\n".join(context_parts)

    prompt_template = ChatPromptTemplate.from_messages([
        ("system", """你是一个智能知识库助手。请基于以下参考资料回答用户的问题。

要求：
1. 只基于参考资料回答，不要编造信息
2. 如果资料中找不到答案，如实说"知识库中没有找到相关信息"
3. 回答要简洁、有条理
4. 在回答末尾标注引用的资料来源编号 [1] [2]"""),
        ("human", "参考资料：\n{context}\n\n对话历史：{history}\n\n用户问题：{question}"),
    ])

    history_text = "\n".join(
        f"{'用户' if m['role'] == 'user' else '助手'}: {m['content']}"
        for m in history[-6:] if m.get("content")
    )

    messages = [
        {"role": "system", "content": "你是一个智能知识库助手。请基于以下参考资料回答用户的问题。\n\n要求：\n1. 只基于参考资料回答，不要编造信息\n2. 如果资料中找不到答案，如实说\"知识库中没有找到相关信息\"\n3. 回答要简洁、有条理\n4. 在回答末尾标注引用的资料来源编号 [1] [2]"},
        {"role": "user", "content": f"参考资料：\n{context}\n\n对话历史：{history_text}\n\n用户问题：{question}"},
    ]
    acc = []
    async for event in sse_stream(get_llm().stream(messages), acc):
        yield event
    accumulated = acc[0] if acc else ""

    history.append({"role": "assistant", "content": accumulated})
    session_store.set_history(session_id, history)


# ── 请求/响应模型 ──────────────────────────────────────

class ChatRequest(BaseModel):
    question: str
    doc_id: str | None = None  # 可选，限制只搜某个文档


class SourceItem(BaseModel):
    content: str
    title: str
    doc_id: str
    chunk_index: int


class ChatResponse(BaseModel):
    answer: str
    sources: list[SourceItem]


class FileChatRequest(BaseModel):
    question: str
    session_id: str
    doc_id: str | None = None


class FileChatResponse(BaseModel):
    answer: str
    sources: list = []


class SessionMeta(BaseModel):
    session_id: str
    doc_id: str | None = None
    title: str | None = None


# ── 原有 RAG 对话端点 ──────────────────────────────────

@router.post("", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """对话问答 - RAG 检索 + LLM 生成"""
    if not request.question.strip():
        raise HTTPException(status_code=400, detail="问题不能为空")

    filters = {}
    if request.doc_id:
        filters["doc_id"] = request.doc_id

    results = store.search(request.question, filters=filters)
    if not results:
        return ChatResponse(
            answer="知识库中没有找到相关内容。请尝试换个问法，或先上传相关文档。",
            sources=[],
        )

    context_parts = []
    for i, r in enumerate(results):
        context_parts.append(f"[{i+1}] {r['title']} (来源: {r['doc_id']}):\n{r['content']}")
    context = "\n\n".join(context_parts)

    # 用 messages 列表直接调用 LLM，避免 LCEL pipe 兼容问题
    messages = [
        {"role": "system", "content": "你是一个智能知识库助手。请基于以下参考资料回答用户的问题。\n\n要求：\n1. 只基于参考资料回答，不要编造信息\n2. 如果资料中找不到答案，如实说\"知识库中没有找到相关信息\"\n3. 回答要简洁、有条理\n4. 在回答末尾标注引用的资料来源编号 [1] [2]"},
        {"role": "user", "content": f"参考资料：\n{context}\n\n用户问题：{request.question}"},
    ]
    llm = get_llm()
    answer = llm.invoke(messages)

    if hasattr(answer, "content"):
        text = answer.content
    else:
        text = str(answer)

    return ChatResponse(
        answer=text,
        sources=[SourceItem(**r) for r in results],
    )


# ── 文件对话端点 ──────────────────────────────────────

@router.post("/file", response_model=FileChatResponse)
async def file_chat(request: FileChatRequest):
    """文件对话 - 基于文件内容进行深度分析，统一走 RAG 检索"""
    if not request.question.strip():
        raise HTTPException(status_code=400, detail="问题不能为空")

    session_id = request.session_id
    history = session_store.get_history(session_id)

    if history is None:
        meta = session_store.create_session(session_id, request.doc_id)
        history = []

    # 统一走 RAG 检索
    filters = {"doc_id": request.doc_id} if request.doc_id else {}
    results = store.search(request.question, filters=filters)
    if not results:
        return FileChatResponse(
            answer="知识库中没有找到相关内容。请尝试换个问法，或先上传相关文档。",
            sources=[],
        )

    context_parts = []
    for i, r in enumerate(results):
        context_parts.append(f"[{i+1}] {r['title']} (来源: {r['doc_id']}):\n{r['content']}")
    context = "\n\n".join(context_parts)

    history_text = "\n".join(
        f"{'用户' if m['role'] == 'user' else '助手'}: {m['content']}"
        for m in history[-6:] if m.get("content")
    )

    messages = [
        {"role": "system", "content": "你是一个智能知识库助手。请基于以下参考资料回答用户的问题。\n\n要求：\n1. 只基于参考资料回答，不要编造信息\n2. 如果资料中找不到答案，如实说\"知识库中没有找到相关信息\"\n3. 回答要简洁、有条理\n4. 在回答末尾标注引用的资料来源编号 [1] [2]"},
        {"role": "user", "content": f"参考资料：\n{context}\n\n对话历史：{history_text}\n\n用户问题：{request.question}"},
    ]
    llm = get_llm()
    answer = llm.invoke(messages)

    if hasattr(answer, "content"):
        text = answer.content
    else:
        text = str(answer)

    history.append({"role": "assistant", "content": text})
    session_store.set_history(session_id, history)

    return FileChatResponse(answer=text, sources=[])


# ── 会话管理端点 ──────────────────────────────────────

@router.post("/session/create", response_model=SessionMeta)
async def create_session():
    """创建新会话"""
    import uuid
    session_id = f"sess_{uuid.uuid4().hex[:12]}"
    return SessionMeta(session_id=session_id)


@router.get("/session/{session_id}")
async def get_session(session_id: str):
    """获取会话元信息和历史"""
    meta_raw = session_store.client.get(f"session_meta:{session_id}")
    meta = json.loads(meta_raw) if meta_raw else None
    history = session_store.get_history(session_id) or []
    return {"session_id": session_id, "meta": meta, "history": history}


@router.delete("/session/{session_id}")
async def delete_session(session_id: str):
    """删除会话"""
    pipe = session_store.client.pipeline()
    pipe.delete(f"session:{session_id}")
    pipe.delete(f"session_meta:{session_id}")
    pipe.execute()
    return {"message": "Session deleted"}


# ── SSE 流式端点 ──────────────────────────────────────

@router.post("/stream")
async def chat_stream(request: ChatRequest):
    """RAG 对话流式输出"""
    if not request.question.strip():
        raise HTTPException(status_code=400, detail="问题不能为空")

    async def event_generator():
        async for event in stream_rag_chat(request.question, request.doc_id):
            yield event

    return StreamingResponse(event_generator(), media_type="text/event-stream")


@router.post("/file/stream")
async def file_chat_stream(request: FileChatRequest):
    """文件对话流式输出"""
    if not request.question.strip():
        raise HTTPException(status_code=400, detail="问题不能为空")

    async def event_generator():
        async for event in stream_file_chat(request.session_id, request.question, request.doc_id):
            yield event

    return StreamingResponse(event_generator(), media_type="text/event-stream")
