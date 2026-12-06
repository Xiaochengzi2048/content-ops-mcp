# content-ops-mcp

一个**本地运行**的 MCP 服务，帮 B2B 从业者（销售、顾问、产品等）把社交媒体运营起来：
设定 persona、产出选题、预设内容议程、按平台改写、发布前检查，并输出可直接写入 Notion 的内容库。

A local MCP server for B2B professionals running their personal social media: persona, idea generation, agenda planning, per-platform adaptation, pre-publish lint, and Notion-ready output.

## 设计原则 / Principles

- **不发布，不互动。** 只做"写得更好、查得更细"，发布由你手动或用平台原生定时完成。不做自动点赞、评论、私信。
- **不联网，不持有任何凭证。** 所有逻辑在本地；Notion 由官方 Notion MCP 负责，本项目只生成载荷。
- **你的数据留在你电脑上。** persona 和想法库存在 `~/.content-ops/`，不进仓库（可用环境变量 `CONTENT_OPS_HOME` 改位置）。
- **不编造。** 工作单要求先追问你的真实经历和事实；数据必须带来源和周期。

No auto-posting, no network, no credentials. Your persona and idea log stay in `~/.content-ops/`.

## 安装 / Install

需要 [uv](https://docs.astral.sh/uv/)（`curl -LsSf https://astral.sh/uv/install.sh | sh`）。无需手动装 Python。

### Claude Code

```bash
claude mcp add content-ops -- uvx --from git+https://github.com/Xiaochengzi2048/content-ops-mcp content-ops-mcp
```

### Claude Desktop / 其他 MCP 客户端

```json
{
  "mcpServers": {
    "content-ops": {
      "command": "uvx",
      "args": ["--from", "git+https://github.com/Xiaochengzi2048/content-ops-mcp", "content-ops-mcp"]
    }
  }
}
```

建议同时接入官方 **Notion MCP**，用于存放内容日历和草稿。

## 工作流 / Workflow

| 步骤 | 工具 | 说明 |
|---|---|---|
| 1. 设定 persona | `persona_interview` → `set_persona` | 首次使用，对话式访谈：身份、受众、语气、禁用词、内容支柱、发布频率 |
| 2. 预设议程 | `plan_agenda` | 按支柱比例和平台频率排出未来几周，各平台发布日错开 |
| 3. 存进 Notion | `notion_database_schema`、`notion_pages_from_agenda` | 生成内容库结构和页面载荷，交给 Notion MCP 写入 |
| 4. 出选题 | `idea_brief`、`save_idea` | 基于 persona 和角度公式出选题，也可围绕你随口说的想法发散，自动避开近期已用 |
| 5. 写母稿 | `master_brief` | 先追问你的判断和事实，再按『钩子-发现-所以呢-提问』写 |
| 6. 平台改写 | `platform_guide`、`adapt_brief` | LinkedIn / X / 公众号 / 即刻 / 脉脉 / 知乎，支持中英双语 |
| 7. 发布前检查 | `lint_draft` | 字数、数据来源与周期、夸大承诺、攻击性、传闻、个人禁用词、AI 标识提醒 |
| 8. 存档待审 | `notion_page_for_draft` | 状态『待审』，你确认后手动发布 |

一句话开始：「帮我设定一下 persona」。

## Persona 文件

`~/.content-ops/persona.yaml`，可直接手改：

```yaml
name: ""
role: ""
audience: ""
tone: 专业但像人说话，有观点，不用营销腔
languages: [zh, en]          # 两种以上语言时 LinkedIn 默认双语
blocked_terms: []            # 这些词出现在草稿里会直接 lint 失败
avoid_topics: []
pillars:
  - {name: 数据洞察, weight: 40}
  - {name: 方法教程, weight: 25}
  - {name: 行业观点, weight: 20}
  - {name: 个人成长, weight: 15}
cadence: {linkedin: 3, x: 3, wechat: 0, jike: 0, maimai: 0}
```

## 免责声明 / Disclaimer

`lint_draft` 是启发式规则，不能替代你所在公司的社交媒体与数据使用政策，也不能保证符合各平台规则。平台规则会变，发布前请自行确认。涉及雇主数据、客户信息或付费数据的内容，请先获得公司许可。

Lint is heuristic. It does not replace your employer's policies or the platforms' current rules.

## 开发 / Development

```bash
uv sync
uv run content-ops-mcp          # stdio server
```

MIT License.
