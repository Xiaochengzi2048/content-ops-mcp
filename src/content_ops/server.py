"""content-ops MCP server.

Local only: no network, no credentials, no auto-posting. It gives the model
structure (persona, angles, agenda, platform cards, lint) and lets the human
publish. Notion is handled by returning payloads for the official Notion MCP.
"""
from __future__ import annotations

import json
from datetime import date, datetime

from mcp.server.fastmcp import FastMCP

from . import agenda as ag
from . import lint as lt
from . import store
from .guides import ANGLES, HOOKS, PLATFORMS

mcp = FastMCP(
    "content-ops",
    instructions=(
        "B2B 社媒内容运营助手。流程：persona_interview → set_persona → "
        "plan_agenda（预设议程）→ idea_brief（出选题）→ master_brief（把想法写成母稿）→ "
        "adapt_brief（按平台改写）→ lint_draft（发布前检查）→ Notion 工具存档。"
        "本服务不发布任何内容，发布由用户手动或用平台原生定时完成。"
    ),
)


def _persona_block(p: dict) -> str:
    pillars = "、".join(f"{x['name']}({x['weight']}%)" for x in p["pillars"])
    return (
        f"- 姓名/角色：{p['name'] or '(未填)'} / {p['role'] or '(未填)'} @ {p['company'] or '(未填)'}\n"
        f"- 目标受众：{p['audience'] or '(未填)'}；市场：{p['markets'] or '(未填)'}\n"
        f"- 专长：{'、'.join(p['expertise']) or '(未填)'}\n"
        f"- 目标：{p['goal'] or '(未填)'}\n"
        f"- 语气：{p['tone']}；语言：{'/'.join(p['languages'])}\n"
        f"- 口头禅/签名风格：{p['signature'] or '(无)'}\n"
        f"- 回避话题：{'、'.join(p['avoid_topics']) or '(无)'}\n"
        f"- 内容支柱：{pillars}"
    )


# ---------------------------------------------------------------- persona
@mcp.tool()
def persona_interview() -> dict:
    """首次使用：返回一组访谈问题。请逐个（或分组）问用户，再调用 set_persona 保存答案。"""
    return {
        "exists": store.persona_exists(),
        "instruction": "用对话方式问用户，每次问 2-3 个，不要一次抛完。答完后调用 set_persona。",
        "questions": [
            {"field": "name", "q": "你想在社媒上用什么名字/称呼？"},
            {"field": "role", "q": "你的岗位是什么？（例：企业销售、产品经理、独立顾问）"},
            {"field": "company", "q": "所在公司？（可不填；填了会让改写更有立场感）"},
            {"field": "audience", "q": "你最想被谁看到？（例：出海团队的增长负责人、模型厂商的 BD）"},
            {"field": "markets", "q": "关注哪些市场/行业？"},
            {"field": "expertise", "q": "你最能说出独到观点的 2-3 个领域？（列表）"},
            {"field": "goal", "q": "做账号的目标？（例：被客户记住、拿到询盘、行业影响力）"},
            {"field": "tone", "q": "你希望读起来像什么样的人？给 1-2 个形容词或举一个你喜欢的账号"},
            {"field": "languages", "q": "发什么语言？zh / en / bilingual（可多选，列表）"},
            {"field": "signature", "q": "有没有常用的开头、口头禅或固定结尾？"},
            {"field": "avoid_topics", "q": "哪些话题你不想碰？（列表）"},
            {"field": "blocked_terms", "q": "有没有绝对不能出现在内容里的词？（客户名、内部项目名等，列表，可空）"},
            {"field": "pillars", "q": "想分哪几类内容、各占多少比例？默认：数据洞察40/方法教程25/行业观点20/个人成长15，要改吗？"},
            {"field": "cadence", "q": "每周在各平台发几条？（例：linkedin 3, x 3, wechat 0）"},
        ],
        "platforms": list(PLATFORMS),
    }


@mcp.tool()
def set_persona(fields: dict) -> dict:
    """保存/更新 persona（部分字段即可，会与已有内容合并）。字段见 persona_interview。"""
    return store.save_persona(fields)


@mcp.tool()
def get_persona() -> dict:
    """读取当前 persona。"""
    return {"exists": store.persona_exists(), "persona": store.load_persona()}


# ---------------------------------------------------------------- ideas
@mcp.tool()
def idea_brief(count: int = 5, pillar: str = "", seed: str = "") -> str:
    """生成选题的工作单。返回 persona、切入角度公式、近期已用选题；
    请据此产出 count 个选题（每个含：标题、支柱、角度、钩子、需要的数据、适合平台）。
    seed 可填用户随口说的想法/新闻/数据，则围绕它发散。"""
    p = store.load_persona()
    names = [x["name"] for x in p["pillars"]]
    use = [pillar] if pillar in names else names
    angle_text = "\n".join(
        f"[{n}]\n" + "\n".join(f"  - {a}" for a in ANGLES.get(n, ["(自定义支柱：自由发挥)"])) for n in use
    )
    recent = [i.get("title", "") for i in store.load_ideas()[-15:]]
    return (
        f"## 任务\n为下面这个人出 {count} 个社媒选题。\n\n"
        f"## Persona\n{_persona_block(p)}\n\n"
        f"## 用户给的种子想法\n{seed or '(无，请从受众痛点和他的专长出发)'}\n\n"
        f"## 可用切入角度\n{angle_text}\n\n"
        f"## 钩子公式\n" + "\n".join(f"- {h}" for h in HOOKS) + "\n\n"
        f"## 近期已用（避免重复）\n{json.dumps(recent, ensure_ascii=False)}\n\n"
        "## 要求\n- 每个选题必须能用他真实经历或公开数据支撑，不要编造数据\n"
        "- 标注需要的数据是什么、去哪取；只用公开或有授权的数据\n"
        "- 至少一个选题不依赖任何数据（纯观点或经验）\n"
        "- 输出后问用户选哪个，选定后调用 save_idea"
    )


@mcp.tool()
def save_idea(title: str, pillar: str, angle: str = "", note: str = "") -> dict:
    """把选定的选题记入本地想法库（用于以后去重）。"""
    rec = {"title": title, "pillar": pillar, "angle": angle, "note": note,
           "saved_at": datetime.now().isoformat(timespec="seconds")}
    store.save_idea(rec)
    return rec


@mcp.tool()
def list_ideas(limit: int = 20) -> list[dict]:
    """查看最近记录的想法。"""
    return store.load_ideas()[-limit:]


# ---------------------------------------------------------------- drafting
@mcp.tool()
def master_brief(idea: str, pillar: str = "") -> str:
    """把用户随口说的想法变成母稿的工作单：先追问缺失信息，再按母稿结构写作。"""
    p = store.load_persona()
    return (
        f"## 想法\n{idea}\n\n## 支柱\n{pillar or '(由你判断最合适的支柱)'}\n\n"
        f"## Persona\n{_persona_block(p)}\n\n"
        "## 步骤\n"
        "1. 先用 2-3 个问题追问用户：他自己的判断是什么？有什么真实经历/案例？有哪些他能确认的事实或数据（含来源和周期）？\n"
        "2. 信息足够后写母稿，结构：\n"
        "   - 钩子：一个反直觉的数据或问题\n"
        "   - 发现：2-3 个要点，每点一句事实加一句解读\n"
        "   - 所以呢：对读者意味着什么\n"
        "   - 行动/提问：一个能引发评论的问题\n"
        "3. 用 persona 的语气写，保留他的真实观点；不要编造数据、案例或经历\n"
        "4. 母稿中凡有数据，都在括号里标 来源/周期/web 或 app/是否估算\n"
        "5. 写完问用户要改哪里，再进入 adapt_brief"
    )


@mcp.tool()
def platform_guide(platform: str = "") -> dict:
    """查看平台风格卡。不传 platform 则返回全部。"""
    if platform:
        return PLATFORMS.get(platform, {"error": f"未知平台，可选: {list(PLATFORMS)}"})
    return PLATFORMS


@mcp.tool()
def adapt_brief(draft: str, platforms: list[str], language: str = "") -> str:
    """按平台改写的工作单。language: zh / en / bilingual，留空则取 persona 设置。"""
    p = store.load_persona()
    lang = language or ("bilingual" if len(p["languages"]) > 1 else p["languages"][0])
    cards = ""
    for pl in platforms:
        c = PLATFORMS.get(pl)
        if not c:
            cards += f"\n### {pl}\n未知平台\n"
            continue
        cards += (f"\n### {c['label']}（上限 {c['limit']}，建议 {c['sweet_spot']}）\n"
                  + "\n".join(f"- {s}" for s in c["style"]) + "\n")
    return (
        f"## 母稿\n{draft}\n\n## Persona\n{_persona_block(p)}\n\n## 目标语言\n{lang}\n\n"
        f"## 平台风格卡{cards}\n"
        "## 要求\n- 每个平台重写开头、例子和语气，不要只是裁剪长度；同一内容各平台不要一字不差\n"
        "- 保留母稿的事实、来源和周期标注，不新增数据\n"
        "- 双语：先中文后英文，两段都能独立成立\n"
        "- 每个版本写完调用 lint_draft，未通过就改到通过；通过后再给用户看"
    )


@mcp.tool()
def lint_draft(draft: str, platform: str, ai_assisted: bool = True) -> dict:
    """发布前检查（规则型，非绝对）：字数、数据来源与周期、夸大承诺、攻击性、传闻、
    个人禁用词/回避话题、平台特有规则。passed=False 时必须修改。"""
    p = store.load_persona()
    return lt.run(draft, platform, p["blocked_terms"], p["avoid_topics"],
                  bilingual=len(p["languages"]) > 1 or "bilingual" in p["languages"],
                  ai_assisted=ai_assisted)


# ---------------------------------------------------------------- agenda
@mcp.tool()
def plan_agenda(weeks: int = 4, start: str = "", cadence: dict | None = None) -> dict:
    """预设议程：按 persona 的内容支柱比例和各平台频率，排出未来几周每天发什么类型。
    start 为 YYYY-MM-DD，默认今天。cadence 例 {"linkedin":3,"x":3}，不传用 persona 设置。
    各平台的发布日会错开，避免同一天多平台发相似内容。"""
    p = store.load_persona()
    s = date.fromisoformat(start) if start else date.today()
    cad = cadence or p["cadence"]
    langs = {}
    for pl in cad:
        if pl in ("linkedin",) and len(p["languages"]) > 1:
            langs[pl] = "bilingual"
        elif p["languages"] == ["en"]:
            langs[pl] = "en"
        else:
            langs[pl] = p["languages"][0] if len(p["languages"]) == 1 else "zh"
    rows = ag.plan(s, weeks, cad, p["pillars"], langs)
    return {"count": len(rows), "rows": rows,
            "next": "把 rows 给用户确认；确认后用 notion_pages_from_agenda 生成 Notion 页面载荷"}


# ---------------------------------------------------------------- notion
@mcp.tool()
def notion_database_schema() -> dict:
    """返回创建 Notion 内容库所需的 properties（Notion API 格式）。
    用官方 Notion MCP 的创建数据库工具，把这个 properties 原样传入。"""
    names = [x["name"] for x in store.load_persona()["pillars"]]
    return {"title_suggestion": "内容日历", "properties": ag.notion_schema(names),
            "note": "创建后记下 database_id，后续页面都建在这个库里"}


@mcp.tool()
def notion_pages_from_agenda(rows: list[dict]) -> dict:
    """把 plan_agenda 的 rows 转成 Notion 页面载荷列表。
    每项含 properties 和 content，逐个用官方 Notion MCP 的创建页面工具写入。"""
    return {"pages": [ag.notion_page(r) for r in rows]}


@mcp.tool()
def notion_page_for_draft(platform: str, pillar: str, publish_date: str, title: str,
                          body: str, language: str = "zh", source: str = "",
                          lint_result: str = "") -> dict:
    """把一篇已改写的草稿转成 Notion 页面载荷（状态默认『待审』）。
    lint_result 取：通过 / 有警告 / 未通过。"""
    row = {"platform": platform, "pillar": pillar, "date": publish_date, "topic": title,
           "language": language, "status": "待审", "source": source, "lint": lint_result}
    return ag.notion_page(row, body)


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
