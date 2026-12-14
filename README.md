# `p000_base_as_prj` —— B&R AS6 通用 AI 开发底座与 DEMO 样板工程

本仓库为 **B&R Automation Studio 6（AS 6.7.0.187 / AR 6.7.8 / GCC 11.3.0 / PVI6）** 通用 AI 工程开发底座，集成：
- 统一 AI 治理入口（`AGENTS.md` + `CLAUDE.md`）与唯一 Skills 目录（`.agents/skills/`）；
- 可独立演进、跨项目复用的通用编码与架构规范（`docs/spec/`）；
- 标准协作单据模板（`docs/templates/`）与任务/证据闭环（`docs/tasks/`、`docs/evidence/`）；
- 内置最小通用垂直切片 DEMO（`DemoLib/DemoScale` + `DemoTest/ScaleTest` + `tests/test_demo_scale.py`），开箱即可演练 **L1 静态体检 → L2 编译打包 → L3 ARsim 自动化回归与 Trace** 全闭环。

---

## 仓库目录总览

```text
p000_base_as_prj/
├── AGENTS.md                        # AI 唯一执行入口（≤150 行）
├── CLAUDE.md                        # 薄指针（@AGENTS.md）
├── README.md                        # 本说明 + 5 分钟跑通 DEMO + 新项目初始化清单
├── todo.md                          # 全局交付与验收索引（按日期倒序）
├── .agents/skills/                  # 唯一 Skills 事实源（fb-dev-pipeline / br-plc-toolchain / create-fb / ashelp）
├── base_prj/                        # B&R AS6 工程（纯 ASCII 路径）
│   ├── br-auto-dev.json             # 工具链目标、IP 与安全策略唯一事实源
│   ├── Logical/Libraries/DemoLib/   # [DEMO] 通用 ANSI-C 库（DemoScale：线性缩放与限幅）
│   ├── Logical/DemoTest/            # [DEMO] L3 测试控制包（ScaleTest，挂载 Cyclic#1）
│   └── Physical/Config1/PC/Cpu.sw   # 任务调度入口
├── tests/                           # 可重复执行的 PviClient / ScenarioRunner 自动化回归脚本
│   ├── templates/                   # 标准 ScenarioRunner 回归模板（fb_scenario_template.py）
│   └── test_demo_scale.py
└── docs/
    ├── spec/                        # 编码与架构规范唯一正文（后续升级均在此演进）
    │   ├── plc-command-status-design-guide.md
    │   ├── coding-spec.md
    │   └── warning-baseline.md
    ├── specs/                       # 已填写的功能块需求规格书（示例：fb-spec-multi-filter.md）
    ├── templates/                   # 标准协作单据模板（fb-spec / fb-delivery-report / task-brief / task-card / decision-gate）
    ├── tasks/                       # 任务看板单（NNN-🚧/✅-主题.md）
    └── evidence/                    # 只读实测构建与仿真证据归档（l2-demo/、l3-demo/）
```

---

## 5 分钟跑通 DEMO 闭环（L1 → L2 → L3）

### 标准功能块自动化开发流程（Spec-to-Report）
1. 复制 `docs/templates/fb-spec.md` 到 `docs/specs/fb-spec-<模块名>.md`，填好接口、算法、错误码与业务验收用例（参考已填好的多模式滤波器示例 `docs/specs/fb-spec-multi-filter.md`）。
2. 直接发送给 AI（例如：“按 `docs/specs/fb-spec-multi-filter.md` 全自动执行开发”）。
3. AI 按 `.agents/skills/fb-dev-pipeline/SKILL.md` 自动完成：源码与测试桩生成 → L1 `inspect` → L2 `build --ruc` 自愈 → L3 ARsim 部署、`ScenarioRunner` 回归、Trace 与 Logger 核查 → 释放 ARsim → 输出统一报告 `docs/evidence/<fb>-YYYY-MM-DD/report.md`。

### 前置依赖：`br-plc-toolchain`（对齐 `0.21.x`）
- **工具链仓库地址**：`https://github.com/cwjwudi/br_device_autodev`
- 若新环境尚未安装工具链，请先克隆并按其 README 完成全局安装，确保全局命令 `plc-cli` 与 `plc-python` 可在 `PATH` 中直接调用（支持纯 Python 全局排队构建、`5~20 ms` 零改动 PVI Trace、官方 `CoTrace` 1 ms 硬实时采集与 `ScenarioRunner` 自动化回归）。

```powershell
# 1. L1 静态 XML 与引用完整性体检
plc-cli inspect -p base_prj --json

# 2. L2 工程校验 + 编译 + RUC 打包
plc-cli validate -p base_prj -t arsim --json
plc-cli build -p base_prj -t arsim --ruc --json

# 3. L3 启动隔离槽位 ARsim（避免与 127.0.0.1 冲突）并运行 PviClient 自动化回归
plc-cli arsim provision -p base_prj -t arsim_slot2 --readiness run --execute --json
plc-python tests\test_demo_scale.py arsim_slot2

# 4. 检查 Logger 并停止释放 ARsim
plc-cli logger read -p base_prj -t arsim_slot2 --mode aggregate --min-severity warning --json
plc-cli arsim stop -p base_prj -t arsim_slot2 --execute --json
```

---

## 3 步清空 DEMO 开启新项目

从本模板派生新业务项目时，按以下 3 步即可回到 0 任务纯净底座：

1. **移除 DEMO 源码与注册**：
   - 删除 `base_prj/Logical/Libraries/DemoLib/` 与 `base_prj/Logical/DemoTest/`；
   - 从 `base_prj/Logical/Package.pkg` 移除 `DemoTest`，从 `base_prj/Logical/Libraries/Package.pkg` 移除 `DemoLib`；
   - 将 `base_prj/Physical/Config1/PC/Cpu.sw` 中的 `ScaleTest` 与 `DemoLib` 移除；
   - 执行 `plc-cli inspect -p base_prj --json` 确认 `integrity.ok == true`。
2. **清理 DEMO 测试与示例记录**：
   - 删除 `tests/test_demo_scale.py`、`docs/tasks/001-*`、`002-*`、`docs/evidence/l2-demo/`、`docs/evidence/l3-demo/`；
   - 清空 `todo.md` 表格数据行。
3. **定制项目信息**：
   - 按新项目名称更新 `README.md` 与 `docs/spec/warning-baseline.md`；
   - 保留 `AGENTS.md`、`docs/spec/coding-spec.md`、`docs/spec/plc-command-status-design-guide.md`、`docs/templates/` 与 `.agents/skills/`。

---

## 规范维护与下游同步约定

- 编码与架构规范的**唯一事实源**为 `docs/spec/`（其中 `coding-spec.md` 采用稳定编号与版本号演进）；
- 项目私有环境信息（AS/AR 版本、CPU、任务周期、工程路径）独立存放于 `docs/spec/project-profile.md`，与通用 `AGENTS.md` 解耦；
- 升级多个下游业务项目时，直接运行底座内置白名单同步脚本（自动覆盖通用 Skills/规范/模板与 `AGENTS.md`，清理已废弃文件，**永不覆盖** `base_prj/`、`br-auto-dev.json`、`warning-baseline.md`、`project-profile.md` 及业务任务/测试）：
  ```powershell
  # 先预览差异
  .\scripts\sync-framework.ps1 -Targets "C:\ws\p007_beizisuo_tension","C:\ws\p008_other" -DryRun
  # 确认无误后执行同步
  .\scripts\sync-framework.ps1 -Targets "C:\ws\p007_beizisuo_tension","C:\ws\p008_other"
  ```

---

## 可选知识检索扩展（MCP + `ashelp` Skill）

本仓库核心工程工具链（`br-plc-toolchain`、`create-fb`）**离线可用、零外部 MCP 硬依赖**。如需让 AI 具备 B&R 官方帮助检索与社区排错能力，可按需配置以下两个社区开源 MCP：

| 扩展名称 | 用途 | GitHub 仓库 | B&R 社区讨论帖 |
| :--- | :--- | :--- | :--- |
| **`as-help-mcp`** | 索引本地 AS4/AS6 Help 文档，提供官方 API、错误码、硬件规格检索 | `https://github.com/br-automation-community/as-help-mcp` | `https://community.br-automation.com/t/automation-studio-help-mcp-server/9725` |
| **`br-community-mcp`** | 通过 Discourse API 检索 B&R 社区论坛帖子与已采纳排错方案（需外网） | `https://github.com/br-automation-community/br-community-mcp` | `https://community.br-automation.com/t/b-r-community-mcp-server-unofficial/9898` |

### 给 AI Agent 的自主配置指引

1. **自主部署参考**：若在新环境中尚未检测到上述 MCP，AI 可直接读取上方仓库地址与 [docs/templates/mcp.example.json](docs/templates/mcp.example.json)，按当前客户端规则（如 `.agents/mcp_config.json`、`.mcp.json`、`.vscode/mcp.json` 或全局 MCP 配置）协助用户完成配置。
2. **与 `ashelp` Skill 配套启用**：一旦配置好 `as-help-mcp`（或本地 `ashelp` MCP 服务），**请同步启用并遵循项目内的 [.agents/skills/ashelp/SKILL.md](.agents/skills/ashelp/SKILL.md)**，按其检索决策树与带引用格式输出答案，避免凭印象编造接口。
3. **Git 隔离边界**：生成的本地 MCP 配置文件（`.mcp.json`、`.agents/mcp_config.json`、`.vscode/mcp.json`）与本地索引目录（`.as-help-index/`）均已加入 `.gitignore`，**严禁提交含本机绝对路径或索引数据的文件进仓库**。
