from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    # DeepSeek API (兼容 OpenAI 协议)
    DEEPSEEK_API_KEY: str = ""
    DEEPSEEK_BASE_URL: str = "https://api.deepseek.com/v1"

    # Embedding 模型（本地运行，无需 API Key）
    EMBEDDING_MODEL: str = "BAAI/bge-small-zh-v1.5"

    # ChromaDB 本地存储路径
    CHROMA_PERSIST_DIR: str = "/app/data/chroma"

    # 文件上传目录
    UPLOAD_DIR: str = "/app/storage/files"

    # Redis (用于会话存储)
    REDIS_URL: str = "redis://192.168.159.136:6379/0"

    # MySQL (存储文档元数据、对话记录等)
    MYSQL_URL: str = "mysql+pymysql://root:1@192.168.159.136:3306/knowledge_base?charset=utf8mb4"

    # 爬虫配置
    CRAWL_TIMEOUT: int = 30
    MAX_CHUNK_SIZE: int = 1500
    CHUNK_OVERLAP: int = 100
    TOP_K_RESULTS: int = 5

    # CORS
    CORS_ORIGINS: list = ["*"]

    model_config = {"env_file": ".env", "case_sensitive": True, "extra": "ignore"}


@lru_cache()
def get_settings() -> Settings:
    return Settings()
