# 项目私有环境档案（Project Profile）

> **说明**：本文件存放当前项目的私有工程环境、硬件/任务周期与项目专属约定。框架升级脚本（`framework/scripts/sync-framework.ps1`）仅在目标项目缺失本文件时初始化一份模板，**后续升级永不覆盖本文件**。

---

## 1. 工程与工具链基线

- **Automation Studio**：`6.7.0.187`（WorkingVersion `6.5`）
- **Automation Runtime**：`6.7.8`
- **编译器 / PVI**：`GCC 11.3.0` / `PVI6`
- **默认配置 / CPU**：`Config1` / `PC (PC_any)`
- **AS 工程根目录**：`base_prj/`
  - 入口工程：`base_prj/base_prj.apj`
  - 工具链配置：`base_prj/br-auto-dev.json`
  - 任务调度：`base_prj/Physical/Config1/PC/Cpu.sw`

## 2. 任务类周期配置

| 任务类 | 当前配置周期 | 用途说明 |
| :--- | :---: | :--- |
| `Cyclic#1` | `100 ms` | 默认演示/测试任务（如 `ScaleTest`）；具体算法统一通过 `RTInfo` 动态读取周期 |
| `Cyclic#2` ~ `Cyclic#8` | 默认 | 按项目需要配置 |

## 3. 项目专属约束（可选补充）

- 无额外项目私有红线（完全遵循 `AGENTS.md` 与 `framework/standards/coding-spec.md`）。
