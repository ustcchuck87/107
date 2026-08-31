"""工具智能体：校车时刻查询（函数调用）。"""
from backend.tools.bus import format_lines, query_bus


def run(query: str) -> dict:
    lines = query_bus(query)
    if not lines:
        return {
            "reply": "暂未找到相关校车线路信息，可以试试问「校车」「东区到西区」等关键词。",
            "sources": [],
            "intent": "tool_bus",
        }
    return {
        "reply": f"为你找到 {len(lines)} 条校车线路信息：\n\n{format_lines(lines)}",
        "sources": [{"title": "校车时刻数据（示例，请以官方发布为准）", "url": ""}],
        "intent": "tool_bus",
    }
