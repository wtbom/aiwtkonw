"""语义向量嵌入 — 基于 BGE 本地模型，无需 API Key"""
import os
from functools import lru_cache
from config import get_settings

# 国内默认走镜像，避免 HuggingFace 被墙
if "HF_ENDPOINT" not in os.environ:
    os.environ["HF_ENDPOINT"] = "https://hf-mirror.com"


@lru_cache()
def get_embeddings():
    """获取 Embedding 实例"""
    return BGEEmbedding()


class BGEEmbedding:
    """基于 BAAI/bge-small-zh-v1.5 的本地语义向量嵌入

    兼容 ChromaDB EmbeddingFunction 接口:
    - __call__(self, input) -> list[list[float]]
    - embed_documents(self, texts) -> list[list[float]]
    - embed_query(self, text) -> list[float]
    """

    def __init__(self, model_name: str = None):
        settings = get_settings()
        self.model_name = model_name or settings.EMBEDDING_MODEL
        self._model = None
        self._batch_size = 32

    @property
    def _get_model(self):
        if self._model is None:
            from sentence_transformers import SentenceTransformer
            self._model = SentenceTransformer(self.model_name)
        return self._model

    def name(self):
        return self.model_name

    def _embed(self, texts: list[str]) -> list[list[float]]:
        model = self._get_model
        all_embeddings = []
        for i in range(0, len(texts), self._batch_size):
            batch = texts[i:i + self._batch_size]
            embeddings = model.encode(batch, normalize_embeddings=True)
            all_embeddings.extend(embeddings.tolist())
        return all_embeddings

    def __call__(self, input):
        if isinstance(input, str):
            return self._embed([input])
        return self._embed(input)

    def embed_documents(self, texts):
        return self.__call__(texts)

    def embed_query(self, text=None, input=None):
        t = text or input
        if isinstance(t, list):
            return self.__call__(t)
        return self.__call__(t)[0]
