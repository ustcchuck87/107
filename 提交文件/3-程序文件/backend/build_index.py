"""构建知识库检索索引：python -m backend.build_index"""
from backend import config
from backend.rag.retriever import ensure_index, get_retriever


def main() -> None:
    ensure_index()
    retriever = get_retriever()
    print(f"索引就绪：{len(retriever.chunks)} 个片段 -> {config.INDEX_CACHE}")


if __name__ == "__main__":
    main()
