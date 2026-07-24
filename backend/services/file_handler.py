import os
import shutil
from pathlib import Path
from config import get_settings


UPLOAD_DIR = Path(get_settings().UPLOAD_DIR)
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


def save_uploaded_file(file, filename: str) -> str:
    """保存上传的文件"""
    filepath = UPLOAD_DIR / filename
    with open(filepath, "wb") as f:
        content = file.file.read()
        f.write(content)
    return str(filepath)


def read_file_content(filepath: str) -> tuple[str, str]:
    """读取文件内容，返回 (纯文本, 扩展名)"""
    ext = Path(filepath).suffix.lower()

    if ext == ".txt":
        return Path(filepath).read_text(encoding="utf-8"), ext

    elif ext == ".md":
        return Path(filepath).read_text(encoding="utf-8"), ext

    elif ext == ".pdf":
        from pypdf import PdfReader
        reader = PdfReader(filepath)
        texts = []
        for page in reader.pages:
            text = page.extract_text()
            if text:
                texts.append(text)
        return "\n".join(texts), ext

    elif ext == ".docx":
        from docx import Document
        doc = Document(filepath)
        return "\n".join(p.text for p in doc.paragraphs if p.text), ext

    elif ext == ".pptx":
        from pptx import Presentation
        prs = Presentation(filepath)
        texts = []
        for slide in prs.slides:
            for shape in slide.shapes:
                if shape.has_text_frame:
                    for para in shape.text_frame.paragraphs:
                        if para.text.strip():
                            texts.append(para.text.strip())
        return "\n".join(texts), ext

    elif ext == ".xlsx":
        from openpyxl import load_workbook
        wb = load_workbook(filepath, read_only=True)
        texts = []
        for ws in wb.worksheets:
            for row in ws.iter_rows(values_only=str):
                cell_texts = [str(c) for c in row if c]
                if cell_texts:
                    texts.append("\t".join(cell_texts))
        wb.close()
        return "\n".join(texts), ext

    elif ext == ".csv":
        import csv
        texts = []
        with open(filepath, "r", encoding="utf-8-sig") as f:
            reader = csv.reader(f)
            for row in reader:
                texts.append("\t".join(row))
        return "\n".join(texts), ext

    else:
        # 尝试通用读取
        return Path(filepath).read_text(encoding="utf-8", errors="ignore"), ext


def delete_file(filepath: str) -> bool:
    """删除文件"""
    try:
        os.remove(filepath)
        return True
    except FileNotFoundError:
        return False
