"""Lightweight, rule-based pre-publish checks. Heuristics, not a guarantee."""
from __future__ import annotations

import re

from .guides import PLATFORMS

CN_PLATFORMS = {"wechat", "jike", "maimai", "zhihu"}

OVERPROMISE = re.compile(r"保证|一定会|100%|稳赚|必然|guarantee|guaranteed|risk[- ]free", re.I)
ATTACK = re.compile(r"垃圾|骗子|骗局|智商税|scam|fraud|garbage", re.I)
INSIDER = re.compile(r"内部消息|据传|听说|小道消息|内幕|裁员|融资传闻|leaked?|rumou?r|insider", re.I)
POLITICS = re.compile(r"制裁|地缘|监管|政治|sanction|geopolit|regulat", re.I)
NUMBER = re.compile(r"\d+(\.\d+)?\s*(%|万|亿|[kKmMbB]\b|million|billion)|\b\d{2,}\b")
SOURCE = re.compile(r"来源|数据来源|source|similarweb|据.{0,10}数据", re.I)
ESTIMATE = re.compile(r"估算|估计|预估|约|大约|estimate|approx|~", re.I)
TRAFFIC = re.compile(r"流量|访问量|visits?|traffic|MAU|DAU|用户数", re.I)
PERIOD = re.compile(r"20\d{2}|\d{1,2}\s*月|Q[1-4]|[Jj]an|[Ff]eb|[Mm]ar|[Aa]pr|[Mm]ay|[Jj]un|[Jj]ul|[Aa]ug|[Ss]ep|[Oo]ct|[Nn]ov|[Dd]ec|本月|上月|last month|this month")
CJK = re.compile(r"[一-鿿]")
LATIN_WORDS = re.compile(r"[A-Za-z]{3,}")


def run(draft: str, platform: str, blocked_terms: list[str] | None = None,
        avoid_topics: list[str] | None = None, bilingual: bool = False,
        ai_assisted: bool = True) -> dict:
    errors: list[str] = []
    warnings: list[str] = []
    info: list[str] = []
    p = PLATFORMS.get(platform)
    if not p:
        return {"passed": False, "errors": [f"未知平台: {platform}"], "warnings": [], "info": []}

    for term in blocked_terms or []:
        if term and term.lower() in draft.lower():
            errors.append(f"含个人禁用词: {term}")
    for topic in avoid_topics or []:
        if topic and topic.lower() in draft.lower():
            warnings.append(f"触及你设定的回避话题: {topic}")

    n = len(draft)
    if n > p["limit"]:
        errors.append(f"超出 {p['label']} 字数上限: {n}/{p['limit']}")
    if platform == "x" and n > 280:
        warnings.append("X 单条超过 280，需拆成 thread（每条 ≤280）")

    if OVERPROMISE.search(draft):
        errors.append("含夸大承诺措辞（保证/一定/100% 等），建议改成有条件的表述")
    if ATTACK.search(draft):
        errors.append("含攻击性措辞，不要评价对方人品或产品『垃圾』")
    if INSIDER.search(draft):
        warnings.append("疑似涉及未公开消息或传闻；只陈述公开数据反映的现象，不猜测公司内部")
    if POLITICS.search(draft):
        warnings.append("涉及政策/地缘话题；建议只陈述数据，不加立场")

    if NUMBER.search(draft):
        if not SOURCE.search(draft):
            errors.append("出现数据但没有标注来源（例：来源：Similarweb，2026-11，web）")
        if not PERIOD.search(draft):
            warnings.append("数据缺少统计周期（哪个月/季度）")
        if TRAFFIC.search(draft) and not ESTIMATE.search(draft):
            warnings.append("流量/用户类数据多为估算值，建议写明『估算』并区分 web / app")

    if platform == "linkedin":
        tags = re.findall(r"#\w+", draft)
        if len(tags) > 3:
            warnings.append(f"LinkedIn hashtag 过多: {len(tags)}（建议 ≤3）")
        first = draft.strip().split("\n", 1)[0]
        if len(first) > 140:
            warnings.append("首行过长，折叠前读不完，建议压到 140 字符内")
        if bilingual and not (CJK.search(draft) and len(LATIN_WORDS.findall(draft)) >= 15):
            warnings.append("你设置了双语，但草稿看起来只有一种语言")

    if platform == "x" and len(re.findall(r"#\w+", draft)) > 2:
        warnings.append("X hashtag 建议 ≤2")

    if ai_assisted and platform in CN_PLATFORMS:
        info.append("国内平台对 AI 生成内容有标识要求，发布时按平台功能勾选或标注")
    if "http" in draft and platform in {"jike", "maimai"}:
        info.append("外链可能被降权，数据来源可写文字而非链接")
    info.append("发布前请对照你所在公司的社交媒体与数据使用政策")

    return {"passed": not errors, "errors": errors, "warnings": warnings, "info": info}
