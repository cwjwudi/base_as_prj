# 功能块需求规格书（FB Spec）：多模式工业信号滤波器 `MultiFilter`

> **说明**：本文件为基于 `framework/templates/fb-spec.md` 填写的标准实战案例。审阅无误后，直接对 AI 说“按 `customer/requirements/fb-spec-multi-filter.md` 全自动执行开发”，即可端到端完成源码生成、测试桩挂载、L1/L2 编译打包、L3 ARsim 闭环回归 + Trace 与统一交付报告。

---

## 1. 基本信息与自动化授权

| 字段 | 填写内容 |
| :--- | :--- |
| **任务编号 / 名称** | `003 - 多模式工业信号滤波器 MultiFilter` |
| **所属库 / 包名** | `FilterLib` |
| **功能块名称（纯 ASCII）** | `MultiFilter` |
| **架构分层** | `Tier 1 通用库 FB` |
| **建议代码骨架** | `A（守卫链 + 单一出口）` |
| **实现语言** | `ANSI C` |
| **目标扫描周期 / 任务类** | `Cyclic#1（底座默认 100 ms；周期由 RTInfo 动态获取，严禁写死周期数）` |
| **外部依赖库** | `brsystem`（`RTInfo`） |
| **目标验收等级** | `L3（ARsim 闭环回归 + Trace + Logger）` |
| **执行模式** | `全自动执行至目标验收等级并产出报告（仅在规格有歧义或连续失败超限时暂停）` |
| **测试控制包名（L3 用，≤10 字符）** | `FltTest`（包目录 `FilterTest/FltTest`，测完后：`保留`作为仓库多模式滤波回归案例） |

---

## 2. 功能目标与应用场景

- **一句话目标**：提供通用的单通道工业模拟量信号滤波功能块，支持运行期按需切换 **旁路 / 一阶低通（PT1）/ 滑动平均 / 中值滤波** 四种模式，抑制传感器高频噪声与单点尖峰毛刺。
- **核心功能清单**：
  1. 支持 4 种工业滤波模式并通过 `Update` 上升沿安全热更新参数；
  2. 基于 `RTInfo` 自动适配任意 `Cyclic` 任务类扫描周期；
  3. 支持无扰初始化与模式切换预填，避免启用或切模式瞬间输出跳变；
  4. 具备完整的参数校验、NaN/Inf 防护、故障锁存与 `Reset` 沿恢复机制。
- **明确的非范围（不做什么）**：
  - 不直接读写物理 IO 通道，不包含多通道批处理，不改动现有 `DemoLib` / `DemoTest`。

---

## 3. 接口契约（Inputs / Outputs / Parameters）

### 3.1 `VAR_INPUT`
| 变量名 | 类型 | 默认值 | 命令分类（C1） | 参数采纳时机 | 说明 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `Enable` | `BOOL` | `FALSE` | `Enable` | 实时读 | 总使能；FALSE 时所有输出严格清零并复位内部缓冲区 |
| `Update` | `BOOL` | `FALSE` | `Execute` | 上升沿锁存 | 触发参数校验与热更新（PLC 严禁自清） |
| `Reset` | `BOOL` | `FALSE` | `Execute` | 上升沿 | 清除 `Error` 并重新按当前 `In` 无扰预填内部状态（PLC 严禁自清） |
| `In` | `REAL` | `0.0` | `过程输入` | 实时读 | 待滤波原始信号 |
| `Parameters` | `FilterLibParType` | — | `配置参数` | 仅 `Enable` 上升沿、`Reset` 上升沿或 `Update` 上升沿锁存 | 滤波器参数结构体 |

### 3.2 `VAR_OUTPUT`
| 变量名 | 类型 | `Enable=FALSE` 值 | 说明 |
| :--- | :--- | :--- | :--- |
| `Active` | `BOOL` | `FALSE` | 滤波器处于正常有效运行态 |
| `UpdateDone` | `BOOL` | `FALSE` | 参数热更新成功完成，保持 TRUE 至 `Update` 回落 FALSE |
| `Error` | `BOOL` | `FALSE` | 错误锁存，保持 TRUE 至 `Reset` 上升沿或 `Enable=FALSE` |
| `StatusID` | `DINT` | `0` | 32 位状态/错误码（`0` 表示无错） |
| `Out` | `REAL` | `0.0` | 滤波后输出信号 |

### 3.3 参数结构体 `FilterLibParType` 与常量
| 字段名 | 类型 | 合法范围 | 默认建议值 | 单位 | 说明 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `Mode` | `FilterLibModeEnum`（`DINT` 枚举） | `0..3` | `1` (`FILTER_MODE_PT1`) | — | `0=BYPASS`, `1=PT1`, `2=MOVING_AVG`, `3=MEDIAN` |
| `TimeConstant` | `REAL` | `>= 0.0`（有限值） | `0.2` | `s` | PT1 一阶低通时间常数 `τ`（`0.0` 时等价直通） |
| `WindowSize` | `USINT` | `MOVING_AVG`: `1..16`；`MEDIAN`: `3, 5, 7, 9` | `5` | 采样点 | 滑动平均 / 中值滤波窗口长度 |

- **内部数组常量约定（N3）**：
  - `FILTER_MAX_WINDOW = 16`、`FILTER_MAX_WINDOW_MINUS_ONE = 15`；
  - `FILTER_MEDIAN_MAX = 9`、`FILTER_MEDIAN_MAX_MINUS_ONE = 8`（IEC 标识符 ≤ 32 字符）；
  - `Internal` 结构体中的环形缓冲区数组 `Buffer[0..FILTER_MAX_WINDOW_MINUS_ONE]` 置于结构体末尾。

### 3.4 仲裁优先级（C6）
- 优先级顺序：`Enable=FALSE` > `Reset` 上升沿 > `Update` 上升沿 > 正常周期滤波计算。

---

## 4. 核心算法、模式与状态机规格

- **模式定义**：
  1. `FILTER_MODE_BYPASS (0)`：直接输出 `Out = In`（仍执行 `In` 的 NaN/Inf 检查）。
  2. `FILTER_MODE_PT1 (1)`：一阶低通离散递推：
     - 若 `TimeConstant <= 0.0f`，则 `Out = In`；
     - 否则 `alpha = dt / (TimeConstant + dt)`，`y = y + alpha * (In - y)`，`Out = y`。
  3. `FILTER_MODE_MOVING_AVG (2)`：长度为 `N = WindowSize`（`1..16`）的定长环形缓冲区滑动平均：
     - 每周期写入新采样 `In` 覆盖最旧采样，为避免浮点累加长期漂移，每拍对当前有效窗口 `N` 个元素求和除以 `(REAL)N`（`N <= 16`，开销极低且零漂移）。
  4. `FILTER_MODE_MEDIAN (3)`：长度为 `N = WindowSize`（奇数 `3, 5, 7, 9`）的环形缓冲区中值滤波：
     - 每周期写入新采样 `In` 后，将窗口内 `N` 个元素拷贝至栈上局部数组 `REAL sorted[FILTER_MAX_MEDIAN_WINDOW]` 做插入排序，取 `sorted[N / 2]` 作为 `Out`。
- **无扰初始化与切换**：
  - 首次 `Enable` 上升沿、`Reset` 上升沿，或 `Update` 导致 `Mode` / `WindowSize` 发生变化时：
    - 若当前 `In` 为有限值，将 `Internal.PrevOut = In` 且将环形缓冲区全部槽位预填为 `In`，首拍直接输出 `In`，避免启动或切模式阶跃冲击。
- **扫描周期处理**：
  - 首次使能时通过 `RTInfo` 获取 `cycle_time`（微秒）并换算为 `dt = (REAL)cycle_time * 1.0e-6f`；
  - 若 `RTInfo.status != 0` 或 `dt <= 0.0f`，保底回退 `dt = 0.01f`（并在 `Internal` 中记录，不阻塞运行）。

---

## 5. 错误码（`StatusID`）与异常边界

| 常量名 | 数值（DINT） | 触发条件 | 故障时行为与输出 | 恢复方式 |
| :--- | :--- | :--- | :--- | :--- |
| `FILTER_ERR_NONE` | `0` | 正常 | 正常输出 | — |
| `FILTER_ERR_INVALID_MODE` | `-1070001001` | `Mode` 不在 `0..3` | `Error=TRUE`, `Active=FALSE`, `UpdateDone=FALSE`, `Out=0.0` | 修正参数 + `Reset` 上升沿（或重新 `Enable`） |
| `FILTER_ERR_INVALID_TIME_CONST` | `-1070001002` | `Mode == PT1` 且 `TimeConstant < 0.0` 或 NaN/Inf | 同上 | 同上 |
| `FILTER_ERR_INVALID_WINDOW` | `-1070001003` | `MOVING_AVG` 时 `WindowSize < 1` 或 `> 16`；`MEDIAN` 时 `WindowSize` 非 `3/5/7/9` | 同上 | 同上 |
| `FILTER_ERR_INVALID_INPUT` | `-1070001004` | 运行期输入 `In` 为 NaN 或 Inf | 同上 | 恢复有限输入 + `Reset` 上升沿 |

- **非法参数热更新策略**：运行时触发 `Update` 若新参数非法，**报 `Error` 并进入故障安全态**（`Active=FALSE`, `Out=0.0`），确保错误显式暴露而非静默忽略。

---

## 6. 验收测试矩阵（L3 闭环回归）

### 6.1 自动继承的通用规范必测项
- [x] `Enable=FALSE` 时所有输出严格清零（`Active/Error/UpdateDone=FALSE`, `StatusID=0`, `Out=0.0`）
- [x] `Update` 上升沿锁存参数，`UpdateDone` 保持 TRUE 直到调用方拉低 `Update`，PLC 绝不自清 `Update`（C4）
- [x] 运行期静默改 `Parameters` 不触发 `Update` 时不生效（C3）
- [x] `Error` 锁存与 `Reset` 上升沿清除，PLC 绝不自清 `Reset`（C4）

### 6.2 业务功能验收用例
| 用例 ID | 场景名称 | 输入与参数条件 | 预期结果与判据（容差） |
| :--- | :--- | :--- | :--- |
| `TC_B01` | `BYPASS` 直通模式 | `Mode=0`, `In=12.5` → `In=-3.25` | `Active=TRUE`, `Out` 精确等于 `In`（`tol=1e-4`） |
| `TC_B02` | `PT1` 一阶低通阶跃响应 | `Mode=1`, `TimeConstant=0.2s`, `In` 由 `0.0` 阶跃至 `100.0` | 约 `0.2s` 时 `Out` 接近 `63.2`（`55.0..72.0`）；`1.2s` 后稳态收敛至 `100.0 ± 1.0` |
| `TC_B03` | `MOVING_AVG` 滑动平均 | `Mode=2`, `WindowSize=4`, 先稳态 `0.0`，随后阶跃至 `20.0` | 经过 ≥4 周期后稳态 `Out == 20.0 ± 1e-3`；窗口切换至 `8` 无扰过渡 |
| `TC_B04` | `MEDIAN` 单点尖峰毛刺抑制 | `Mode=3`, `WindowSize=5`, 稳态 `50.0` 中注入 1 周期尖峰 `999.0` 再回 `50.0` | 测试桩记录的峰值输出保持 `50.0 ± 1e-3`（单点尖峰被 100% 滤除） |
| `TC_B05` | 非法参数故障与 `Reset` 恢复 | 分别注入 `Mode=99`、`PT1`+`TimeConstant=-0.5`、`MEDIAN`+`WindowSize=4` | 分别触发对应 `StatusID` 且 `Error=TRUE, Active=FALSE, Out=0.0`；修正参数后 `Reset` 上升沿恢复正常 |
| `TC_B06` | `Update` 热切换无扰验证 | `PT1` 稳态 `30.0` 下保持 `In=30.0`，`Update` 切换至 `MOVING_AVG(8)` 再切 `MEDIAN(5)` | 切换期间 `Out` 始终维持 `30.0 ± 1e-3`，无阶跃冲击 |

### 6.3 高频 Trace 要求
- **是否启用 Trace**：`是（PVI Trace，interval_ms=10）`
- **采集变量**：`gFltTest.In, gFltTest.Out, gFltTest.Active, gFltTest.Error, gFltTest.StatusID`
- **关键验收指标**：记录 `TC_B02`（PT1 阶跃响应曲线）与 `TC_B04`（中值滤波尖峰抑制过程），核验 `dropped_samples == 0` 且 PT1 上升曲线单调平滑。
