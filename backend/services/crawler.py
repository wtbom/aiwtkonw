import httpx
from bs4 import BeautifulSoup
from readability import Document as ReadabilityDoc
from config import get_settings
import hashlib


async def crawl_url(url: str) -> dict:
    """
    爬取单个 URL，提取正文内容。优先用 httpx，失败时尝试 playwright。
    返回: {"title": str, "content": str, "html_snapshot": str, "content_hash": str}
    """
    settings = get_settings()
    html = None

    # 首先尝试 httpx（快速）
    try:
        async with httpx.AsyncClient(timeout=settings.CRAWL_TIMEOUT) as client:
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            }
            resp = await client.get(url, headers=headers)
            html = resp.text
    except Exception:
        pass

    # 如果 httpx 返回空内容（SPA 网站），尝试 playwright
    if not html or len(html.strip()) < 200:
        html = await _crawl_with_playwright(url)

    if not html:
        raise ValueError(f"无法获取页面内容: {url}")

    # 使用 Readability 提取正文
    readable = ReadabilityDoc(html, url=url)
    title = readable.short_title()
    content = readable.summary()

    # 用 BeautifulSoup 清理 HTML 标签，保留有意义的文本
    soup = BeautifulSoup(content, "html.parser")
    # 保留 img alt 文本作为上下文
    for img in soup.find_all("img"):
        alt = img.get("alt", "")
        if alt:
            img.replace_with(f" [图片: {alt}] ")
        else:
            img.decompose()
    text = soup.get_text(separator="\n", strip=True)

    # 清理多余空行
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    text = "\n".join(lines)

    content_hash = hashlib.md5(text.encode("utf-8")).hexdigest()

    return {
        "url": url,
        "title": title,
        "content": text,
        "html_snapshot": html,
        "content_hash": content_hash,
    }


async def _crawl_with_playwright(url: str) -> str | None:
    """使用 Playwright 渲染 JS 后获取页面 HTML"""
    try:
        from playwright.async_api import async_playwright
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            page = await browser.new_page()
            await page.goto(url, wait_until="networkidle", timeout=30000)
            html = await page.content()
            await browser.close()
            return html
    except ImportError:
        pass
    except Exception:
        pass
    return None
