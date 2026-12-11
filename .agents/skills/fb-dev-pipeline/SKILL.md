---
name: fb-dev-pipeline
description: 端到端功能块自动化开发流水线：读取填写好的 docs/specs/fb-spec-*.md，串联 create-fb 编码规范与 br-plc-toolchain 全局工具链，自动完成源码与测试桩生成、L1/L2 自愈编译、L3 ARsim 闭环回归与 Trace、Logger 核查及统一交付报告落盘。
---

# B&R 功能块端到端自动化开发流水线（Spec-to-Report）

> **触发条件**：当用户提供一份已填写的 `fb-spec-*.md`（源自 `docs/templates/fb-spec.md`）并要求开发时启用。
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
2. **缺失项处理**：若有致命缺失或矛盾，一次性列出问题暂停确认；若齐备且规格书勾选**全自动执行**，直接推进 Stage 1–6，不再中途打断。

---

## Stage 1：源码与 L3 测试控制包生成

1. **Tier 1 通用库 FB**（`base_prj/Logical/Libraries/<LibName>/`）：
   - 按 `create-fb` 与 `docs/spec/coding-spec.md` 生成 `.lby` / `.fun` / `.typ` / `.var` / `.c`（或 `.st`）与头注释；
   - 严守红线：零 `malloc`/零 Logger、周期由 `RTInfo` 获取、单精度加 `f`、禁 `abs(REAL)` / `index`、数组放结构体末尾并配 `_MINUS_ONE`、严禁接收方自清调用方脉冲命令（`C4`）、`Enable=FALSE` 严格清零。
   - 同步注册到 `base_prj/Logical/Libraries/Package.pkg` 与 `base_prj/Physical/Config1/PC/Cpu.sw`。
2. **Tier 2 测试控制包**（若目标 ≥ L3，如 `base_prj/Logical/<PkgName>/<TaskName>/`，任务名 ≤ 10 字符）：
   - 建立轻量测试控制包与全局接口结构体（如 `gFltTest`），包含 `CycleCount` 心跳计数器、所有输入/输出镜像及参数结构体；
   - 挂载到 `base_prj/Logical/Package.pkg` 与 `base_prj/Physical/Config1/PC/Cpu.sw`（`Cyclic#1`）。

---

## Stage 2：L1 静态体检 + L2 构建打包（自愈闭环）

1. 执行 L1 XML/引用完整性体检：
   ```powershell
   plc-cli inspect -p base_prj --json
   ```
   要求 `integrity.ok == true` 且 `error_count == 0`。
2. 执行 L2 环境校验与全量构建 + RUC 打包：
   ```powershell
   plc-cli validate -p base_prj -t arsim --json
   plc-cli build -p base_prj -t arsim --ruc --json
   ```
3. **自愈门禁**：
   - 必须达到 **`0 error`** 且 **新增/修改文件 `0 warning`**，全仓警告数不得高于 `docs/spec/warning-baseline.md`。
   - 若构建失败或出现新增警告，自动定位并修复后重跑 Stage 2（最多连续自愈 3 轮；超限则暂停并汇报错误详情）。
4. 将构建摘要归档至 `docs/evidence/<fb>-YYYY-MM-DD/build-summary.md`。

---

## Stage 3：L3 自动化回归脚本生成与 ARsim 闭环实测（若目标 == L3）

1. 基于 `tests/templates/fb_scenario_template.py` 生成 `tests/test_<fb_name>.py`：
   - **必含通用规范用例**：`Enable=FALSE` 输出清零、`Update` 沿锁存与不自清调用方输入（`C3`/`C4`）、`Error` 锁存与 `Reset` 沿清除（`C4`）、静默改参数未触发 `Update` 不生效；
   - **必含规格书全部业务用例**（`TC_B01..N`）与 Trace 指标校验。
2. **ARsim 隔离部署**：
   - 先核查槽位：`plc-cli arsim occupancy --json`（如受策略限制则辅以 `plc-cli arsim list --json`），默认使用 `arsim_slot2`（`127.0.0.2`），严禁抢占他人已占用 IP；
   - 部署并等待进入 RUN：
     ```powershell
     plc-cli arsim provision -p base_prj -t arsim_slot2 --readiness run --execute --json
     ```
3. **执行回归、Trace 与 Logger 采集**：
   - 运行回归脚本：
     ```powershell
     plc-python tests/test_<fb_name>.py arsim_slot2
     ```
   - 若规格书要求 1 ms 硬实时采集且已集成 `CoTraceAgent`，改用 `plc-cli cotrace run ... --execute --json` 或 `CoTraceClient`。
   - 抓取 Logger 快照：
     ```powershell
     plc-cli logger read -p base_prj -t arsim_slot2 --mode aggregate --min-severity warning --json
     ```
     保存至 `docs/evidence/<fb>-YYYY-MM-DD/logger_snapshot.json`。
4. **失败自愈与强制释放**：
   - 若业务用例失败，分析 Trace 与变量读值，修复源码/测试逻辑并回到 Stage 2 重建重测（最多 2 轮）；
   - **无论成功或失败，结束前必须释放 ARsim**：
     ```powershell
     plc-cli arsim stop -p base_prj -t arsim_slot2 --execute --json
     ```

---

## Stage 4：交付报告落盘与看板收口

1. 按 `docs/templates/fb-delivery-report.md` 生成统一验收报告：`docs/evidence/<fb>-YYYY-MM-DD/report.md`（严格区分静态推演与运行实测，未执行项如实写“未执行”）。
2. 新建/更新任务看板 `docs/tasks/NNN-✅-<主题>.md`，并在 `todo.md` 顶部追加一行摘要。
3. 向用户返回简洁交付摘要：验收等级与骨架、交付报告链接、修改清单、4 条门禁核对表。
