# 三层架构与项目接入

每个客户项目可以独立保存、评审与交付。客户提供资料和 AS 工程，框架负责组织开发和验收，全局工具链负责执行。多个项目共享电脑上当前安装的工具链。

```mermaid
flowchart TB
  subgraph customer["上层 · 客户项目"]
    direction LR
    intent["工程师指令<br/>自然语言或规格书"]
    req["customer/<br/>项目说明 · 需求 · 规范<br/>接口表 · 图纸 · 手册"]
    profile["customer/config/<br/>工程档案 · 警告基线"]
    plc["客户 AS 工程<br/>.apj · Logical · Physical"]
    cfg["工程内 br-auto-dev.json<br/>配置 · 目标 · 权限"]
  end
  subgraph middle["中间层 · p000_base_as_prj"]
    entry["AGENTS.md<br/>范围、授权和验收等级"]
    decide{"需求和工程是否明确"}
    rules["framework/<br/>standards · templates<br/>workflows · testing · scripts"]
    dev[".agents/skills/<br/>create-fb · fb-dev-pipeline · ashelp"]
    verify["L1 静态 → L2 构建 → L3 仿真<br/>L4 单独审批"]
    api["工具链技能入口<br/>plc-cli · plc-python"]
    entry --> decide
    decide -->|明确| dev
    rules --> dev
    dev --> verify --> api
  end
  subgraph lower["下层 · 全局 br_device_autodev"]
    public["公开 CLI 和 SDK<br/>目标策略 · 并发控制 · 审计"]
    inspect["Inspect / Validate<br/>Build / RUC"]
    sim["ARsim<br/>分配与释放"]
    data["PviClient / ScenarioRunner<br/>Trace · CoTrace · Logger"]
    public --> inspect & sim & data
  end
  subgraph output["客户仓库 · 交付区"]
    tests["tests/<br/>可复用回归脚本"]
    proof["delivery/evidence/<br/>原始证据"]
    report["delivery/reports/<br/>验收结论"]
    tasks["delivery/tasks/ · todo.md<br/>进度与追溯"]
    proof --> report --> tasks
  end
  intent --> entry
  req --> entry
  profile --> decide
  plc -->|工程识别| decide
  decide -->|冲突或多工程| intent
  dev -->|源码| plc
  dev --> tests
  tests --> api
  cfg --> public
  api --> public
  inspect --> proof
  sim --> proof
  data --> proof
  style customer fill:#eef8f1,stroke:#36875a,color:#153b28
  style middle fill:#edf4ff,stroke:#3767ab,color:#153561
  style lower fill:#fff5e6,stroke:#b5731c,color:#5c390b
  style output fill:#f5f0ff,stroke:#8155ab,color:#46265f
```

## 一台电脑配置一次

使用 [br_device_autodev](https://github.com/cwjwudi/br_device_autodev) 的完整安装，按上游说明准备匹配的 AS、PVI 和 Python 虚拟环境。PATH 中须有指向同一工具仓库的 `plc-cli` 和 `plc-python`。仅安装虚拟环境时，可按以下方法在 **PowerShell 当前会话** 配置入口（把第一行改为实际工具目录）。

```powershell
$tools = 'C:\ws\br_device_autodev'
$env:PATH = "$tools;$env:PATH"
$env:PYTHONPATH = "$tools\src;$env:PYTHONPATH"
Set-Alias -Name plc-python -Value "$tools\.venv\Scripts\python.exe" -Scope Global
```

已有全局命令时无需重复设置。跨终端请由工具链维护者统一部署全局入口。回到客户仓库根目录做检查。

```powershell
Get-Command plc-cli, plc-python
plc-python -B framework/scripts/toolchain_skill.py
plc-python -B framework/scripts/project_context.py
```

本框架不指定工具版本，也不在打开客户工程时自动拉取代码。升级全局工具后，下一次调用直接使用该安装的代码与技能原文。版本仅记录在交付报告中。上游 `install-skill --force` 会重建技能目录，已有框架入口时无需执行。可选的 [帮助检索](workflows/help.md) 独立配置。

## 接入已有工程或升级多个项目

在母版根目录运行下列命令，目标是已存在的客户仓库目录，可以直接包含 .apj，也可以在子目录内。先预览，再核对变更清单。请勿把工具仓库作为目标。

```powershell
$clients = @('C:\ws\machine_a', 'C:\ws\machine_b')
.\framework\scripts\sync-framework.ps1 -Targets $clients -DryRun
.\framework\scripts\sync-framework.ps1 -Targets $clients
```

| 范围 | 同步行为 |
| --- | --- |
| `framework/`、`AGENTS.md`、`CLAUDE.md`、三个框架技能 | 按同名文件新增或更新。保留额外文件。需要保留自有 AGENTS.md 时传 `-IncludeAgentsMd:$false`，自行合并入口 |
| 工具链技能 | 缺少时初始化定位入口。已有安装由工具链维护，框架不覆盖 |
| 根 README、`.gitignore`、customer 说明、项目档案、基线、交付索引 | 仅补缺。优先沿用目标本地旧档案和基线，禁止传播母版的客户资料 |
| AS 工程、客户需求、测试、证据、看板及额外技能 | 不覆盖、不清理，不复制母版示例。首次创建缺少的目录并为空目录补 `.gitkeep` |

**旧项目迁移**。原 `docs/specs/` 对应 `customer/requirements/`，`docs/tasks/`、`docs/evidence/` 对应 `delivery/tasks/`、`delivery/evidence/`。同步不会移动旧客户文件。迁移时保留原始数据、核对链接与项目档案。旧 `docs/spec/project-profile.md` 和 `warning-baseline.md` 仅在新路径不存在时从该客户仓库复制。

**从母版新建**。母版保留 DemoScale 供演练。要从空白工程开始，可将框架接入空的客户仓库后放入自己的 AS 工程。若沿用母版工程，移除演示库和任务时须一起更新 Logical 下两处 Package.pkg 以及实际 Cpu.sw 的注册，然后执行 L1。切换工程后重新核实客户档案与基线。

## 离线自检

在项目根目录运行 `plc-python -B framework/testing/test_framework.py`。测试使用临时目录，不连接 PLC，不修改客户工程。

[开发与验收](workflows/verification.md) · [编码规范](standards/coding-spec.md) · [命令与状态设计](standards/plc-command-status-design-guide.md) · [用户入口](../README.md)
