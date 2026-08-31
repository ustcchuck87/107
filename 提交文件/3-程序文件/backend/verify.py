"""离线自测（无需 API key）：python -m backend.verify

覆盖：索引构建、检索、意图路由、多智能体编排、回答生成。
"""
from backend.agents import router
from backend.agents.orchestrator import Orchestrator
from backend.rag.retriever import ensure_index, get_retriever


def main() -> None:
    ensure_index()
    retriever = get_retriever()
    print(f"[1] 知识库片段数: {len(retriever.chunks)}")

    hits = retriever.search("图书馆几点开门")
    print(f"[2] 检索「图书馆几点开门」top{len(hits)}:")
    for h in hits:
        print(f"    - [{h['title']}] score={h['score']}: {h['text'][:40]}...")
    assert hits and hits[0]["title"] == "图书馆", "检索结果异常：未命中图书馆"

    orch = Orchestrator()
    cases = [
        ("东区到西区的校车几点发车", "tool_bus"),
        ("图书馆开放时间", "knowledge"),
        ("你好呀", "general"),
        ("成绩单怎么打印", "knowledge"),
    ]
    for q, expect in cases:
        intent = router.route(q, orch.llm)
        res = orch.chat([{"role": "user", "content": q}])
        print(f"\n[3] 问: {q}")
        print(f"    意图={intent} (期望 {expect})  来源数={len(res['sources'])}")
        print(f"    答: {res['reply'][:150]}")
        assert intent == expect, f"意图路由失败: {q} -> {intent}"
        assert res["reply"], "回答为空"
        assert res["intent"] == intent, "编排结果意图不一致"

    print("\n全部离线自测通过")


if __name__ == "__main__":
    main()
