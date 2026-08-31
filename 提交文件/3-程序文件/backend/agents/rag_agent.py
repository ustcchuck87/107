"""知识库智能体：RAG 检索 + LLM 生成，答案带来源引用。"""
from backend.agents.llm import LLMClient
from backend.config import RETRIEVE_TOP_K
from backend.rag.retriever import get_retriever

_SYSTEM_TEMPLATE = (
    "你是「科小助」，中国科学技术大学校园信息助手。\n"
    "规则：\n"
    "1. 仅根据给定的资料回答，资料不足时明确说明，不要编造；\n"
    "2. 回答引用资料时，在对应句末标注 [片段N] 编号；\n"
    "3. 使用简洁的中文回答。\n\n"
    "资料：\n{context}"
)


def _mock_reply(query: str, hits: list[dict]) -> str:
    lines = ["根据知识库检索到的资料（离线演示模式，未配置 LLM API）："]
    for i, hit in enumerate(hits, 1):
        snippet = hit["text"].replace("\n", " ")[:120]
        lines.append(f"{i}. [片段{i}] {snippet}")
    lines.append("（配置 LLM_API_KEY / LLM_BASE_URL 后，将由大模型生成完整的自然语言回答）")
    return "\n".join(lines)


def answer(query: str, llm: LLMClient) -> dict:
    hits = get_retriever().search(query, RETRIEVE_TOP_K)
    if not hits:
        return {
            "reply": "知识库中暂未找到相关信息，建议换个说法试试，或直接联系相关部门咨询。",
            "sources": [],
            "intent": "knowledge",
        }
    context = "\n\n".join(f"[片段{i}] {h['text']}" for i, h in enumerate(hits, 1))
    reply = None
    if llm.available:
        reply = llm.chat([
            {"role": "system", "content": _SYSTEM_TEMPLATE.format(context=context)},
            {"role": "user", "content": query},
        ])
    if not reply:
        reply = _mock_reply(query, hits)

    sources, seen = [], set()
    for h in hits:
        key = (h["title"], h["url"])
        if key in seen:
            continue
        seen.add(key)
        sources.append({"title": h["title"], "url": h["url"]})
    return {"reply": reply, "sources": sources, "intent": "knowledge"}
