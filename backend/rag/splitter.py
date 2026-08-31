"""Markdown 文档切分：按段落累积成块，块尾保留重叠段以保持上下文连贯。"""
import re

_PARA_SPLIT = re.compile(r"\n\s*\n")


def split_markdown(text: str, title: str, url: str, chunk_size: int = 300, overlap: int = 80) -> list[tuple[str, str, str]]:
    paras = [p.strip() for p in _PARA_SPLIT.split(text) if p.strip()]
    if not paras:
        return []

    chunks: list[tuple[str, str, str]] = []
    buf: list[str] = []
    size = 0
    for p in paras:
        buf.append(p)
        size += len(p)
        if size >= chunk_size:
            chunks.append(("\n".join(buf), title, url))
            keep: list[str] = []
            keep_size = 0
            for bp in reversed(buf):
                if keep and keep_size + len(bp) > overlap:
                    break
                keep.insert(0, bp)
                keep_size += len(bp)
            buf, size = keep, keep_size
    if buf:
        chunks.append(("\n".join(buf), title, url))
    return chunks
