from fastapi import APIRouter, File, UploadFile, Form, HTTPException
from pydantic import BaseModel, field_validator
import uuid
import os
import httpx
from services.rag import KnowledgeStore
from services.file_handler import save_uploaded_file, read_file_content, delete_file
from services.crawler import crawl_url
from config import get_settings

router = APIRouter(tags=["documents"])
store = KnowledgeStore()


class CrawlRequest(BaseModel):
    url: str

    @field_validator("url")
    @classmethod
    def url_not_empty(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("URL 不能为空")
        return v.strip()


class CrawlResponse(BaseModel):
    url: str
    title: str
    content_length: int
    content_hash: str


# ── 文档管理 ──────────────────────────────────────────────


@router.post("/documents/upload")
async def upload_document(
    file: UploadFile = File(...),
    title: str = Form(None),
):
    """上传文件到知识库"""
    if not title:
        title = file.filename or "Untitled"

    filename = f"{uuid.uuid4().hex}_{file.filename}"
    filepath = save_uploaded_file(file, filename)

    try:
        content, ext = read_file_content(filepath)
        if not content or len(content.strip()) < 10:
            raise HTTPException(status_code=400, detail="文件内容为空或太短")

        doc_id = f"doc_{uuid.uuid4().hex[:8]}"
        store.add_document(doc_id, title, content, {"source": "upload", "filename": filename})

        return {
            "doc_id": doc_id,
            "title": title,
            "content_length": len(content),
            "chunks": len(store.collection.get(where={"doc_id": doc_id})["ids"] or []),
        }
    except HTTPException:
        raise
    except Exception as e:
        delete_file(filepath)
        raise HTTPException(status_code=500, detail=f"处理失败: {str(e)}")


@router.get("/documents/{doc_id}/content")
async def get_document_content(doc_id: str):
    """获取文档的原始完整内容（用于文件对话）"""
    # 从 ChromaDB 中查找该文档的 metadata 获取 filename
    all_docs = store.collection.get(
        where={"doc_id": doc_id},
        include=["metadatas"],
    )
    if not all_docs or not all_docs["metadatas"]:
        raise HTTPException(status_code=404, detail="文档不存在")

    # 提取 metadata 中的 filename 和 title
    filename = None
    title = None
    for meta in all_docs["metadatas"]:
        fn = meta.get("filename")
        if fn:
            filename = fn
        if not title:
            title = meta.get("title", "")

    if not filename:
        raise HTTPException(status_code=404, detail="找不到文件路径")

    filepath = os.path.join(get_settings().UPLOAD_DIR, filename)
    if not os.path.exists(filepath):
        raise HTTPException(status_code=404, detail="文件已不存在")

    content, ext = read_file_content(filepath)
    return {
        "doc_id": doc_id,
        "title": title,
        "content": content,
        "extension": ext,
        "content_length": len(content),
    }


@router.delete("/documents/{doc_id}")
async def delete_document(doc_id: str):
    """从知识库删除文档"""
    store.delete_document(doc_id)
    return {"message": f"Document {doc_id} deleted"}


@router.get("/documents")
async def list_documents():
    """列出知识库中所有文档"""
    all_docs = store.collection.get(include=["metadatas"])
    if not all_docs or not all_docs["metadatas"]:
        return {"documents": [], "total": 0}

    docs_map = {}
    for meta in all_docs["metadatas"]:
        did = meta.get("doc_id")
        if did not in docs_map:
            docs_map[did] = {
                "doc_id": did,
                "title": meta.get("title", ""),
                "source": meta.get("source", ""),
                "chunk_count": 0,
            }
        docs_map[did]["chunk_count"] += 1

    return {
        "documents": list(docs_map.values()),
        "total": len(docs_map),
    }


# ── 网页爬取 ──────────────────────────────────────────────


@router.post("/crawl", response_model=CrawlResponse)
async def crawl(request: CrawlRequest):
    """爬取单个 URL 并加入知识库，重复爬取同一 URL 覆盖旧数据"""
    import hashlib
    result = await crawl_url(request.url)

    doc_id = f"crawl_{hashlib.md5(request.url.encode()).hexdigest()[:12]}"
    store.update_document(
        doc_id,
        result["title"],
        result["content"],
        {"source": "crawl", "url": request.url, "content_hash": result["content_hash"]},
    )

    return CrawlResponse(
        url=result["url"],
        title=result["title"],
        content_length=len(result["content"]),
        content_hash=result["content_hash"],
    )


@router.post("/crawl/batch")
async def crawl_batch(urls: list[str]):
    """批量爬取多个 URL"""
    results = []
    for url in urls:
        try:
            result = await crawl_url(url)
            doc_id = f"crawl_{uuid.uuid4().hex[:8]}"
            store.add_document(
                doc_id,
                result["title"],
                result["content"],
                {"source": "crawl", "url": result["url"]},
            )
            results.append({
                "url": result["url"],
                "title": result["title"],
                "status": "success",
                "doc_id": doc_id,
            })
        except Exception as e:
            results.append({
                "url": url,
                "title": "",
                "status": "failed",
                "error": str(e),
            })
    return {"results": results}


# ── 知识库统计 ────────────────────────────────────────────


@router.get("/stats")
async def get_stats():
    """获取知识库统计信息"""
    total = store.get_doc_count()
    return {"total_documents": total, "vector_count": store.collection.count()}


@router.get("/health")
async def health_check():
    return {"status": "ok", "documents": store.get_doc_count()}
