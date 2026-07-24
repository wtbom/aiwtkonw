from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from api.documents import router as doc_router
from api.chat import router as chat_router
from config import get_settings

settings = get_settings()

app = FastAPI(
    title="AI Knowledge Base API",
    version="1.0.0",
    description="AI 智能知识库 - RAG 检索增强生成系统",
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount routers with prefix
app.include_router(doc_router, prefix="/api")
app.include_router(chat_router, prefix="/api")


@app.get("/health")
async def health():
    return {"status": "ok"}
