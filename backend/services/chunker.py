"""文本分块器 — 按固定大小+重叠切分文档，支持 Markdown 结构感知"""
import re


class TextChunker:
    """基于固定窗口和重叠的文本分块，自动感知 Markdown 结构"""

    def __init__(self, max_chunk_size: int = 500, chunk_overlap: int = 50):
        from config import get_settings
        settings = get_settings()
        self.max_chunk_size = max_chunk_size or settings.MAX_CHUNK_SIZE
        self.chunk_overlap = chunk_overlap or settings.CHUNK_OVERLAP

    def split(self, text: str) -> list[str]:
        """将文本切分为多个重叠的块，自动识别纯文本 vs Markdown"""
        if not text or not text.strip():
            return []

        # 检测是否为 Markdown：包含 ## 标题、``` 代码块、| 表格行
        if self._is_markdown(text):
            sections = self._split_markdown(text)
        else:
            sections = self._split_plain(text)

        return [c.strip() for c in sections if c.strip()]

    def _is_markdown(self, text: str) -> bool:
        """粗略检测文本是否为 Markdown"""
        return bool(
            re.search(r'^#{1,6}\s', text, re.MULTILINE)
            or re.search(r'```', text)
            or re.search(r'^\|.+\|', text, re.MULTILINE)
            or re.search(r'^---\s*$', text, re.MULTILINE)
        )

    def _split_markdown(self, text: str) -> list[str]:
        """Markdown 感知分块：按 ## 标题切分，保持代码块和表格完整"""
        # 提取 frontmatter（--- 包裹的 YAML 头）
        fm_match = re.match(r'^---\s*\n(.*?)\n---\s*\n', text, re.DOTALL)
        frontmatter = ""
        body = text
        if fm_match:
            frontmatter = fm_match.group(0)
            body = text[fm_match.end():]

        # 按 ## 级别标题切分（h2 是合理的分段粒度）
        sections = re.split(r'(?=^##\s)', body, flags=re.MULTILINE)

        chunks = []
        for section in sections:
            if not section.strip():
                continue
            # 前置 frontmatter 到第一个 section
            if frontmatter and not chunks:
                section = frontmatter + section

            if len(section) <= self.max_chunk_size * 1.2:
                chunks.append(section)
            else:
                # 对过长的 section 做子切分：保护代码块和表格
                chunks.extend(self._split_long_section(section))

        # 合并过短的相邻块
        chunks = self._merge_short(chunks)
        return chunks

    def _split_long_section(self, text: str) -> list[str]:
        """在保护代码块和表格的前提下切分超长 section"""
        # 用占位符保护代码块和表格
        fences = []

        def _protect(m):
            fences.append(m.group(0))
            return f"\n__FENCE_{len(fences) - 1}__\n"

        # 保护围栏代码块
        text = re.sub(r'```[\s\S]*?```', _protect, text)
        # 保护 Markdown 表格（连续的 | 行）
        text = re.sub(r'(?:^\|.+\|\s*$\n?)+', _protect, text, flags=re.MULTILINE)

        # 按段落/句子切分
        paragraphs = [p.strip() for p in text.splitlines() if p.strip()]
        chunks = []
        current = ""
        for para in paragraphs:
            if len(para) > self.max_chunk_size:
                if current:
                    chunks.append(current)
                    current = ""
                # 超长段落按句子切
                chunks.extend(self._split_sentences(para))
            elif len(current) + len(para) + 1 <= self.max_chunk_size:
                current = f"{current}\n{para}" if current else para
            else:
                if current:
                    chunks.append(current)
                current = para
        if current.strip():
            chunks.append(current)

        # 还原占位符
        def _restore(m):
            idx = int(m.group(1))
            return fences[idx]
        chunks = [re.sub(r'__FENCE_(\d+)__', _restore, c) for c in chunks]
        return chunks

    def _split_plain(self, text: str) -> list[str]:
        """纯文本分块（原有逻辑）"""
        paragraphs = [p.strip() for p in text.splitlines() if p.strip()]
        chunks = []
        current = ""
        for para in paragraphs:
            if len(para) > self.max_chunk_size:
                if current:
                    chunks.append(current)
                    current = ""
                chunks.extend(self._split_sentences(para))
            elif len(current) + len(para) + 1 <= self.max_chunk_size:
                current = f"{current}\n{para}" if current else para
            else:
                if current:
                    chunks.append(current)
                current = para
        if current.strip():
            chunks.append(current)
        return chunks

    def _split_sentences(self, text: str) -> list[str]:
        """超长文本按句子粒度切分"""
        sentences = re.split(r'([。！？；\n])', text)
        result = []
        buffer = ""
        for s in sentences:
            if not s.strip():
                continue
            if len(buffer) + len(s) <= self.max_chunk_size:
                buffer += s
            else:
                if buffer:
                    result.append(buffer.strip())
                buffer = s
        if buffer.strip():
            result.append(buffer.strip())
        return result

    def _merge_short(self, chunks: list[str]) -> list[str]:
        """合并过短的相邻块，避免碎片化"""
        min_size = self.max_chunk_size // 3
        merged = []
        for chunk in chunks:
            if merged and len(merged[-1]) + len(chunk) + 1 <= self.max_chunk_size and len(merged[-1]) < min_size:
                merged[-1] = f"{merged[-1]}\n{chunk}"
            else:
                merged.append(chunk)
        return merged
