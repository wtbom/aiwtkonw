#!/usr/bin/env python3
"""
AI 知识库 — 压测脚本 (异步高并发)
用法:
    python load_test.py                    # 默认 10并发 × 60秒
    python load_test.py --concurrency 50   # 50并发
    python load_test.py --duration 120     # 持续120秒
    python load_test.py --scenario quick   # 快速冒烟 (2并发×10秒)
    python load_test.py --scenario stress  # 压力测试 (50并发×60秒)

不含 SSE 流式端点的压测（SSE 长连接需单独测试）。
"""
import json
import os
import sys
import time
import argparse
import asyncio
import statistics
from dataclasses import dataclass, field


@dataclass
class Stats:
    total: int = 0
    ok: int = 0
    errors: int = 0
    latencies: list = field(default_factory=list)
    codes: dict = field(default_factory=dict)


async def http_fetch(session, method: str, url: str, body: dict = None, headers: dict = None):
    """单次 HTTP 请求，返回 (status, text, elapsed_ms)"""
    import aiohttp
    start = time.monotonic()
    try:
        h = headers or {}
        if body is not None:
            h["Content-Type"] = "application/json"
            data = json.dumps(body)
        else:
            data = None

        async with session.request(method, url, json=body, headers=headers) as resp:
            text = await resp.text()
            elapsed = (time.monotonic() - start) * 1000
            return resp.status, text, elapsed
    except Exception as e:
        elapsed = (time.monotonic() - start) * 1000
        return 0, str(e), elapsed


async def multipart_upload(session, filepath: str, title: str):
    """上传文件"""
    import aiohttp
    start = time.monotonic()
    try:
        with open(filepath, "rb") as f:
            form = aiohttp.FormData()
            form.add_field("file", f, filename=os.path.basename(filepath))
            form.add_field("title", title)
            async with session.post(f"{BASE_URL}/api/documents/upload", data=form) as resp:
                text = await resp.text()
                elapsed = (time.monotonic() - start) * 1000
                return resp.status, text, elapsed
    except Exception as e:
        elapsed = (time.monotonic() - start) * 1000
        return 0, str(e), elapsed


BASE_URL = os.environ.get("API_BASE", "http://localhost:8000")
TESTDATA = os.path.normpath(os.path.join(os.path.dirname(__file__), "testdata", "files")).replace("\\", "/")


# ════════════════════════════════════════════════════
# 场景定义
# ════════════════════════════════════════════════════

# 读场景 — 权重: health 1, documents 3, stats 1, doc_content 1
READ_TARGETS = [
    {"path": "/health", "method": "GET", "weight": 1},
    {"path": "/api/health", "method": "GET", "weight": 1},
    {"path": "/api/stats", "method": "GET", "weight": 1},
    {"path": "/api/documents", "method": "GET", "weight": 3},
]

# 写场景 — 权重: upload 2, crawl 1
WRITE_TARGETS = [
    {"path": "/api/crawl", "method": "POST", "body": {"url": "https://www.example.com"}, "weight": 1},
]

# 对话场景 — 权重: RAG 3, 文件对话 1
CHAT_TARGETS = [
    {"path": "/api/chat", "method": "POST", "body": {"question": "请介绍一下AI智能知识库的功能"}, "weight": 3, "label": "rag"},
    {"path": "/api/chat", "method": "POST", "body": {"question": "什么是知识库的核心技术？"}, "weight": 2, "label": "rag"},
    {"path": "/api/chat", "method": "POST", "body": {"question": "视频总结一下文档内容"}, "weight": 1, "label": "rag"},
]

# ════════════════════════════════════════════════════
# 执行引擎
# ════════════════════════════════════════════════════

def pick_weighted(targets):
    total = sum(t["weight"] for t in targets)
    r = int(time.time() * 1000) % total
    for t in targets:
        r -= t["weight"]
        if r < 0:
            return t
    return targets[-1]


async def run_reader(session, stats: Stats):
    """读操作 worker"""
    t = pick_weighted(READ_TARGETS)
    status, _, elapsed = await http_fetch(session, t["method"], f"{BASE_URL}{t['path']}")
    return status, elapsed, t["path"]


async def run_writer(session, stats: Stats):
    """写操作 worker — 爬取"""
    t = WRITE_TARGETS[0]
    status, _, elapsed = await http_fetch(session, t["method"], f"{BASE_URL}{t['path']}", t["body"])
    return status, elapsed, t["path"]


async def run_chatter(session, stats: Stats):
    """对话操作 worker"""
    t = pick_weighted(CHAT_TARGETS)
    status, _, elapsed = await http_fetch(session, t["method"], f"{BASE_URL}{t['path']}", t["body"])
    return status, elapsed, f"chat [{t.get('label','?')}]"


async def run_uploader(session, stats: Stats):
    """上传 worker"""
    fname = "sample.txt"
    fpath = os.path.join(TESTDATA, fname)
    status, _, elapsed = await multipart_upload(session, fpath, f"load_test_{int(time.time())}")
    return status, elapsed, "upload"


async def worker(worker_type: str, stats: Stats, stop_event: asyncio.Event):
    await asyncio.sleep(0.1)  # 微小延迟避免瞬间爆发
    import aiohttp
    async with aiohttp.ClientSession(
        timeout=aiohttp.ClientTimeout(total=30),
        connector=aiohttp.TCPConnector(limit=0, force_close=False),
    ) as session:
        while not stop_event.is_set():
            try:
                if worker_type == "reader":
                    status, elapsed, label = await run_reader(session, stats)
                elif worker_type == "writer":
                    status, elapsed, label = await run_writer(session, stats)
                elif worker_type == "chatter":
                    status, elapsed, label = await run_chatter(session, stats)
                elif worker_type == "uploader":
                    status, elapsed, label = await run_uploader(session, stats)
                else:
                    continue

                stats.total += 1
                if 200 <= status < 300:
                    stats.ok += 1
                else:
                    stats.errors += 1

                stats.latencies.append(elapsed)
                codes = stats.codes
                codes[str(status)] = codes.get(str(status), 0) + 1

            except Exception as e:
                stats.total += 1
                stats.errors += 1
                stats.codes["0"] = stats.codes.get("0", 0) + 1


async def run_scenario(name: str, concurrency: dict, duration: int):
    """运行一个场景"""
    print(f"\n{'─' * 60}")
    print(f"📈 {name}")
    print(f"   并发: {concurrency}  时长: {duration}s")
    print(f"{'─' * 60}")

    stats = Stats()
    stop = asyncio.Event()
    tasks = []

    for wtype, count in concurrency.items():
        for _ in range(count):
            tasks.append(asyncio.create_task(worker(wtype, stats, stop)))

    start = time.monotonic()

    # 实时报告
    async def reporter():
        last_total = 0
        while not stop.is_set():
            await asyncio.sleep(2)
            elapsed = time.monotonic() - start
            qps = (stats.total - last_total) / 2.0
            last_total = stats.total
            latencies = stats.latencies[-100:] if stats.latencies else [0]
            p50 = statistics.median(latencies) if latencies else 0
            p95 = sorted(latencies)[int(len(latencies) * 0.95)] if len(latencies) >= 2 else p50
            print(f"  [{elapsed:5.1f}s] QPS={qps:6.1f} | OK={stats.ok:6d} ERR={stats.errors:4d} | P50={p50:6.1f}ms P95={p95:6.1f}ms")

    reporter_task = asyncio.create_task(reporter())

    await asyncio.sleep(duration)
    stop.set()

    await asyncio.gather(*tasks, return_exceptions=True)
    reporter_task.cancel()

    # ── 汇总 ──
    elapsed = time.monotonic() - start
    avg_qps = stats.total / elapsed if elapsed > 0 else 0
    latencies = stats.latencies
    sorted_lat = sorted(latencies) if latencies else [0]

    print(f"\n  === {name} 结果 ===")
    print(f"  总请求: {stats.total}  成功: {stats.ok}  错误: {stats.errors}  ({100*stats.errors/max(1,stats.total):.1f}%)")
    print(f"  平均 QPS: {avg_qps:.1f}")
    print(f"  响应码分布: {dict(stats.codes)}")
    if latencies:
        print(f"  延迟 (ms):  Min={min(latencies):.1f}  Avg={statistics.mean(latencies):.1f}  P50={sorted_lat[len(sorted_lat)//2]:.1f}  P95={sorted_lat[int(len(sorted_lat)*0.95)]:.1f}  P99={sorted_lat[int(len(sorted_lat)*0.99)]:.1f}  Max={max(latencies):.1f}")
    print()

    return stats


async def main_scenario():
    parser = argparse.ArgumentParser()
    parser.add_argument("--concurrency", type=int, default=10, help="总并发数 (default: 10)")
    parser.add_argument("--duration", type=int, default=60, help="每场景持续秒数 (default: 60)")
    parser.add_argument("--scenario", choices=["quick", "normal", "stress"], default="normal",
                        help="quick=5并发×10s, normal=10并发×60s, stress=50并发×60s")
    args = parser.parse_args()

    # 映射场景
    if args.scenario == "quick":
        total = 5
        dur = 10
    elif args.scenario == "stress":
        total = 50
        dur = 60
    else:
        total = args.concurrency
        dur = args.duration

    # 分配比例: 读60% 对话30% 写5% 上传5%
    readers = max(1, int(total * 0.60))
    chatters = max(1, int(total * 0.30))
    writers = max(1, int(total * 0.05))
    uploaders = max(1, int(total * 0.05))

    print("=" * 60)
    print("🔥 AI 知识库 — 压测")
    print(f"   BASE_URL = {BASE_URL}")
    print(f"   总并发 = {total}")
    print(f"   分配: 读{readers} 对话{chatters} 写{writers} 上传{uploaders}")
    print("=" * 60)

    # 场景1: 纯读
    await run_scenario(
        "场景1 — 纯读压测",
        {"reader": readers + chatters},  # 全部读
        max(10, dur // 3),
    )

    # 场景2: 读写混合
    await run_scenario(
        "场景2 — 读写混合",
        {"reader": readers, "writer": writers, "chatter": chatters // 2},
        max(10, dur // 3),
    )

    # 场景3: 上传
    await run_scenario(
        "场景3 — 文件上传",
        {"uploader": max(2, total // 5)},
        min(30, dur // 2),
    )

    # 场景4: 对话 (限并发, 因为依赖外部 LLM)
    await run_scenario(
        "场景4 — RAG对话",
        {"chatter": max(2, total // 5)},
        max(20, dur // 3),
    )

    print("=" * 60)
    print("✅ 所有场景执行完毕")
    print("=" * 60)


if __name__ == "__main__":
    # 检查 aiohttp
    try:
        import aiohttp
    except ImportError:
        print("请安装 aiohttp: pip install aiohttp")
        sys.exit(1)

    asyncio.run(main_scenario())
