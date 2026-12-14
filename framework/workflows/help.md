## 可选知识检索扩展（MCP + `ashelp` Skill）

本仓库核心工程工具链（`br-plc-toolchain`、`create-fb`）**离线可用、零外部 MCP 硬依赖**。如需让 AI 具备 B&R 官方帮助检索与社区排错能力，可按需配置以下两个社区开源 MCP：

| 扩展名称 | 用途 | GitHub 仓库 | B&R 社区讨论帖 |
| :--- | :--- | :--- | :--- |
| **`as-help-mcp`** | 索引本地 AS4/AS6 Help 文档，提供官方 API、错误码、硬件规格检索 | `https://github.com/br-automation-community/as-help-mcp` | `https://community.br-automation.com/t/automation-studio-help-mcp-server/9725` |
| **`br-community-mcp`** | 通过 Discourse API 检索 B&R 社区论坛帖子与已采纳排错方案（需外网） | `https://github.com/br-automation-community/br-community-mcp` | `https://community.br-automation.com/t/b-r-community-mcp-server-unofficial/9898` |

### 给 AI Agent 的自主配置指引

1. **自主部署参考**：若在新环境中尚未检测到上述 MCP，AI 可直接读取上方仓库地址与 [framework/templates/mcp.example.json](../templates/mcp.example.json)，按当前客户端规则（如 `.agents/mcp_config.json`、`.mcp.json`、`.vscode/mcp.json` 或全局 MCP 配置）协助用户完成配置。
2. **与 `ashelp` Skill 配套启用**：一旦配置好 `as-help-mcp`（或本地 `ashelp` MCP 服务），**请同步启用并遵循项目内的 [.agents/skills/ashelp/SKILL.md](../../.agents/skills/ashelp/SKILL.md)**，按其检索决策树与带引用格式输出答案，避免凭印象编造接口。
3. **Git 隔离边界**：生成的本地 MCP 配置文件（`.mcp.json`、`.agents/mcp_config.json`、`.vscode/mcp.json`）与本地索引目录（`.as-help-index/`）均已加入 `.gitignore`，**严禁提交含本机绝对路径或索引数据的文件进仓库**。
