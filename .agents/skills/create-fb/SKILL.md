---
name: create-fb
description: 按本项目《PLC 命令、参数与状态设计规范》（framework/standards/plc-command-status-design-guide.md）与《通用编码与架构规范》（framework/standards/coding-spec.md）设计并生成 B&R AS6 功能块与控制包（Tier 1 通用库 FB 与 Tier 2 控制包任务）。新建、改造或审查 B&R 功能块时必须使用。
---

# B&R 功能块开发规范（以 `framework/standards/` 为唯一事实源）

> **最高准则**：命令分类、参数锁存、状态互斥、优先级仲裁及跨周期握手一律以 `framework/standards/plc-command-status-design-guide.md` 与 `framework/standards/coding-spec.md` 为准；历史 V4.15 的“Mode 2 接收方自清脉冲 / Mode 3 过程保持”已废止。
> 代码骨架参考见 [references/templates.md](references/templates.md)（仅复用 B&R 文件头/宏/RTInfo/FUB 调用结构，命令交互严格按本文与 `framework/standards/` 执行）。

## 1. 编码前先定契约（Design First）

写 `.c` / `.st` / `.fun` 前，先输出以下 5 项设计摘要：
1. **分层与标识**：明确属于 **Tier 1（通用算法/工艺库 FB，如 `<AS>/Logical/Libraries/<LibName>/`，遵循 `<LibName>*Type` + 32 位 `StatusID`）** 还是 **Tier 2（业务控制包任务，任务名 ≤ 10 字符，依赖官方库清单，指定 `Cyclic` 任务类）**。
2. **命令分类表（强制四选一，`C1`）**：每个命令必须标明 `Execute` / `Enable` / `Enable-Execute` / `Level-Command` 及对应参数分类（Execute 沿锁存 / Enable 实时读 / 配置仅 IDLE 采纳 / 安全实时读）。
3. **跨周期握手判定（`H1–H6`）**：若存在跨任务调用且为“异步周期 + Execute + 需结果反馈”，明确使用 `ST_CmdInterface` + 四阶段电平握手（`FB_Commander` / `FB_Executor`），注明单一写入方。
4. **状态机与仲裁优先级（`C6` / `N4`）**：显式列出仲裁优先级（`Reset > Stop > 业务动作`）；正常步 `0..899`（按 10/100 递增），错误步 `>= 900`（`STEP_ERROR_HANDLE = 900` 起）。
5. **IO 与外部依赖边界**：前段读入、后段写出，核心算法与状态机不直接读写物理 IO。

---

## 2. 命令、状态与跨周期握手要点（对应 `coding-spec.md` `C/H` 系列）

### 2.1 单 FB 内部规则（`C1–C8`）
- **Execute 型**：
  - 使用 `R_TRIG` 检测上升沿后立即锁存命令标志位与 Execute 参数副本，**不直接用 `R_TRIG.Q` 驱动状态跳转**（`C2`/`C3`）。
  - `Busy` / `Done` / `Error` 严格互斥（IDLE 时全 FALSE）；**`Done` 保持 TRUE 直到对应命令输入回落为 FALSE**；`Error` 保持 TRUE 直到 `Reset` 上升沿。**严禁接收方私自清零调用方的命令输入**（`C4`）。
  - 执行中收到新 Execute 命令按显式优先级仲裁（`Reset > Stop > 动作`）（`C6`）。
- **Enable 型与 Level-Command 型（`C5`）**：
  - 电平驱动，参数每周期实时读取；拥有独立 `Active` 输出，不占用 `Busy`/`Done`，与 Execute 并行互不干扰。
  - 总使能 `Enable = FALSE` 时，不接受新 Execute，正在执行的 Execute 安全停止，输出强制清零/安全态。
  - `Level-Command` 从 TRUE 回落 FALSE 时必须执行明确撤销动作。
- **Enable-Execute 型**：前置 `Enable` 为 TRUE 时上升沿才有效；执行期间 `Enable` 撤销则安全中止。
- **周期无关性（`C8`）**：调用方保持输入至看到 `Busy`/`Done`；不用 `TON`/`TOF` 整形脉冲。

### 2.2 跨异步任务四阶段握手（`H1–H6`）
- **单一写入方铁律**：`Command`（及配套参数）只由上级 Commander 写和复位；`Status` / `ErrorID` 只由下级 Executor 写和复位（`H2`）。
- **先写参数、后写命令**：赋值参数后再置 `Command := CMD_EXECUTE`（`H4`）。
- **四阶段闭环**：`CMD_EXECUTE → STS_BUSY → STS_DONE/ERROR → CMD_IDLE → STS_IDLE`；上电全初始化为 IDLE，带超时监控（`H3`/`H6`）。
- **封装调用**：封装为 `FB_Commander` / `FB_Executor`（或等价 C 模块），每周期在 `switch`/`CASE` 外无条件调用（`H5`）。

---

## 3. B&R AS6 工程结构与单周期执行骨架（对应 `N/B` 系列）

- **目录边界**：
  - Tier 1 库放 `<AS>/Logical/Libraries/<LibName>/`（`.fun` / `.typ` / `.var` / `.c` / `.h`），周期路径零 `malloc`/`free`、零 Logger 调用、内部状态收拢在 `Internal` 结构体（`B1`）。
  - Tier 2 控制包放 `<AS>/Logical/<PkgName>/`（`Package.pkg`、`Global<PkgName>.typ/.var`、`<TaskName>/`，任务名 ≤ 10 字符，`N2`）。
- **数据结构约束（`N3`）**：避免结构体数组，优先成员数组（SoA）并将数组置于结构体末尾；数组长度常量必配 `_MINUS_ONE`（声明 `[0..CONST_MINUS_ONE]`，C 循环 `i < CONST`，ST 循环 `0 TO CONST_MINUS_ONE`）；**所有 IEC 标识符（含 `_MINUS_ONE` 后缀）严禁超过 32 字符**（避免 AS6 `error 1814`）。
- **单周期 5 步骨架（Tier 2 任务）**：
  1. 初始化门禁（`if (!initOK) return;`）。
  2. 常驻监控层（监控类 FUB 采用 `Enable = !Error` 单周期自愈，同步刷新 `Monitor`）。
  3. 命令沿检测、参数锁存与显式优先级仲裁 + 跨周期 `FB_Executor`/`FB_Commander` 驱动。
  4. 状态机决策（`switch` / `CASE`），全局硬件故障抢占仅在 `step < STEP_ERROR_HANDLE` 时触发。
  5. **底部统一调用异步 FUB（`B2`）**：所有带 `Execute` 的 PLCopen/异步 FUB 必须在 `switch`/`CASE` 外底部每周期无条件调用，保证 `Execute = 0` 真正生效。
- **周期计时与清场（`B3`）**：`_INIT` 中用 `RTInfo` 获取扫描周期，禁止写死周期数；封装统一底层 FUB 复位清场函数（仅拉低内部 FUB，不越权写上级 `Command`）。

---

## 4. C / ST 零警告与避坑红线（`B4–B6`，AS6 / GCC 11.3）

- **库替换**：禁用 `AsString` / `AsMath` → 使用 `AsBrStr` / `AsBrMath`；C 含 `<string.h>` 时禁用变量名 `index`。
- **类型与强转**：单精度浮点字面量加 `f` 后缀；整数转浮点显式 `(REAL)x / 2.0f`；禁止有符号与无符号直接比较；**禁止对 `REAL` 用 `abs()`**（改用 `fabsf()` 或 `ABS(x)` 宏）；FUB 地址入参强转 `(UDINT)&var`。
- **语法与格式**：`switch` 每分支必写 `break` + `default:`；禁止无界 `strcpy`；文件末尾保留换行；零全角中文标点；修改任何 `.pkg`/`.prg`/`Cpu.sw` 后必须跑 `plc-cli inspect -p $apj --json`（`B6`）。

---

## 5. 交付前强制自检清单

- [ ] 命令全部分类（`C1`），无接收方私自清零调用方命令（`C4`）
- [ ] Execute 参数在沿拍锁存（`C3`）；`Busy`/`Done`/`Error` 互斥；`Done` 保持至输入回落；仲裁优先级显式声明（`C6`）
- [ ] 跨异步周期 Execute 命令采用单一写入方 + 四阶段电平握手，先写参数后写命令（`H1–H6`）
- [ ] 数组置于结构体末尾并配对 `_MINUS_ONE`（`N3`）；带 `Execute` 的底层 FUB 全部在 `switch` 外底部无条件调用（`B2`）
- [ ] C/ST 编译 `0 error`、新增/修改文件 `0 warning`（`A1`）；`plc-cli inspect -p $apj --json` 通过（`B6`）
