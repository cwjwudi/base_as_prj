---
name: ashelp
version: 1.0.0
description: |
  贝加莱 Automation Studio 帮助 / 用户文档检索与 RAG 问答助手。
  当用户在写工业控制（IEC 61131 ST/C/C++、mapp、ACOPOS、X20、PowerLink、
  POWERLINK、OPC UA、Reaction、Recipe、SafeDESIGNER 等）相关代码或配置，
  或对 B&R 产品 / 软件接口提问时，**主动**调用本 Skill 拉原文佐证。
metadata:
  type: skill
triggers:
  - 用户提到 ACOPOS / mapp Motion / mapp View / mapp Cockpit / Automation Studio
  - 用户提到 X20 / X90 / Power Panel / Compact-S / B&R PLC
  - 用户提到 PowerLink / openSAFETY / POWERLINK / OPC UA Server
  - 用户写 ST / C / C++ / Ansi C 代码并涉及 brsystem / brsystem.h / arconfig.h
  - 用户引用 Function Block 名（如 `MC_BR_TorqueCtrl`、`MTBasicsAxis_typ`）
  - 用户问诊断码 / 错误号 / 报警号 / 状态号 / 事件 ID 或参数 ID 的含义
    （十进制任意位数、可为负，或 0x/16# 十六进制：如 9207、32014、-1058003145、0xC0F02737；
    负数与十六进制是同一 32 位值的两种写法，检索时可互换）
preferred_tools:
  - ashelp-cli
  - mcp:as-help-mcp
  - mcp:mcode-mcp
fallback_http: http://127.0.0.1:8080/api/v2
output_format:
  cite_with_url: true
  url_pattern: http://127.0.0.1:8080/page/{page_id}.html#{anchor}
---

# AS Help Skill

> 这份 Skill 让 AI Agent（Antigravity / Claude Code / Codex / Cursor）在写贝加莱（B&R）相关代码时，
> 优先去查本机已索引的官方 *Automation Studio Help*，然后用**带引用**的方式回答；避免凭印象编造 SDK 接口。
>
> **MCP 配套说明**：若你已在当前环境配置了开源 [`as-help-mcp`](https://github.com/br-automation-community/as-help-mcp) 或本地 `ashelp` MCP 服务，请同步启用并遵循本 Skill 的检索顺序、引用格式与防错 checklist。

---

## 0. 启动前置（一次性）

- **开源方案（推荐新环境）**：参考根目录 `README.md` 与 `framework/templates/mcp.example.json` 配置 `as-help-mcp`。
- **本地 CLI / HTTP 服务（若已安装）**：

```bash
ashelp-cli status            # 检查 services / index / 配置
ashelp-cli reindex --all     # 第一次或源数据变更后跑
```

---

## 1. 调用顺序（Decision Tree）

```mermaid
flowchart TD
    A[用户说话/写代码] --> B{涉及 B&R / AS Help?}
    B -- 否 --> Z[正常回答，不触发 Skill]
    B -- 是 --> C{用户在「问」还是「写」?}
    C -- 写代码 --> D[search_help limit=3，找参考接口/常量]
    C -- 提问 --> E[answer_with_citations]
    D --> F{命中 page_id?}
    F -- 是 --> G[get_help_page format=md 取正文，引用 1-2 段后给代码]
    F -- 否 --> H[降级到 answer_with_citations]
    E --> I[把 answer 输出给用户，并把 citations 转成可点链接]
```

### 1.1 写代码场景

1. 先 `search_help(query="<关键词>", limit=3, source="all")`：
   - 关键词 = 用户句子里的产品 / 模块 / 函数名（去掉用户的猜测词）；
   - 命中后选 score 最高的 1-2 个 page。
2. 对命中页用 `get_help_page(page_id=..., format="md")` 拿正文：
   - 在 Markdown 里挑标题 + 相关签名段落；
   - **不要**把整页贴回去，挑 30-80 行重点。
3. 写代码时把签名 / 常量原样照抄；在注释里写一行「来源: <title> — <url>」。

### 1.2 提问场景

1. 直接用 `answer_with_citations(question="<完整问题>", k=8)`（若使用 `as-help-mcp` 则调用其检索工具并综合整理）：
   - `include_user_docs=true`（默认）让用户笔记也能命中；
   - `source="official"` 只在用户明确说「只看官方」时使用。
2. 把 `answer` 当作自己的草稿，不要照搬：
   - 把内容用自己的话压缩到 3-6 句；
   - 在结尾用编号引用展示 citations（见下文输出格式）。

### 1.3 不触发 Skill 的场景

- 与 B&R / 工业控制完全无关的话题（前端 React / 通用算法 / 闲聊）。
- 用户已经贴出了完整 SDK 文档片段并明确告诉你「就按这个写」。

---

## 2. 调用方式

### 2.1 优先：MCP（推荐，stdio）

如果客户端已配置 `as-help-mcp` 或 `ashelp` MCP 工具，优先直接调用对应 MCP 工具：

| 工具 | 何时用 | 关键参数 |
|------|--------|----------|
| `search_help` | 找候选 page | `query`, `limit≤10`, `source` |
| `get_help_page` | 看正文 | `page_id`, `format=md\|plain\|html` |
| `answer_with_citations` | RAG 综合回答 | `question`, `k`, `include_user_docs`, `page_ids?`, `section_id?`, `template_id?` |
| `hardware_module_info` | 硬件选型/换型：查某型号几路、配什么背板/端子、订货号 | `module_type`（如 `X20DI9372`）, `limit?` |
| `hardware_modules_list` | 把候选扩到一整类模块（如 X20 数字输入全列表） | `section_id`, `path_contains?`, `max_depth?`, `limit?` |

当用户说「总结这一节 / 总结当前章节」时，优先把当前章节节点传为 `section_id`；当用户说「总结这些搜索结果 / 对这几条结果提问」时，优先传 `page_ids`。常用模板：`summarize_results`、`detail_walkthrough`、`advantage_analysis`、`risk_analysis`、`step_by_step`、`explain_like_novice`。

硬件两工具返回**结构化字段**（`channels{di,do,ai,ao}`、`bus_module_types`、`terminal_block_types`、`order_number`）并带 `page_id/url` 溯源；解析不到的字段在 `spec.unparsed_fields` 显式列出——**不要替它猜值**，给用户引用链接让其自查。示例见 `examples/03-hardware.md`。

### 2.2 降级 1：CLI（任何 shell 都能跑）

```bash
ashelp-cli search "ACOPOS P3 4kW" --limit 3 --source all
ashelp-cli page <page_id> --format md
ashelp-cli answer "如何配置 mapp Motion 的 PWM 频率？" --cite
ashelp-cli hardware info X20DI9372
ashelp-cli hardware list --section <硬件章节id> --max-depth 3
```

> CLI 默认 JSON 输出，可直接 `jq` 处理；加 `--pretty` 仅人类阅读使用。

### 2.3 降级 2：HTTP API v2

```bash
curl http://127.0.0.1:8080/api/v2/search?q=ACOPOS+P3&limit=3
curl http://127.0.0.1:8080/api/v2/page/acopos?format=md
curl -X POST http://127.0.0.1:8080/api/v2/answer \
     -H 'content-type: application/json' \
     -d '{"question":"...","k":8,"stream":false,"section_id":"motion","template_id":"summarize_results"}'
```

---

## 3. 输出格式

### 3.1 引用块

每条 citation 走以下格式（**所有**回答都要带）：

```
[^n] <title>
       <breadcrumb>
       <url>
```

### 3.2 写代码场景模板

````markdown
> 参考 [^1]：

```st
PROGRAM _CYCLIC
    fbTorque(Axis := gAxis, Enable := TRUE, Torque := 12.5);
END_PROGRAM
```

[^1] MC_BR_TorqueCtrl — Automation software > Motion control > Function blocks
     http://127.0.0.1:8080/page/mc_br_torquectrl.html#input-parameters
````

### 3.3 提问场景模板

````markdown
> 简答：3-6 句话压缩 answer，**不要原文照搬**。

> **关键点**
> - 关键步骤 1
> - 关键步骤 2

> 参考：
[^1] <title>
     <breadcrumb>
     <url>
````

---

## 4. mappView 项目结构防错

参考 mappView 项目时，先按 AS 的真实结构定位对象，不要只按文件名猜：

- `*.apj` 只声明工程级 AS / Technology Package 版本；mappView 设计对象在 `Logical/mappView`，运行目标的部署、绑定和事件绑定在 `Physical/<配置>/<CPU>/mappView`。
- `Package.pkg` 是 AS 对象成员清单。新增、删除、重命名 page/content/layout/dialog/binding/程序文件时，必须同步更新相邻 `Package.pkg`，保留 XML namespace、BOM 与 AS 生成的属性风格。
- `*.vis` 是可视化入口，里面列出 `Page refId`、`BindingsSet refId`、`EventBindingsSet refId`、`Dialog refId`、`VariablesSet refId`、主题和配置。新增页面不是只放一个 `.page` 文件，还要检查 `.vis`、Pages `Package.pkg`、导航 `.nav`、binding/eventbinding 是否引用。
- `*.page` 通过 `baseContentRefId` 挂载 `*.content`；`*.binding` / `*.eventbinding` 通过 `contentRefId` + `widgetRefId` 精确指向 content 内 widget。改 widget id、content id 或 page id 前，先全局搜索对应引用。
- `*.binding` 的 OPC UA 路径常形如 `::Table:myTable.Message`，前半段通常对应 `Cpu.sw` 里的 task / program。改 PLC 变量时同步检查 `Variables.var`、`Types.typ`、`Cpu.sw` 和所有 binding。
- `Cpu.sw` 使用点分 Source，如 `Sources.Table.prg`；Task `Name` 可能被截断或不等于目录名，不要用 task 名反推路径。
- 多个 Physical 配置可能共享或引用同一个可视化文件。看到 `Reference="true"` 的对象时，先追踪源文件，不要复制一份同名文件造成配置漂移。
- ARsim、T30、T50、Empty 配置的任务、bindings、vis 文件并不相同。回答或改代码前先确认用户当前目标配置。

## 5. 限速与失败处理

| 错误 | 含义 | 怎么办 |
|------|------|--------|
| `rate_limited` | 同 IP 在 60s 内打了过多 `answer_with_citations`（默认 12/min） | 提示用户稍候、改用 `search_help` 自查 |
| `service_unavailable` (`qa_chat_missing`) | 用户没配 RAG chat 模型 | 提示检查本地 RAG 模型配置 |
| `service_unavailable` (`markdownify_missing`) | `format=md` 但缺 markdownify | 改用 `format=plain` |
| `not_found` | `page_id` 不存在 | 重新 `search_help` 取候选 |
| `bad_request` | 参数非法 | 参考本 Skill 的参数说明 |

---

## 6. 自检 checklist（每次回答前过一遍）

- [ ] 我**没有**编造 SDK 接口签名 / 常量值；所有签名都来自 Help 原文
- [ ] 引用至少 1 条 citation，且带可点 URL
- [ ] 不重复贴整页正文，控制在 30-80 行内
- [ ] 用户问的是 B&R 才触发 Skill；闲聊不触发
- [ ] 触发综合问答后，把回答压缩成自己的话再交付
