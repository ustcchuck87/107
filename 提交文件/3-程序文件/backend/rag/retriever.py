"""混合检索：TF-IDF 向量相似度 + 关键词重叠。

MVP 采用本地 TF-IDF（jieba 分词），无需外部 embedding 服务，跨平台零依赖；
后续可替换为「词元计划」embedding API 以进一步提升效果。
"""
import pickle
import re
from pathlib import Path

import jieba
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from backend import config
from backend.rag.loader import load_chunks

_NON_WORD = re.compile(r"[^\w\u4e00-\u9fff]+")
_TOKENS: dict[str, list[str]] = {}


def _tokenize(text: str) -> list[str]:
    if text not in _TOKENS:
        _TOKENS[text] = [w for w in jieba.lcut(text) if w.strip() and not _NON_WORD.fullmatch(w)]
    return _TOKENS[text]


class Retriever:
    def __init__(self, chunks: list[dict] | None = None):
        self.chunks = chunks or []
        self.vectorizer: TfidfVectorizer | None = None
        self.matrix = None

    def search(self, query: str, top_k: int | None = None) -> list[dict]:
        top_k = top_k or config.RETRIEVE_TOP_K
        if not self.chunks or self.vectorizer is None:
            return []
        sim = cosine_similarity(self.vectorizer.transform([query]), self.matrix)[0]
        qt = set(_tokenize(query))
        overlap = np.array([len(qt & set(_TOKENS.get(c["text"], []))) for c in self.chunks], dtype=float)
        score = 0.7 * sim + 0.3 * (overlap / max(1.0, len(qt)))
        order = np.argsort(-score)
        out = []
        for i in order:
            if score[i] <= 0:
                break
            c = self.chunks[i]
            out.append({"score": round(float(score[i]), 4), "text": c["text"], "title": c["title"], "url": c["url"]})
        return out[:top_k]

    @classmethod
    def build(cls, chunks: list[dict]) -> "Retriever":
        r = cls(chunks)
        r.vectorizer = TfidfVectorizer(tokenizer=_tokenize, token_pattern=None)
        r.matrix = r.vectorizer.fit_transform([c["text"] for c in chunks])
        return r

    def save(self, path: Path) -> None:
        with open(path, "wb") as f:
            pickle.dump({"chunks": self.chunks, "vectorizer": self.vectorizer, "matrix": self.matrix}, f)

    @classmethod
    def load(cls, path: Path) -> "Retriever":
        with open(path, "rb") as f:
            data = pickle.load(f)
        r = cls(data["chunks"])
        r.vectorizer = data["vectorizer"]
        r.matrix = data["matrix"]
        return r


_instance: Retriever | None = None


def get_retriever() -> Retriever:
    global _instance
    if _instance is None:
        if config.INDEX_CACHE.exists():
            _instance = Retriever.load(config.INDEX_CACHE)
        else:
            _instance = Retriever.build(load_chunks(config.DATA_DIR))
            _instance.save(config.INDEX_CACHE)
    return _instance


def ensure_index() -> None:
    if not config.INDEX_CACHE.exists():
        get_retriever()
