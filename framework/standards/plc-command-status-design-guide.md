# PLC 命令、参数与状态设计规范（单 FB 内部 + 多级任务握手）

本规范将**单个功能块（FB）内部的接口/状态设计**与**多级任务（如 HMI → A → B → C）之间的跨周期握手机制**统一为一套完整标准，解决异步扫描周期下命令丢失、重复执行、状态错乱和参数不一致的问题。

---

## 整体架构定位

| 层次 | 解决的问题 | 核心机制 |
|:-----|:-----------|:---------|
| **微观：单个 FB 内部** | 多命令（Execute/Enable/电平/沿）、多参数、多状态的冲突与周期无关性 | 命令四分类、参数锁存、互斥状态通道、显式优先级仲裁 |
| **宏观：多级任务之间** | 跨任务/不同扫描周期下的命令传递、防重、防丢与复位责任 | 共享接口所有权隔离、四阶段电平握手、`FB_Commander` / `FB_Executor` 封装 |

---

# 第一部分：单个功能块（FB）设计规则

## 一、命令分类体系

功能块的所有命令按**触发方式**和**生命周期**分为四类：

| 类型 | 触发方式 | 典型行为 | PLCopen 对应 | 举例 |
|:-----|:---------|:---------|:-------------|:-----|
| **Execute** | 上升沿触发 | 触发一次，执行完成后结束 | `MC_MoveAbsolute` | Start, Home, Reset |
| **Enable** | 电平保持 | 输入 TRUE 期间持续运行，FALSE 时停止 | `MC_ReadActualPosition` | Enable, Monitor |
| **Enable-Execute** | 电平使能 + 沿触发 | 先使能，再在使能期间触发执行 | — | 自动模式下触发循环 |
| **Level-Command** | 电平保持 | TRUE 期间命令有效，FALSE 时执行撤销动作 | — | Hold, Pause, ForceOutput |

```mermaid
flowchart TD
    Q1{"命令是持续性的吗？\n（需要一直保持才有效）"}
    Q1 -->|"否 — 触发一次就行"| EXECUTE["Execute 型\n上升沿触发"]
    Q1 -->|"是 — 需要持续保持"| Q2{"需要在保持期间\n再触发子动作吗？"}
    Q2 -->|"否"| Q3{"撤销时需要\n主动停止/撤回吗？"}
    Q2 -->|"是"| ENABLE_EXECUTE["Enable-Execute 型\n电平 + 沿触发"]
    Q3 -->|"否 — 只是持续读取/监控"| ENABLE["Enable 型\n电平使能"]
    Q3 -->|"是 — 撤销时有动作"| LEVEL["Level-Command 型\n电平命令"]
```

---

## 二、FB 接口结构模板

```iecst
FUNCTION_BLOCK FB_MyDevice
VAR_INPUT
    // ══════ Execute 命令 ══════
    bStart          : BOOL;     // Execute 型
    bStop           : BOOL;     // Execute 型
    bHome           : BOOL;     // Execute 型
    bReset          : BOOL;     // Execute 型（特殊：清错）

    // ══════ Enable 命令 ══════
    bEnable         : BOOL;     // Enable 型（总使能）
    bMonitor        : BOOL;     // Enable 型

    // ══════ Level-Command 命令 ══════
    bHold           : BOOL;     // Level-Command 型
    bForceOutput    : BOOL;     // Level-Command 型

    // ══════ Enable-Execute 命令 ══════
    bAutoCycle      : BOOL;     // Enable-Execute 型

    // ══════ 参数 ══════
    fTargetPosition : LREAL;    // Execute 型参数（沿触发时锁存）
    fTargetSpeed    : LREAL;    // Enable 型参数（可动态修改）
    fForceValue     : LREAL;    // Level-Command 型参数
    nOperationMode  : INT;      // Execute 型参数
END_VAR

VAR_OUTPUT
    // ══════ 第一层：Execute 命令统一状态 ══════
    bBusy           : BOOL;     // 有 Execute 命令正在执行
    bDone           : BOOL;     // Execute 命令执行完成
    bError          : BOOL;     // 出错
    bCommandAborted : BOOL;     // 前一个命令被新命令打断
    nErrorID        : UDINT;    // 错误代码
    eActiveCommand  : E_ActiveCommand;  // 当前活动的 Execute 命令

    // ══════ 第二层：Enable / Level 命令独立状态 ══════
    bEnabled        : BOOL;     // Enable 生效中（总使能有效）
    bMonitorActive  : BOOL;     // Monitor 生效中
    bHolding        : BOOL;     // 保持中
    bForceActive    : BOOL;     // 强制输出生效中

    // ══════ 第三层：过程值输出 ══════
    fActualPosition : LREAL;
    fActualSpeed    : LREAL;
END_VAR
```

```iecst
TYPE E_ActiveCommand :
(
    ACMD_NONE       := 0,
    ACMD_START      := 1,
    ACMD_STOP       := 2,
    ACMD_HOME       := 3,
    ACMD_AUTO_CYCLE := 4
);
END_TYPE
```

> [!IMPORTANT]
> `eActiveCommand` 只跟踪 **Execute 型**和 **Enable-Execute 型**命令。Enable 型和 Level-Command 型拥有各自的独立 Active 输出（如 `bEnabled`, `bHolding`），因为它们可以与 Execute 命令**并行生效**。

---

## 三、各类命令的设计规则

### 3.1 Execute 型命令规则（E1–E6）

```mermaid
stateDiagram-v2
    [*] --> IDLE: 上电初始化
    IDLE --> BUSY: 检测到上升沿\n锁存参数
    BUSY --> DONE: 执行完成
    BUSY --> ERROR: 执行出错
    BUSY --> ABORTED: 收到新的 Execute 命令
    DONE --> IDLE: 输入回落 FALSE
    ERROR --> IDLE: bReset 上升沿
    ABORTED --> BUSY: 切换到新命令
```

- **E1 — 沿检测 + 命令锁存**：使用 `R_TRIG` 检测上升沿后立即锁存命令和参数标志位。
- **E2 — 不直接用 `R_TRIG.Q` 驱动状态跳转**：避免状态机当前步未就绪导致沿丢失，统一由标志位在状态机中消费。
- **E3 — 参数在沿检测拍锁存**：执行过程中只使用内部锁存副本，不受外部参数中途修改影响。
- **E4 — `bBusy` / `bDone` / `bError` 互斥**：任一时刻最多一个为 TRUE（IDLE 时全 FALSE）。
- **E5 — `bDone` 保持到输入回落**：`bDone` 保持 TRUE 直到触发它的命令输入回落到 FALSE；`bError` 保持 TRUE 直到 `bReset` 上升沿。
- **E6 — 命令打断（Abort）**：执行中收到新 Execute 命令时，安全中止当前动作，`bCommandAborted` 置 TRUE（或用计数/确认机制），立即切换新命令。

```iecst
// Done 保持到对应输入撤回
IF eState = DONE THEN
    bBusy := FALSE;
    bDone := TRUE;
    IF NOT GetCommandInput(eActiveCommand) THEN
        bDone := FALSE;
        eActiveCommand := ACMD_NONE;
        eState := IDLE;
    END_IF
END_IF
```

> [!WARNING]
> 调用者在读到 `bDone` 后**必须将命令输入置回 FALSE**，FB 才能回到 IDLE。这既确保慢周期调用者不会错过 `bDone`，也天然防止了命令重复触发。

### 3.2 Enable 型命令规则（N1–N5）

- **N1 — 电平驱动**：直接读输入电平，TRUE 生效，FALSE 撤销（可包含 `ENABLING` / `DISABLING` 过渡状态）。
- **N2 — 参数实时读取**：使能期间每个周期读取最新参数，立即生效。
- **N3 — 独立状态输出**：使用独立的 `bXxxActive`，不占用 `bBusy`/`bDone`。
- **N4 — 与 Execute 并行**：互不干扰。
- **N5 — 总使能（`bEnable`）约束**：`bEnable = FALSE` 时，不接受新的 Execute 触发，正在执行的 Execute 安全停止，其他 Enable/Level 失效。

### 3.3 Level-Command 型命令规则（L1–L3）

- **L1 — 撤销有动作**：输入从 TRUE 变 FALSE 时执行明确的撤销/恢复逻辑（如退出 Hold 恢复运动）。
- **L2 — 参数实时生效**：有效期间每个周期读取最新参数。
- **L3 — 可叠加**：多个 Level-Command 可同时生效，内部处理叠加逻辑。

### 3.4 Enable-Execute 型命令规则（EE1–EE2）

- **EE1 — 双条件触发**：前置 Enable 为 TRUE 时，Execute 上升沿才有效。
- **EE2 — Enable 撤销中止 Execute**：执行期间若前置 Enable 变为 FALSE，当前 Execute 安全中止。

---

## 四、命令仲裁与优先级

同一拍收到多个 Execute 沿时，必须按**显式优先级**仲裁（不要依赖代码偶然顺序）：

1. `bReset`（最高：清错恢复）
2. `bStop`（安全停止）
3. `bHome`（回零）
4. `bStart` / 其他动作命令

```iecst
// ═══════════ 命令仲裁器 ═══════════
rtReset(CLK := bReset);
rtStop(CLK  := bStop);
rtHome(CLK  := bHome);
rtStart(CLK := bStart);

IF rtReset.Q THEN
    eNewCommand := ACMD_RESET;
    bNewCommandPending := TRUE;
ELSIF rtStop.Q THEN
    eNewCommand := ACMD_STOP;
    bNewCommandPending := TRUE;
ELSIF rtHome.Q THEN
    eNewCommand := ACMD_HOME;
    bNewCommandPending := TRUE;
    fLockedHomeSpeed := fHomeSpeed;
ELSIF rtStart.Q THEN
    eNewCommand := ACMD_START;
    bNewCommandPending := TRUE;
    fLockedPosition := fTargetPosition;
    fLockedSpeed    := fTargetSpeed;
    nLockedMode     := nOperationMode;
END_IF

// Enable / Level 型不参与仲裁，独立处理
bHoldActive        := bHold AND bEnabled;
bForceOutputActive := bForceOutput AND bEnabled;
```

---

## 五、参数分类与错误处理

### 5.1 参数分类规则

| 参数类型 | 锁存时机 | 执行中可改 | 适用类型 | 举例 |
|:---------|:---------|:----------|:---------|:-----|
| **Execute 参数** | 命令上升沿那一拍 | ❌ 不可 | Execute | TargetPosition, Mode |
| **Enable 参数** | 每个周期实时读 | ✅ 随时 | Enable, Level-Command | Speed, MonitorThreshold |
| **配置参数** | 仅在 IDLE 时采纳 | ❌ 执行中忽略 | 通用 | Acceleration, Deceleration |
| **安全参数** | 每个周期实时读 | ✅ 立即生效 | 通用 | SpeedLimit, TorqueLimit |

### 5.2 错误分级与 Reset 规则（R1–R3）

- **错误码分段**：预留通用段（参数越界/超时）、通信段、硬件段及各子模块段（如 `16#0001_0000`）。
- **R1 — Reset 只清状态**：Reset 只把 FB 从 ERROR 恢复到 IDLE，不直接驱动物理输出。
- **R2 — Reset 最高优先级**：任何状态下都响应。
- **R3 — 故障未消除**：Reset 后若故障条件仍在，应允许立即重新进入 ERROR，不要屏蔽。

### 5.3 周期无关性规则（T1–T3）

- **T1 — 输入保持**：调用方不能只给一拍脉冲，必须保持命令输入 TRUE 直到看到 `bBusy = TRUE` 或 `bDone = TRUE`。
- **T2 — 输出保持**：`bDone`/`bError` 保持到输入撤回或 Reset。
- **T3 — 不用定时器整形脉冲**：用握手机制（保持到对方确认），不用 `TON`/`TOF` 拉长脉冲。
- **`bCommandAborted` 处理**：若需跨慢周期可靠捕获，可改为“新命令开始时清除”或提供只增不减的 `nAbortCount`。

---

# 第二部分：多级任务跨周期握手机制

当任务呈多级链路（如 **HMI → Task A (10ms) → Task B (20ms) → Task C (50ms)**）且扫描周期不同步时，需要任务间的握手协议。

## 六、先判断：是否需要握手

**实际项目中约 30–40% 的跨任务命令需要完整握手**，其余可用更简单的方式：

```mermaid
flowchart TD
    Q1{"发送方和接收方\n在同一个任务周期吗？"}
    Q1 -->|"是"| NO1["❌ 不需要握手\n直接用 R_TRIG 即可"]
    Q1 -->|"否（跨周期）"| Q2{"发送方需要知道\n执行结果吗？"}
    Q2 -->|"否"| NO2["❌ 不需要握手\n写入即忘模式"]
    Q2 -->|"是"| Q3{"是 Execute 型命令吗？\n（沿触发、一次性执行）"}
    Q3 -->|"否（Enable/Level 型）"| NO3["❌ 不需要握手\n电平信号天然可靠"]
    Q3 -->|"是"| YES["✅ 需要四阶段握手"]
```

---

## 七、共享接口与四阶段握手协议

### 7.1 共享接口定义

```iecst
TYPE E_Command :
(
    CMD_IDLE    := 0,
    CMD_EXECUTE := 10,
    CMD_STOP    := 20,
    CMD_RESET   := 30
);
END_TYPE

TYPE E_Status :
(
    STS_IDLE    := 0,
    STS_BUSY    := 10,
    STS_DONE    := 20,
    STS_ERROR   := 30
);
END_TYPE

TYPE ST_CmdInterface :
STRUCT
    Command     : E_Command;    // ← 只由 Commander（上级）写
    Status      : E_Status;     // ← 只由 Executor（下级）写
    ErrorID     : UDINT;        // ← 只由 Executor（下级）写
END_STRUCT
END_TYPE
```

> [!IMPORTANT]
> **所有权铁律**：`Command`（及配套参数）只由上级写；`Status` 和 `ErrorID` 只由下级写，严禁交叉写入。

### 7.2 四阶段握手时序与复位责任

```mermaid
sequenceDiagram
    participant CMD as Commander (上级)
    participant EXE as Executor (下级)

    Note over CMD,EXE: 阶段 0: 双方 IDLE
    CMD->>EXE: Command := EXECUTE
    EXE->>CMD: Status := BUSY
    EXE->>CMD: Status := DONE (或 ERROR)
    CMD->>EXE: Command := IDLE (上级复位命令)
    EXE->>CMD: Status := IDLE (下级复位状态)
```

| 信号 | 写入方 | 复位方 | 复位时机 |
|:-----|:------:|:------:|:---------|
| `Command` | 上级 | **上级** | 看到 `Status = DONE/ERROR`（或超时）后 |
| `Status` / `ErrorID` | 下级 | **下级** | 看到 `Command = IDLE` 后 |

- **防丢原理**：使用电平保持而非单周期上升沿，跨周期必能采到。
- **防重原理**：下级只在 `Status = IDLE` 时接受新命令；执行中即使 `Command` 仍为 `EXECUTE` 也不会重复触发，必须走完 `IDLE → EXECUTE → IDLE` 闭环。

---

## 八、封装握手组件：`FB_Commander` 与 `FB_Executor`

**不要在业务代码里手写协议状态机**，将握手封装为两个独立 FB：

### 8.1 `FB_Commander`（发命令、等结果）

```iecst
FUNCTION_BLOCK FB_Commander
VAR_IN_OUT
    stInterface : ST_CmdInterface;
END_VAR
VAR_INPUT
    bExecute    : BOOL;
    eCommand    : E_Command := CMD_EXECUTE;
    tTimeout    : TIME := T#10S;
END_VAR
VAR_OUTPUT
    bBusy       : BOOL;
    bDone       : BOOL;
    bError      : BOOL;
    bTimeout    : BOOL;
    nErrorID    : UDINT;
END_VAR
VAR
    rtExecute   : R_TRIG;
    tonTimeout  : TON;
    eState      : INT;
END_VAR

rtExecute(CLK := bExecute);
tonTimeout(IN := (eState > 0 AND eState < 40), PT := tTimeout);

CASE eState OF
    0: // IDLE
        bBusy := FALSE; bDone := FALSE; bError := FALSE; bTimeout := FALSE; nErrorID := 0;
        IF rtExecute.Q THEN
            stInterface.Command := eCommand;
            bBusy := TRUE;
            eState := 10;
        END_IF

    10: // 等待 BUSY（或极快完成直接跳 DONE/ERROR）
        IF stInterface.Status = STS_BUSY THEN
            eState := 20;
        ELSIF stInterface.Status = STS_DONE THEN
            eState := 30;
        ELSIF stInterface.Status = STS_ERROR THEN
            nErrorID := stInterface.ErrorID;
            eState := 30;
        ELSIF tonTimeout.Q THEN
            bTimeout := TRUE;
            eState := 90;
        END_IF

    20: // 等待 DONE / ERROR
        IF stInterface.Status = STS_DONE THEN
            eState := 30;
        ELSIF stInterface.Status = STS_ERROR THEN
            nErrorID := stInterface.ErrorID;
            eState := 30;
        ELSIF tonTimeout.Q THEN
            bTimeout := TRUE;
            eState := 90;
        END_IF

    30: // 记录结果并复位命令
        IF stInterface.Status = STS_DONE THEN
            bDone := TRUE; bError := FALSE;
        ELSE
            bDone := FALSE; bError := TRUE;
        END_IF
        stInterface.Command := CMD_IDLE;
        eState := 40;

    40: // 等待下级状态回到 IDLE
        IF stInterface.Status = STS_IDLE THEN
            bBusy := FALSE;
            eState := 0;
        END_IF

    90: // 超时处理：置错并复位命令
        bBusy := FALSE; bError := TRUE; bTimeout := TRUE; nErrorID := 16#FFFF_FFFF;
        stInterface.Command := CMD_IDLE;
        eState := 91;

    91: // 超时后等待下级尽量恢复 IDLE
        IF stInterface.Status = STS_IDLE THEN
            eState := 0;
        END_IF
END_CASE
```

### 8.2 `FB_Executor`（接命令、报结果）

```iecst
FUNCTION_BLOCK FB_Executor
VAR_IN_OUT
    stInterface  : ST_CmdInterface;
END_VAR
VAR_OUTPUT
    bNewCommand  : BOOL;         // 一拍脉冲：通知业务代码启动
    eCommand     : E_Command;
    bActive      : BOOL;         // 整个握手期间保持 TRUE
END_VAR
VAR_INPUT
    bWorkDone    : BOOL;
    bWorkError   : BOOL;
    nWorkErrorID : UDINT;
END_VAR
VAR
    eState       : INT;
END_VAR

bNewCommand := FALSE;

CASE eState OF
    0: // IDLE
        bActive := FALSE;
        IF stInterface.Command <> CMD_IDLE AND stInterface.Status = STS_IDLE THEN
            eCommand    := stInterface.Command;
            bNewCommand := TRUE;
            bActive     := TRUE;
            stInterface.Status := STS_BUSY;
            eState := 10;
        END_IF

    10: // BUSY
        bActive := TRUE;
        IF bWorkDone THEN
            stInterface.Status := STS_DONE;
            stInterface.ErrorID := 0;
            eState := 20;
        ELSIF bWorkError THEN
            stInterface.Status := STS_ERROR;
            stInterface.ErrorID := nWorkErrorID;
            eState := 20;
        END_IF

    20: // 等待上级复位命令后自己复位状态
        IF stInterface.Command = CMD_IDLE THEN
            stInterface.Status := STS_IDLE;
            stInterface.ErrorID := 0;
            bActive := FALSE;
            eState := 0;
        END_IF
END_CASE
```

---

## 九、中间层（Task B）的三种实战模式

### 9.1 模式一：直通转发（B 不做业务处理）

当 A↔B 与 B↔C 接口一致且 B 仅做路由时，无需状态机，直接透传：

```iecst
stBC_Interface.Command := stAB_Interface.Command;
stAB_Interface.Status  := stBC_Interface.Status;
stAB_Interface.ErrorID := stBC_Interface.ErrorID;
```

### 9.2 模式二：前后处理（最常见）

`fbExec`（面向 A）与 `fbCmd`（面向 C）**每个周期都在 CASE 外持续调用**，业务状态机只管“准备 → 触发 C → 收尾”：

```iecst
fbExec(
    stInterface  := stAB_Interface,
    bWorkDone    := (iStep = 100),
    bWorkError   := (iStep = 999),
    nWorkErrorID := nMyErrorID
);

fbCmd(
    stInterface  := stBC_Interface,
    bExecute     := (iStep = 20),
    eCommand     := CMD_EXECUTE,
    tTimeout     := T#5S
);

CASE iStep OF
    0:
        IF fbExec.bNewCommand THEN iStep := 10; END_IF
    10: // 前置处理
        DoMyPreparation();
        IF bPreDone THEN iStep := 20; END_IF
    20: // 触发向 C 发命令（bExecute 在此拍为 TRUE）
        iStep := 30;
    30: // 等待 C 完成
        IF fbCmd.bDone THEN
            iStep := 40;
        ELSIF fbCmd.bError THEN
            nMyErrorID := SEL(fbCmd.bTimeout, fbCmd.nErrorID, 16#0100_0001);
            iStep := 999;
        END_IF
    40: // 后续处理
        DoMyPostProcess();
        IF bPostDone THEN iStep := 100; END_IF
    100, 999: // 等待 fbExec 完成与 A 的复位握手
        IF NOT fbExec.bActive THEN iStep := 0; END_IF
END_CASE
```

### 9.3 模式三：协调多个下级（串行 / 并行）

- **串行（C1 → C2）**：实例化 `fbCmd1` 和 `fbCmd2`，先触发 `fbCmd1`，`bDone` 后再触发 `fbCmd2`。
- **并行（C1 + C2）**：同一步同时触发 `fbCmd1` 和 `fbCmd2`，等待 `fbCmd1.bDone AND fbCmd2.bDone`；任一 `bError` 则进错误处理（若需取消另一路，可对 `FB_Commander` 扩展 `bAbort` 或发 `CMD_STOP`）。

---

## 十、异步周期关键注意事项

1. **先写参数，后写命令**：跨任务时必须先赋值参数字段，最后写 `Command := CMD_EXECUTE`，避免下级读到新命令和旧参数。
2. **超时监控**：Commander 侧超时时间应 $\ge$ 下级最大执行时间 + 若干下级扫描周期。
3. **上电初始化**：所有 `ST_CmdInterface` 在上电时初始化为 `CMD_IDLE`、`STS_IDLE`、`ErrorID := 0`。

---

# 第三部分：统一设计检查清单

### 单 FB 内部设计
- [ ] 每个命令明确分类为 Execute / Enable / Level-Command / Enable-Execute
- [ ] Execute 型使用 `R_TRIG` + 锁存标志位，不直接用 `R_TRIG.Q` 跳转
- [ ] Execute 型参数在沿触发拍锁存；Enable/Level 型实时读取；配置参数仅在 IDLE 采纳
- [ ] `bBusy`, `bDone`, `bError` 互斥；`bDone` 保持到输入回落；`bError` 保持到 `bReset`
- [ ] Enable/Level 型有独立 Active 输出，与 Execute 并行不冲突
- [ ] 显式声明并实现命令仲裁优先级（Reset > Stop > 业务动作）

### 多级跨任务握手
- [ ] 已甄别哪些命令需要握手（跨周期 + Execute + 需结果反馈）
- [ ] 协议封装在 `FB_Commander` / `FB_Executor` 中，业务代码不直接读写共享 `Command`/`Status`
- [ ] `FB_Executor` 和 `FB_Commander` 每周期都在状态机外持续调用
- [ ] 共享接口每个字段严格单一写入方（Command 上级写，Status/ErrorID 下级写）
- [ ] 先写参数后写命令，有超时监控，上电全初始化为 IDLE
