# `ashelp` —— B&R Automation Studio Help 检索 Skill

把贝加莱 *Automation Studio Help* 作为 AI 写代码与技术问答时的权威外脑，确保函数签名、常量、错误码与硬件规格均有原文出处。

> Skill 主体见 [SKILL.md](SKILL.md)；示例对话见 `examples/` 目录。

## 目录结构

```text
.agents/skills/ashelp/
├── SKILL.md          # AI 执行规范与检索决策树
├── README.md         # 本说明
└── examples/
    ├── 01-acopos.md  # 示例对话：写 ACOPOS 代码
    ├── 02-mapp.md    # 示例对话：mapp Motion 配置问答
    └── 03-hardware.md# 示例对话：硬件选型与背板/端子核对
```

## 配套 MCP 说明

- 若在当前环境配置了开源 [`as-help-mcp`](https://github.com/br-automation-community/as-help-mcp) 或本地 `ashelp` MCP 服务，请同步启用本 Skill 规范检索与引用格式。
- MCP 配置模板与详细项目地址见仓库根目录 [README.md](../../../README.md) 与 [framework/templates/mcp.example.json](../../../framework/templates/mcp.example.json)。
