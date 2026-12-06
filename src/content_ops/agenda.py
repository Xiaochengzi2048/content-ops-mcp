"""Deterministic agenda planner and Notion payload helpers."""
from __future__ import annotations

from datetime import date, timedelta

from .guides import ANGLES, PLATFORMS, PREFERRED_DAYS

STATUSES = ["选题", "起草", "待审", "已批准", "已排期", "已发布"]
LANG_LABEL = {"zh": "中文", "en": "英文", "bilingual": "双语"}


def _pillar_cycle(pillars: list[dict], length: int = 20) -> list[str]:
    """Spread pillars across `length` slots proportionally to weight, interleaved."""
    total = sum(max(p.get("weight", 0), 0) for p in pillars) or 1
    credit = {p["name"]: 0.0 for p in pillars}
    out: list[str] = []
    for _ in range(length):
        for p in pillars:
            credit[p["name"]] += max(p.get("weight", 0), 0) / total
        pick = max(credit, key=credit.get)
        credit[pick] -= 1
        out.append(pick)
    return out


def plan(start: date, weeks: int, cadence: dict[str, int], pillars: list[dict],
         languages: dict[str, str] | None = None) -> list[dict]:
    languages = languages or {}
    monday = start - timedelta(days=start.weekday())
    cycle = _pillar_cycle(pillars)
    rows: list[dict] = []
    offset = 0
    for w in range(weeks):
        for platform, per_week in cadence.items():
            if platform not in PLATFORMS or per_week <= 0:
                continue
            days = PREFERRED_DAYS.get(platform, [0, 2, 4])
            chosen = sorted(days[: min(per_week, len(days))])
            for d in chosen:
                day = monday + timedelta(weeks=w, days=d)
                if day < start:
                    continue
                pillar = cycle[offset % len(cycle)]
                offset += 1
                angles = ANGLES.get(pillar, [])
                rows.append({
                    "date": day.isoformat(),
                    "platform": platform,
                    "pillar": pillar,
                    "language": languages.get(platform, "zh"),
                    "angle_hint": angles[(offset - 1) % len(angles)] if angles else "",
                    "status": "选题",
                    "topic": "",
                })
    rows.sort(key=lambda r: (r["date"], r["platform"]))
    return rows


def notion_schema(pillar_names: list[str]) -> dict:
    """Properties for creating the Notion database (Notion API property format)."""
    def opts(names, colors=None):
        return {"select": {"options": [{"name": n} for n in names]}}
    return {
        "标题": {"title": {}},
        "状态": opts(STATUSES),
        "支柱": opts(pillar_names),
        "平台": opts([p["label"] for p in PLATFORMS.values()]),
        "语言": opts(list(LANG_LABEL.values())),
        "切入角度": {"rich_text": {}},
        "数据来源": {"rich_text": {}},
        "Lint 结果": opts(["通过", "有警告", "未通过"]),
        "发布日期": {"date": {}},
    }


def notion_page(row: dict, body: str = "") -> dict:
    """One page payload: {properties, content}. Pass to the Notion MCP create-page tool."""
    label = PLATFORMS.get(row["platform"], {}).get("label", row["platform"])
    title = row.get("topic") or f"[{row['pillar']}] {row.get('angle_hint', '')}".strip()
    props = {
        "标题": {"title": [{"text": {"content": title}}]},
        "状态": {"select": {"name": row.get("status", "选题")}},
        "支柱": {"select": {"name": row["pillar"]}},
        "平台": {"select": {"name": label}},
        "语言": {"select": {"name": LANG_LABEL.get(row.get("language", "zh"), "中文")}},
        "切入角度": {"rich_text": [{"text": {"content": row.get("angle_hint", "")}}]},
        "发布日期": {"date": {"start": row["date"]}},
    }
    if row.get("source"):
        props["数据来源"] = {"rich_text": [{"text": {"content": row["source"]}}]}
    if row.get("lint"):
        props["Lint 结果"] = {"select": {"name": row["lint"]}}
    return {"properties": props, "content": body}
