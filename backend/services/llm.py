from langchain_openai import ChatOpenAI
from config import get_settings
from functools import lru_cache


@lru_cache()
def get_llm():
    """获取 LLM 实例"""
    settings = get_settings()
    return ChatOpenAI(
        model="deepseek-chat",
        openai_api_key=settings.DEEPSEEK_API_KEY,
        openai_api_base=settings.DEEPSEEK_BASE_URL,
        temperature=0.3,
        streaming=True,
    )
