"""
本机测试启动器 — 不依赖 Docker / Redis / MySQL
用内存字典替代 Redis。

用法:
    cd backend && python local_start.py
"""
import json
import time
import os
import sys

# ── 1. 设置本地路径 ──
BACKEND_DIR = os.path.dirname(os.path.abspath(__file__))

# 显式加载 .env，确保 pydantic-settings 能找到
def _load_dotenv():
    env_path = os.path.join(BACKEND_DIR, ".env")
    if not os.path.exists(env_path):
        return
    with open(env_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, val = line.split("=", 1)
            key = key.strip()
            val = val.strip()
            if key not in os.environ:
                os.environ[key] = val

_load_dotenv()

os.environ["CHROMA_PERSIST_DIR"] = os.path.normpath(
    os.path.join(BACKEND_DIR, "..", "data", "chroma")).replace("\\", "/")
os.environ["UPLOAD_DIR"] = os.path.normpath(
    os.path.join(BACKEND_DIR, "..", "storage", "files")).replace("\\", "/")
os.environ["REDIS_URL"] = "memory://"


# ── 2. 内存 Redis 替代 ──
class MemoryRedis:
    """兼容 redis.from_url 返回值的内存字典"""
    def __init__(self):
        self._store = {}

    def get(self, key):
        return self._store.get(key)

    def setex(self, key, ttl, value):
        self._store[key] = value

    def delete(self, key):
        self._store.pop(key, None)

    def pipeline(self):
        return _FakePipeline(self)


class _FakePipeline:
    def __init__(self, parent: MemoryRedis):
        self._parent = parent
        self._ops = []

    def setex(self, key, ttl, value):
        self._ops.append(lambda: self._parent.setex(key, ttl, value))
        return self

    def delete(self, key):
        self._ops.append(lambda: self._parent.delete(key))
        return self

    def execute(self):
        for op in self._ops:
            op()


# Monkey-patch redis.from_url — 必须在任何 import chat 之前执行
import redis as _redis

_original_from_url = _redis.from_url


def _patched_from_url(url, **kwargs):
    if url and "memory://" in str(url):
        return MemoryRedis()
    return _original_from_url(url, **kwargs)


_redis.from_url = _patched_from_url
print("[local_start] Redis monkey-patched → memory://")


# ── 3. 启动 ──
if __name__ == "__main__":
    import uvicorn

    for d in [os.environ["CHROMA_PERSIST_DIR"], os.environ["UPLOAD_DIR"]]:
        os.makedirs(d, exist_ok=True)

    sys.path.insert(0, BACKEND_DIR)

    print("=" * 60)
    print("🚀 本机测试模式")
    print(f"   CHROMA: {os.environ['CHROMA_PERSIST_DIR']}")
    print(f"   UPLOAD: {os.environ['UPLOAD_DIR']}")
    print(f"   Redis:  内存模拟 (memory://)")
    print(f"   API:    http://localhost:8000/docs")
    print("=" * 60)

    # 动态导入 main（此时 redis 已 patch）
    import importlib.util
    spec = importlib.util.spec_from_file_location("main", os.path.join(BACKEND_DIR, "main.py"))
    main = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(main)

    uvicorn.run(main.app, host="0.0.0.0", port=8000, log_level="info")
