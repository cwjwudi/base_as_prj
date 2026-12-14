# B&R AS6 通用编码与架构规范（v1.0）

| 项目 | 内容 |
| --- | --- |
| 版本 | v1.0（2026-12-07） |
| 适用范围 | Tier 1 通用 ANSI-C/ST 算法库（`<AS>/Logical/Libraries/<LibName>/`）及 Tier 2 业务控制包（`<AS>/Logical/<PkgName>/`） |
| 最高准则 | [plc-command-status-design-guide.md](plc-command-status-design-guide.md) |
| 警告基线 | [warning-baseline.md](../../customer/config/warning-baseline.md) |

> **版本与演进约定**：
> - 本文档为编码规范的**唯一事实源（SSOT）**，每条规则使用稳定编号，供代码评审、任务单与 `create-fb` Skill 直接引用。
> - 后续升级时，新增条款往后递增编号，废弃条款标注 `DEPRECATED` 不复用旧号；冲突时以 [plc-command-status-design-guide.md](plc-command-status-design-guide.md) 与具体条款优先。

---

## 1. 单 FB 命令、参数与状态规则（C 系列，源自 `plc-command-status-design-guide.md`）
- `C1` **命令四分类**：每个命令输入必须明确归类为 `Execute` / `Enable` / `Enable-Execute` / `Level-Command` 并写明注释。
- `C2` **沿检测与锁存**：Execute 命令使用 `R_TRIG` 检测上升沿后立即锁存命令标志位，禁止直接用 `R_TRIG.Q` 驱动状态跳转。
- `C3` **参数锁存边界**：Execute 参数在沿检测拍锁存至内部副本；Enable/Level/安全参数每周期实时读取；配置参数仅在 IDLE 采纳。
- `C4` **状态互斥与保持**：`Busy` / `Done` / `Error` 严格互斥；`Done` 保持 TRUE 直到命令输入回落为 FALSE；`Error` 保持至 `Reset` 上升沿。**严禁接收方私自清零调用方的命令输入。**
- `C5` **独立使能状态**：Enable 与 Level-Command 拥有独立 `Active` 输出，不占用 `Busy`/`Done`，与 Execute 并行互不干扰；`Enable=FALSE` 时禁止新 Execute 并安全停止当前动作，输出清零或回安全态。
- `C6` **显式优先级仲裁**：同周期多 Execute 沿按显式优先级仲裁：`Reset > Stop > 业务动作`，禁止依赖偶然分支顺序。
- `C7` **Reset 纯净化**：`Reset` 仅恢复状态至 IDLE，不直接驱动物理输出；若故障条件未消除，允许立即重新进 ERROR。
- `C8` **周期无关性**：调用方保持命令至看到 `Busy`/`Done`；严禁使用 `TON`/`TOF` 整形脉冲。

## 2. 跨异步任务四阶段握手规则（H 系列，源自 `plc-command-status-design-guide.md`）
- `H1` **握手判定**：凡“跨异步扫描周期（如 `Cyclic #3` ↔ `Cyclic #1`）+ Execute 型 + 需结果反馈”的命令，必须采用四阶段电平握手。
- `H2` **单一写入方铁律**：共享接口 `ST_CmdInterface` 中，`Command` 及参数仅由上级写与复位，`Status`/`ErrorID` 仅由下级写与复位，严禁交叉写。
- `H3` **四阶段闭环**：严格走完 `CMD_EXECUTE → STS_BUSY → STS_DONE/ERROR → CMD_IDLE → STS_IDLE`；上电全初始化为 IDLE。
- `H4` **先参数后命令**：跨任务触发前必须先写完所有参数字段，最后写 `Command := CMD_EXECUTE`。
- `H5` **组件封装与持续调用**：握手协议封装为 `FB_Commander` / `FB_Executor`（或等价 C 模块），每周期在 `switch`/`CASE` 外无条件调用，业务代码不直接操作共享字段。
- `H6` **超时监控**：Commander 超时时间必须 ≥ 下级最大执行时间 + 若干下级扫描周期，超时置错并复位 `Command := CMD_IDLE`。

## 3. 分层命名与数据结构（N 系列）
- `N1` **Tier 1 库规范**：库位于 `<AS>/Logical/Libraries/<LibName>/`，对外类型采用 `<LibName>*Type` / `<LibName>*Enum`（或项目约定的统一前缀），推荐输出 32 位 `StatusID`（`DINT`），内部统一 SI 国际单位。
- `N2` **Tier 2 控制包规范**：控制包放 `<AS>/Logical/<PkgName>/`，任务名严格 ≤ 10 字符，对外暴露单一全局控制结构体 `g<PkgName>`（或 `g<PkgName>Ctrl`），嵌套深度 ≤ 3 层，核心算法不硬编码物理 IO。
- `N3` **数组与 SoA 约束**：避免结构体数组，优先成员数组（SoA）并置于结构体末尾；数组长度常量必配 `_MINUS_ONE`（声明 `[0..CONST_MINUS_ONE]`）；所有 IEC 标识符（常量/变量/类型名，含 `_MINUS_ONE` 后缀）严禁超过 **32 字符**（否则触发 AS6 `error 1814`）。
- `N4` **步号分段**：状态机正常步 `0..899`（按 10/100 递增），错误步统一 `>= 900`（`STEP_ERROR_HANDLE = 900` 起）。

## 4. B&R AS6 实时性与 ANSI-C 零警告红线（B 系列）
- `B1` **实时零分配**：Tier 1 库周期运行路径严禁 `malloc`/`free`、严禁阻塞调用、严禁写 Logger；内部状态全部收拢于 `Internal` 结构体。
- `B2` **异步 FUB 底部统一调用**：所有带 `Execute` 的底层 PLCopen/异步 FUB 必须在 `switch`/`CASE` 外底部每周期无条件调用；常驻监控 FUB 采用 `Enable = !Error`。
- `B3` **周期自适应计时**：所有超时/滤波计时在 `_INIT` 中用 `RTInfo` 获取扫描周期，禁止写死周期数。
- `B4` **C/GCC 11.3 零警告**：禁用 `AsString`/`AsMath`（改用 `AsBrStr`/`AsBrMath`）；禁变量名 `index`；单精度字面量加 `f`；禁对 `REAL` 用 `abs()`（改用 `fabsf()` 或 `ABS()`）；禁止无界 `strcpy`；`switch` 必有 `break` 与 `default:`；文件末保留换行；无全角中文标点。
- `B5` **单函数复杂度**：单函数原则上 ≤ 60 行、形参 ≤ 5 个、嵌套 ≤ 4 层；主函数充当逻辑目录，纯查询与改状态动作分离。
- `B6` **XML 变更必检**：修改任何 `.pkg`/`.prg`/`Cpu.sw` 后必须立即运行 `plc-cli inspect -p $apj --json`。

## 5. 验证与门禁（A 系列）
- `A1` 构建必须 `0 error`，新增/修改文件必须 `0 warning`。
- `A2` 存量警告受 [warning-baseline.md](../../customer/config/warning-baseline.md) 上限约束，只减不增。
- `A3` 严格区分 **静态推演** 与 **运行实测**，未运行项必须写“未执行”。
- `A4` 进入 L4 实物硬件切换前必须具备已审批的 [decision-gate.md](../templates/decision-gate.md)。

---

## 变更记录

| 版本 | 日期 | 变更摘要 |
| --- | --- | --- |
| v1.0 | 2026-12-07 | 沉淀 `C/H/N/B/A` 通用编号规范至 `p000_base_as_prj` 底座，与 `plc-command-status-design-guide.md` 对齐 |
