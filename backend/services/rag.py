import hashlib
from langchain_core.documents import Document
from services.chunker import TextChunker
from services.embedding import get_embeddings
import chromadb
from config import get_settings


class KnowledgeStore:
    """向量知识库存储与管理"""

    def __init__(self):
        settings = get_settings()
        # 使用 PersistentClient 确保数据持久化到磁盘
        self.chroma_client = chromadb.PersistentClient(path=settings.CHROMA_PERSIST_DIR)
        self.embeddings = get_embeddings()
        self.chunker = TextChunker()
        self.collection_name = "documents"
        self._ensure_collection()

    def _ensure_collection(self):
        collections = [c.name for c in self.chroma_client.list_collections()]
        if self.collection_name not in collections:
            self.collection = self.chroma_client.create_collection(
                name=self.collection_name,
                embedding_function=self.embeddings,
            )
        else:
            self.collection = self.chroma_client.get_collection(
                name=self.collection_name,
                embedding_function=self.embeddings,
            )

    def _compute_hash(self, text: str) -> str:
        return hashlib.md5(text.encode("utf-8")).hexdigest()

    def add_document(self, doc_id: str, title: str, content: str, metadata: dict = None) -> str:
        """添加文档到知识库，自动分块和去重"""
        chunks = self.chunker.split(content)
        if not chunks:
            return doc_id

        base_meta = {
            "doc_id": doc_id,
            "title": title,
            **(metadata or {}),
        }

        ids = []
        for i, chunk in enumerate(chunks):
            chunk_hash = hashlib.md5(f"{doc_id}:{i}:{chunk}".encode()).hexdigest()
            ids.append(chunk_hash)
            self.collection.upsert(
                ids=[chunk_hash],
                documents=[chunk],
                metadatas=[{**base_meta, "chunk_index": i}],
            )
        return doc_id

    def update_document(self, doc_id: str, title: str, content: str, metadata: dict = None) -> bool:
        """更新文档：先删除旧的，再插入新的"""
        # 查询并删除旧数据
        old = self.collection.get(
            where={"doc_id": doc_id},
            include=["metadatas"],
        )
        if old and old["ids"]:
            self.collection.delete(ids=old["ids"])

        # 重新添加
        self.add_document(doc_id, title, content, metadata)
        return True

    def delete_document(self, doc_id: str):
        """删除文档及其所有分块"""
        old = self.collection.get(where={"doc_id": doc_id})
        if old and old["ids"]:
            self.collection.delete(ids=old["ids"])

    def search(self, query: str, top_k: int = None, filters: dict = None) -> list[dict]:
        """语义搜索知识库"""
        if top_k is None:
            settings = get_settings()
            top_k = settings.TOP_K_RESULTS

        where = filters or {}
        n = max(1, min(top_k, self.collection.count()))
        results = self.collection.query(
            query_texts=[query],
            n_results=n,
            where=where if where else None,
            include=["metadatas", "distances", "documents"],
        )

        items = []
        if results and results["ids"] and results["ids"][0]:
            docs = results.get("documents")
            for i in range(len(results["ids"][0])):
                meta = results["metadatas"][0][i] if results.get("metadatas") else {}
                dist = results["distances"][0][i] if results.get("distances") else 0
                content = docs[0][i] if docs and len(docs) > 0 and i < len(docs[0]) else ""
                items.append({
                    "content": content,
                    "title": meta.get("title", ""),
                    "doc_id": meta.get("doc_id", ""),
                    "chunk_index": meta.get("chunk_index", 0),
                    "distance": float(dist),
                })
        return items

    def get_doc_count(self) -> int:
        """获取知识库中文档总数（去重后的 doc_id 数量）"""
        all_docs = self.collection.get(include=["metadatas"])
        if not all_docs or not all_docs["metadatas"]:
            return 0
        doc_ids = set(m.get("doc_id") for m in all_docs["metadatas"])
        return len(doc_ids)
