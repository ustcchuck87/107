"""知识库文档加载。

约定 data/ 下每个 .md 文件为一篇文档：
  第一行: # 标题
  第二行(可选): > 来源：https://...
"""
import re
from pathlib import Path

from backend.config import DATA_DIR
from backend.rag.splitter import split_markdown

_TITLE_RE = re.compile(r"^#\s+(.+)$")
_URL_RE = re.compile(r"^[>\s]*来源[:：]\s*(\S+)")


def _parse_header(text: str) -> tuple[str, str]:
    lines = text.splitlines()
    title = ""
    url = ""
    for line in lines[:3]:
        m = _TITLE_RE.match(line)
        if m and not title:
            title = m.group(1).strip()
        m = _URL_RE.match(line)
        if m and not url:
            url = m.group(1).strip()
    return title, url


def load_documents(data_dir: Path = DATA_DIR) -> list[dict]:
    docs = []
    for f in sorted(data_dir.glob("*.md")):
        raw = f.read_text(encoding="utf-8")
        title, url = _parse_header(raw)
        body = "\n".join(line for line in raw.splitlines() if not _URL_RE.match(line) and not _TITLE_RE.match(line))
        docs.append({"title": title or f.stem, "url": url, "text": body.strip()})
    return docs


def load_chunks(data_dir: Path = DATA_DIR) -> list[dict]:
    chunks = []
    for doc in load_documents(data_dir):
        for text, title, url in split_markdown(doc["text"], doc["title"], doc["url"]):
            chunks.append({"text": text, "title": title, "url": url})
    return chunks
