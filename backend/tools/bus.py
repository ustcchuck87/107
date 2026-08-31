"""校车时刻表工具：结构化 JSON 数据查询（示例数据，可替换为官方时刻表）。"""
import json
import re

from backend.config import DATA_DIR

_TOKEN_SPLIT = re.compile(r"[\s\u2192\u2014\-\/、，,]+")


def _load_lines() -> list[dict]:
    with open(DATA_DIR / "bus.json", encoding="utf-8") as f:
        return json.load(f)["lines"]


def query_bus(query: str = "") -> list[dict]:
    lines = _load_lines()
    q = query.strip()
    if not q:
        return lines
    out = []
    for line in lines:
        hay = " ".join([
            line["name"], line.get("direction", ""),
            line.get("departure", ""), line.get("arrival", ""),
        ])
        tokens = [t for t in _TOKEN_SPLIT.split(hay) if len(t) >= 2]
        matched = [t for t in tokens if t in q]
        if matched:
            out.append((len(matched), line))
    if not out:
        return []
    best = max(n for n, _ in out)
    return [line for n, line in out if n == best or best < 2]


def format_lines(lines: list[dict]) -> str:
    parts = []
    for i, line in enumerate(lines, 1):
        parts.append(
            f"{i}. 【{line['name']}】{line.get('direction', '')}\n"
            f"   发车站点：{line.get('departure', '')} → {line.get('arrival', '')}\n"
            f"   运行时间：{line.get('schedule', '')}\n"
            f"   票价：{line.get('fare', '')}"
        )
    return "\n\n".join(parts)
