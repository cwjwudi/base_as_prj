---
name: fb-dev-pipeline
description: 端到端功能块自动化开发流水线：读取填写好的 customer/requirements/fb-spec-*.md，串联 create-fb 编码规范与 br-plc-toolchain 全局工具链，自动完成源码与测试桩生成、L1/L2 自愈编译、L3 ARsim 闭环回归与 Trace、Logger 核查及统一交付报告落盘。
---

# B&R 功能块端到端自动化开发流水线（Spec-to-Report）

> **触发条件**：当用户提供一份已填写的 `fb-spec-*.md`（源自 `framework/templates/fb-spec.md`）并要求开发时启用。
> **配套前置 Skill**：执行前同步遵循 `.agents/skills/create-fb/SKILL.md`（编码与架构规范）与 `.agents/skills/br-plc-toolchain/SKILL.md`（全局 `plc-cli` / `plc-python` 操作规范）。

---

## Stage 0：规格书校验与模式判定

1. 完整读取用户的 `fb-spec-*.md`，核对以下 6 项是否齐备：
   - 所属库/功能块名（纯 ASCII）、分层（Tier 1/2）、语言（C/ST）、目标验收等级（L1/L2/L3）；
   - `VAR_INPUT` / `VAR_OUTPUT` / `Par` 结构体定义；
   - 命令四分类（`C1`）与仲裁优先级（`C6`）；
   - 核心算法/公式/状态机与无扰初始化规则；
   - `StatusID` 错误码与非法输入/参数行为；
   - L3 业务验收用例表与 Trace 要求（若目标为 L3）。
2. **缺失项处理**：若有致命缺失或矛盾，一次性列出问题暂停确认；若齐备且规格书勾选**全自动执行**，按已授权等级推进 Stage 1–4。其余情况遵循 AGENTS.md 的确认流程。
3. 工程识别与选槽遵循 [执行流程](../../../framework/workflows/verification.md)。<AS> 代表选中 .apj 的父目录。

---

## Stage 1：源码与 L3 测试控制包生成

1. **Tier 1 通用库 FB**（`<AS>/Logical/Libraries/<LibName>/`）：
   - 按 `create-fb` 与 `framework/standards/coding-spec.md` 生成 `.lby` / `.fun` / `.typ` / `.var` / `.c`（或 `.st`）与头注释；
   - 严守红线：零 `malloc`/零 Logger、周期由 `RTInfo` 获取、单精度加 `f`、禁 `abs(REAL)` / `index`、数组放结构体末尾并配 `_MINUS_ONE`、**所有 IEC 标识符（含 `_MINUS_ONE` 后缀）严禁超过 32 字符**（避免 AS6 `error 1814`）、严禁接收方自清调用方脉冲命令（`C4`）、`Enable=FALSE` 严格清零。
   - 若依赖官方库（如 `brsystem`），用 `plc-cli lib add -p $apj -t $target --library <Lib> --no-rebuild --execute --json` 引入后，**务必手动检查并补齐 `<AS>/<inspect 返回的 hardware.cpu_sw>` 中的 `<LibraryObject>`**（`lib add` 仅更新 `Logical/Libraries/Package.pkg`）。
   - 同步注册自定义库到 `<AS>/Logical/Libraries/Package.pkg` 与 `<AS>/<inspect 返回的 hardware.cpu_sw>`。
2. **Tier 2 测试控制包**（若目标 ≥ L3，如 `<AS>/Logical/<PkgName>/<TaskName>/`，任务名 ≤ 10 字符）：
   - 建立轻量测试控制包与全局接口结构体（如 `gFltTest`），包含 `CycleCount` 心跳计数器、所有输入/输出镜像及参数结构体；
   - 挂载到 `<AS>/Logical/Package.pkg` 与 `<AS>/<inspect 返回的 hardware.cpu_sw>`（按客户配置的任务类）。

---

## Stage 2　L1 / L2

按 [执行流程](../../../framework/workflows/verification.md) 执行。L1 止于静态检查，L2 及以上才构建。构建或新增警告可定位修复后重试，最多 3 轮，超限暂停。所有等级均执行 Stage 4。

## Stage 3　L3 闭环回归（仅授权 L3）

1. 从 `framework/testing/fb_scenario_template.py` 生成 `tests/test_<fb>.py`，按接口实现适用的禁用清零、参数锁存、命令单写入方、错误与复位检查，覆盖全部业务用例和 Trace 指标。禁止原样运行占位模板。
2. 按执行流程在同一会话选空闲 ARsim、部署、回归、检查 Logger 并按本次 run_id 释放。检查场景、恢复、Trace 及日志，任何必要证据缺失均不得报告通过。1 ms 需求须先核实 CoTraceAgent 已集成。
3. 业务失败可分析根因、修复后返回 Stage 2，最多 2 轮。环境、归属或授权不确定时停止操作并报告。

## Stage 4　交付

按 `framework/templates/fb-delivery-report.md` 写 `delivery/reports/<批次>.md`，关联 `delivery/evidence/<批次>/`。更新 `delivery/tasks/` 和 `todo.md`，说明等级、骨架、修改与未动范围、四项门禁及未执行项。
