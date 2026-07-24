#!/usr/bin/env python3
"""定时爬虫调度器 — 检测已爬取 URL 内容是否更新，自动重新抓取"""
import asyncio
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))

from services.crawler import crawl_url
from services.rag import KnowledgeStore
from config import get_settings
import hashlib


async def check_and_update():
    """检查所有已爬取的网页文档，如有更新则重新抓取"""
    settings = get_settings()
    store = KnowledgeStore()

    # 获取所有文档
    all_docs = store.collection.get(include=["metadatas"])
    if not all_docs or not all_docs["metadatas"]:
        print("知识库为空，无需检查")
        return

    # 按 doc_id 分组，找出爬取来源的文档及其 URL
    crawl_docs = {}
    for i, meta in enumerate(all_docs["metadatas"]):
        doc_id = meta.get("doc_id", "")
        source = meta.get("source", "")
        url = meta.get("url", "")
        old_hash = meta.get("content_hash", "")
        if source == "crawl" and url:
            crawl_docs[doc_id] = {"url": url, "old_hash": old_hash, "title": meta.get("title", "")}

    if not crawl_docs:
        print("没有爬取的文档需要检查")
        return

    print(f"检查 {len(crawl_docs)} 个爬取文档...")
    for doc_id, info in crawl_docs.items():
        try:
            result = await crawl_url(info["url"])
            if result["content_hash"] != info["old_hash"]:
                print(f"  更新: {info['title']} ({info['url']})")
                store.update_document(
                    doc_id, result["title"], result["content"],
                    metadata={"url": info["url"], "content_hash": result["content_hash"], "source": "crawl"},
                )
            else:
                print(f"  无变化: {info['title']}")
        except Exception as e:
            print(f"  失败: {info['title']} - {e}")

    print("检查完成")


if __name__ == "__main__":
    asyncio.run(check_and_update())
