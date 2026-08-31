"""意图路由：优先 LLM 判断，失败时回退关键词规则（离线可用）。"""
from backend.agents.llm import LLMClient

INTENTS = ["tool_bus", "knowledge", "general"]

_ROUTE_PROMPT = (
    "你是意图路由器。根据用户问题，仅输出以下三个词之一：\n"
    "tool_bus：用户询问校车、班车、通勤车时刻或线路\n"
    "knowledge：用户询问校园信息（图书馆、食堂、办事流程、选课、运动场馆、网络服务、校历等）\n"
    "general：其他问题或闲聊\n"
    "只输出一个词，不要解释。"
)

_KEYWORDS: dict[str, list[str]] = {
    "tool_bus": ["校车", "班车", "通勤"],
    "knowledge": [
        "图书馆", "开放时间", "食堂", "办事", "流程", "选课", "成绩", "奖学金",
        "保研", "体育馆", "运动", "自习", "借书", "一卡通", "打印", "证明",
        "网络", "wifi", "WiFi", "邮箱", "校历", "放假", "开学", "教务",
    ],
}


def route(query: str, llm: LLMClient | None = None) -> str:
    if llm is not None and llm.available:
        answer = llm.chat(
            [{"role": "system", "content": _ROUTE_PROMPT}, {"role": "user", "content": query}],
            temperature=0.0,
            max_tokens=16,
        )
        if answer in INTENTS:
            return answer
    for intent, kws in _KEYWORDS.items():
        for kw in kws:
            if kw in query:
                return intent
    return "general"
