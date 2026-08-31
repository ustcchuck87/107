"""主控智能体：意图路由 + 多智能体编排。"""
from backend.agents import rag_agent, router, tool_agent
from backend.agents.llm import LLMClient


class Orchestrator:
    def __init__(self) -> None:
        self.llm = LLMClient()

    def reload_llm(self) -> None:
        self.llm.reload()

    def chat(self, messages: list[dict]) -> dict:
        query = ""
        for m in reversed(messages):
            if m.get("role") == "user":
                query = m.get("content", "")
                break

        intent = router.route(query, self.llm)
        if intent == "tool_bus":
            return tool_agent.run(query)
        if intent == "knowledge":
            return rag_agent.answer(query, self.llm)
        return self._general(query)

    def _general(self, query: str) -> dict:
        if self.llm.available:
            reply = self.llm.chat([
                {"role": "system", "content": (
                    "你是「科小助」，中国科学技术大学校园生活助手。回答要简洁友好；"
                    "若用户询问校园具体事务（校车、图书馆、办事流程等），引导其具体提问。"
                )},
                {"role": "user", "content": query},
            ])
            if reply:
                return {"reply": reply, "sources": [], "intent": "general"}
        return {
            "reply": "我是「科小助」，当前为离线演示模式。可以问我：\n· 校车几点发车\n· 图书馆几点开门\n· 成绩单怎么打印",
            "sources": [],
            "intent": "general",
        }
