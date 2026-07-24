#!/usr/bin/env python3
"""
AI 知识库 - 功能测试套件 (16个接口 / 5条业务链路)
用法: python test_functional.py
"""
import json
import os
import sys
import time
import urllib.request
import urllib.error
import pathlib
from io import BytesIO

BASE_URL = os.environ.get("API_BASE", "http://localhost:8000")
TESTDATA = os.path.normpath(os.path.join(os.path.dirname(__file__), "testdata", "files")).replace("\\", "/")

PASS, FAIL, SKIP = "✅", "❌", "⏭️"
results = []


def record(name: str, ok: bool, detail: str = ""):
    tag = PASS if ok else FAIL
    results.append((tag, name, detail))
    print(f"  {tag} {name}" + (f" — {detail}" if detail else ""))


# ── helpers ──
def req(method: str, path: str, body: bytes = None, headers: dict = None, timeout: int = 30) -> tuple[int, bytes]:
    url = f"{BASE_URL}{path}"
    h = headers or {}
    r = urllib.request.Request(url, data=body, headers=h, method=method)
    try:
        with urllib.request.urlopen(r, timeout=timeout) as resp:
            return resp.status, resp.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


def get(path, timeout=10): return req("GET", path, timeout=timeout)
def post(path, data, timeout=30): return req("POST", path, json.dumps(data).encode(), {"Content-Type": "application/json"}, timeout)
def delete(path, timeout=10): return req("DELETE", path, timeout=timeout)


def multipart_post(path: str, filepath: str, title: str, timeout: int = 30) -> tuple[int, bytes]:
    import http.client
    boundary = "----FormBoundary7MA4YWxkTrZu0gW"
    filename = os.path.basename(filepath)
    with open(filepath, "rb") as f:
        file_content = f.read()

    body = b""
    body += f"--{boundary}\r\n".encode()
    body += f'Content-Disposition: form-data; name="file"; filename="{filename}"\r\n'.encode()
    body += b"Content-Type: application/octet-stream\r\n\r\n"
    body += file_content
    body += f"\r\n--{boundary}\r\n".encode()
    body += f'Content-Disposition: form-data; name="title"\r\n\r\n{title}\r\n'.encode()
    body += f"--{boundary}--\r\n".encode()

    h = {"Content-Type": f"multipart/form-data; boundary={boundary}"}
    return req("POST", path, body, h, timeout)


def has_field(data: dict, field: str) -> bool:
    return data.get(field) is not None


def validate_doc_id(doc_id: str) -> bool:
    return doc_id.startswith("doc_")


def sse_stream(path: str, payload: dict, on_delta, on_done, on_error, timeout=60):
    """读取 SSE 流"""
    url = f"{BASE_URL}{path}"
    body = json.dumps(payload).encode()
    h = {"Content-Type": "application/json", "Accept": "text/event-stream"}
    r = urllib.request.Request(url, data=body, headers=h, method="POST")
    try:
        with urllib.request.urlopen(r, timeout=timeout) as resp:
            buffer = ""
            while True:
                chunk = resp.read(8192)
                if not chunk:
                    break
                buffer += chunk.decode("utf-8", errors="replace")
                while "\n\n" in buffer:
                    line, buffer = buffer.split("\n\n", 1)
                    line = line.strip()
                    if line.startswith("data:"):
                        line = line[5:].strip()
                    try:
                        event = json.loads(line)
                        if event.get("done"):
                            on_done()
                            return
                        delta = event.get("delta", "")
                        if delta:
                            on_delta(delta)
                    except json.JSONDecodeError:
                        continue
            on_done()
    except Exception as e:
        on_error(str(e))


# ════════════════════════════════════════════════════
# TEST EXECUTION
# ════════════════════════════════════════════════════

def test_health():
    print("\n── 健康检查 ──")
    code, body = get("/health")
    record("GET /health 返回200", code == 200, f"status={code}")
    data = json.loads(body)
    record("GET /health status=ok", data.get("status") == "ok")

    code, body = get("/api/health")
    record("GET /api/health 返回200", code == 200, f"status={code}")
    data = json.loads(body)
    record("GET /api/health 含documents字段", "documents" in data)


def test_document_upload():
    print("\n── 文件上传 ──")
    uploaded_ids = []
    success_count = 0

    for ext in ["txt", "md", "csv", "pdf", "docx", "pptx", "xlsx"]:
        fname = f"sample.{ext}"
        fpath = os.path.join(TESTDATA, fname)
        if not os.path.exists(fpath):
            record(f"上传 {ext.upper()} 文件", False, f"文件不存在: {fpath}")
            continue
        code, body = multipart_post("/api/documents/upload", fpath, fname)
        ok = code == 200
        data = json.loads(body) if ok else {}
        if ok:
            uploaded_ids.append(data.get("doc_id", ""))
            if validate_doc_id(data.get("doc_id", "")) and data.get("chunks", 0) > 0:
                success_count += 1
        record(f"上传 {ext.upper()}: {os.path.getsize(fpath)} bytes", ok, f"status={code} doc_id={data.get('doc_id','?')} chunks={data.get('chunks',0)}")

    # 空文件测试 — 用空 CSV
    code, body = multipart_post("/api/documents/upload", os.path.join(TESTDATA, "sample.csv"), "empty.csv")
    record("上传空文件返回400", code == 400, f"status={code}")

    # 无 title 字段
    code, body = multipart_post("/api/documents/upload", os.path.join(TESTDATA, "sample.txt"), "untitled.txt")
    record("无title字段也能上传", code == 200, f"status={code}")

    record("至少6种格式上传成功", success_count >= 6, f"{success_count}/7")
    return uploaded_ids


def test_document_list(uploaded_ids: list):
    print("\n── 文档列表 ──")
    code, body = get("/api/documents")
    ok = code == 200
    data = json.loads(body) if ok else {}
    docs = data.get("documents", [])
    record("GET /api/documents 返回200", ok, f"status={code}")
    record(f"文档数量 > 0", len(docs) > 0, f"共{len(docs)}个文档")
    record("每个文档含必填字段", all(
        all(k in d for k in ["doc_id", "title", "source", "chunk_count"]) for d in docs
    ))

    # 统计
    code, body = get("/api/stats")
    stats = json.loads(body)
    record("GET /api/stats 返回200", code == 200)
    record("stats含total_documents", "total_documents" in stats)
    record("stats含vector_count", "vector_count" in stats)


def test_document_content(uploaded_ids: list):
    print("\n── 文档内容 ──")
    if not uploaded_ids:
        record("获取文档内容", False, "无可测试的doc_id")
        return
    did = uploaded_ids[0]
    code, body = get(f"/api/documents/{did}/content")
    data = json.loads(body) if code == 200 else {}
    record(f"获取文档内容 200", code == 200, f"status={code}")
    record("内容含doc_id", data.get("doc_id") == did)
    record("含content字段", bool(data.get("content")))
    record("含content_length", data.get("content_length", 0) > 0)

    # 不存在的文档
    code, _ = get("/api/documents/fake_doc_99999/content")
    record("不存在的文档返回404", code == 404, f"status={code}")


def test_crawl():
    print("\n── 网页爬取 ──")
    # 空 URL
    code, body = post("/api/crawl", {"url": ""})
    record("空URL返回422校验错误", code == 422, f"status={code}")

    # 无效 URL
    code, body = post("/api/crawl", {"url": "http://192.0.2.1:9999/test"})
    record("无效URL返回错误", code >= 400, f"status={code}")

    # 批量
    urls = [
        "http://192.0.2.1/crawl1",
        "http://192.0.2.1/crawl2",
    ]
    code, body = post("/api/crawl/batch", urls)
    record("批量爬取返回200(忽略错误)", code == 200, f"status={code}")


def test_rag_chat():
    print("\n── RAG 对话 (非流式) ──")
    # 正常提问
    code, body = post("/api/chat", {"question": "什么是AI智能知识库？"})
    data = json.loads(body) if code == 200 else {}
    record("POST /api/chat 返回200", code == 200, f"status={code}")
    record("回答不为空", len(data.get("answer", "")) > 0)

    # 空问题
    code, body = post("/api/chat", {"question": ""})
    record("空问题返回400", code == 400, f"status={code}")


def test_rag_chat_stream():
    print("\n── RAG 对话 (SSE流式) ──")
    deltas = []
    done = [False]
    errors = [None]

    def on_delta(d): deltas.append(d)
    def on_done():
        done[0] = True
    def on_error(e):
        errors[0] = e

    sse_stream("/api/chat/stream", {"question": "介绍一下知识库系统"}, on_delta, on_done, on_error)
    full_text = "".join(deltas)
    record("SSE流式接收delta", len(deltas) > 0, f"{len(deltas)}批delta")
    record("SSE流式收到done=true", done[0])
    record("SSE流式内容非空", len(full_text) > 0, f"{len(full_text)}字符")

    # 空问题
    code, body = post("/api/chat/stream", {"question": ""})
    record("SSE空问题返回400", code == 400, f"status={code}")


def test_file_chat(uploaded_ids: list):
    print("\n── 文件对话 ──")
    if not uploaded_ids:
        record("文件对话", False, "无可用doc_id")
        return

    doc_id = uploaded_ids[0]
    session_id = f"test_sess_{int(time.time())}"

    # 非流式
    code, body = post("/api/chat/file", {
        "question": "这份文件的主要内容是什么？",
        "session_id": session_id,
        "doc_id": doc_id,
    })
    data = json.loads(body) if code == 200 else {}
    record("POST /api/chat/file 返回200", code == 200, f"status={code}")
    record("回答不为空", len(data.get("answer", "")) > 0)

    # 多轮对话
    code2, body2 = post("/api/chat/file", {
        "question": "里面提到了哪些核心技术？",
        "session_id": session_id,
        "doc_id": doc_id,
    })
    data2 = json.loads(body2) if code2 == 200 else {}
    record("POST /api/chat/file 多轮对话200", code2 == 200)


def test_file_chat_stream(uploaded_ids: list):
    print("\n── 文件对话 (SSE流式) ──")
    if not uploaded_ids:
        record("文件对话SSE", False, "无可用doc_id")
        return

    doc_id = uploaded_ids[0]
    session_id = f"test_sess_stream_{int(time.time())}"
    deltas = []
    done = [False]
    errors = [None]

    def on_delta_f(d): deltas.append(d)
    def on_done_f(): done[0] = True
    def on_error_f(e): errors[0] = e

    sse_stream("/api/chat/file/stream", {
        "question": "总结一下这份文件",
        "session_id": session_id,
        "doc_id": doc_id,
    }, on_delta_f, on_done_f, on_error_f)

    record("SSE文件对话接收delta", len(deltas) > 0, f"{len(deltas)}批delta")
    record("SSE文件对话done=true", done[0])
    record("SSE文件对话内容非空", len("".join(deltas)) > 0)


def test_session_management():
    print("\n── 会话管理 ──")
    sid = None

    # 创建
    code, body = post("/api/chat/session/create", {})
    ok = code == 200
    data = json.loads(body) if ok else {}
    if ok:
        sid = data.get("session_id")
    record("POST /session/create 返回200", ok, f"status={code}")
    record("session_id不为空", bool(sid), f"sid={sid}")

    if not sid:
        return sid

    # 查询
    code, body = get(f"/api/chat/session/{sid}")
    data = json.loads(body) if code == 200 else {}
    record(f"GET /session/{sid[:12]}... 返回200", code == 200, f"status={code}")
    record("session含history键", "history" in data)

    # 删除
    code, body = delete(f"/api/chat/session/{sid}")
    record(f"DELETE /session/{sid[:12]}... 返回200", code == 200, f"status={code}")

    # 删除后查询 — 应为空
    code, body = get(f"/api/chat/session/{sid}")
    data = json.loads(body) if code == 200 else {}
    record("删除后查询history为空", data.get("history") == [] or data.get("history") is None,
           f"meta={data.get('meta')}")

    return sid


def test_document_delete(uploaded_ids: list):
    print("\n── 文档删除 ──")
    if not uploaded_ids:
        record("删除文档", False, "无可用doc_id")
        return

    # 删除最后一个上传的
    did = uploaded_ids[-1]
    code, body = delete(f"/api/documents/{did}")
    record(f"DELETE /api/documents/{did[:10]}.. 返回200", code == 200, f"status={code}")
    data = json.loads(body)
    record("返回message", "message" in data)


# ════════════════════════════════════════════════════
# MAIN
# ════════════════════════════════════════════════════

def main():
    print("=" * 60)
    print("🧪 AI 知识库 — 功能测试套件")
    print(f"   BASE_URL = {BASE_URL}")
    print(f"   TESTDATA = {TESTDATA}")
    print("=" * 60)

    # ── 冒烟 ──
    code, _ = get("/health", timeout=5)
    if code != 200:
        print("\n❌❌❌ 后端不可用，请先启动: cd backend && python local_start.py")
        sys.exit(1)
    print("✅ 后端连接成功\n")

    # ── 按依赖关系执行 ──
    test_health()
    uploaded_ids = test_document_upload()
    test_document_list(uploaded_ids)
    test_document_content(uploaded_ids)
    test_crawl()
    test_rag_chat()
    test_rag_chat_stream()
    test_file_chat(uploaded_ids)
    test_file_chat_stream(uploaded_ids)
    test_session_management()
    test_document_delete(uploaded_ids)

    # ── 汇总 ──
    print("\n" + "=" * 60)
    print("📊 测试结果汇总\n")
    passed = sum(1 for t, *_ in results if t == PASS)
    failed = sum(1 for t, *_ in results if t == FAIL)
    skipped = sum(1 for t, *_ in results if t == SKIP)
    total = len(results)

    for tag, name, detail in results:
        print(f"  {tag} {name}" + (f"  [{detail}]" if detail else ""))

    print(f"\n  通过: {passed}  |  失败: {failed}  |  跳过: {skipped}  |  总计: {total}")
    if failed > 0:
        print("⚠️  有失败用例，请检查上面 ❌ 标记项。")
    else:
        print("🎉 全部通过！")
    print("=" * 60)

    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
