# B&R Automation Studio 6 (AS6) 项目 AI 规范（AGENTS.md）

本仓库为通用 **B&R Automation Studio 6** 底座开发工程，遵循贝加莱《标准化功能块 V4.15》（TM230 / EC 标准）、`br-plc-toolchain` 自动化开发验证闭环，以及本地 `featlib` 模板装配架构。

---

## 1. 项目概览与程序入口

### 1.1 目录边界与平台基线

- **仓库根目录**（当前目录）：存放 `AGENTS.md`、`.gitignore`、AI Skills（`.agents/skills/`，镜像至 `.codex/` `.cursor/` `.gemini/`）及本地忽略目录 `featlib/`。
- **AS 工程根目录**：`base_prj/`。**所有 `plc-cli` 命令必须显式传 `-p base_prj`，所有新增 PLC 功能块源码必须创建在 `base_prj/Logical/` 下。**
- **路径纯 ASCII 硬限制**：`BR.AS.Build.exe` 严禁工程全路径（含仓库/Worktree 父目录名）出现**中文、非 ASCII 字符、空格及 `% & ?` 等特殊符号**，否则编译直接报 `error 102`。新建工作区/Worktree 时必须使用纯英文路径（如 `winder_fb_dev`）。
- **AS6 技术基线**：
  - Automation Studio `6.7.0.187`（WorkingVersion `6.5`）、Automation Runtime `6.7.8`、GCC `11.3.0`、PVI6。
  - 默认配置 `Config1` / CPU `PC (PC_any)`，ARsim 默认地址 `127.0.0.1`，文件设备 `FileDevice1 (USER -> USER_PATH)`，技术包 `OpcUaCs 6.7.0`，无安全硬件。
  - 编译选项：`ANSIC DefaultIncludes="true"`、`IEC ExtendedConstants/Pointers/NamingConventions="true"`、变量默认 `DefaultInitValue="0"` 且 `DefaultVolatile="true"`。
  - 底座初始态：`base_prj/Physical/Config1/PC/Cpu.sw` 为空（0 任务），默认仅含 `operator`、`runtime`、`AsIecCon` 三个基础库。

### 1.2 核心入口文件速查

| 入口文件 | 职责说明 |
| :--- | :--- |
| `base_prj/base_prj.apj` | AS 工程主入口（版本、编译选项、技术包配置） |
| `base_prj/br-auto-dev.json` | 工具链目标、IP、角色与 PVI 安全策略**唯一事实源**（禁止猜测目标或 IP） |
| `base_prj/Logical/Package.pkg` | 逻辑视图根包（注册所有业务控制包与全局文件） |
| `base_prj/Logical/Global.typ` / `Global.var` | 工程级全局类型与全局变量声明 |
| `base_prj/Logical/Libraries/Package.pkg` | 工程已引用库清单 |
| `base_prj/Physical/Config1/PC/Cpu.sw` | **程序调度与任务挂载入口**（`Cyclic #1~#8` 周期类、任务使能与执行顺序） |
| `base_prj/Physical/Config1/PC/Cpu.pkg` | CPU/AR/GCC 版本与物理子包索引 |
| `base_prj/Physical/Config1/Hardware.hw` | 硬件拓扑与 `FileDevice` 配置 |
| `base_prj/Physical/Config1/PC/IoMap.iom` / `PvMap.vvm` / `Cpu.per` | IO 映射、变量映射与掉电保持变量配置 |
| `featlib/features/index.md` | 本地 `featlib` 模板库索引（仅本地存在，不入 Git） |

---

## 2. Skill 路由表（按场景必须先加载）

| 场景 | 必须加载的 Skill |
| :--- | :--- |
| 编译、ARsim 部署、RUC 下载、PVI 读写/Trace、Logger 诊断、添加官方库 | `.agents/skills/br-plc-toolchain/SKILL.md` |
| 新建、重构或评审 B&R 功能块（C / ST） | `.agents/skills/create-fb/SKILL.md` |
| 从本地 `featlib` 模板库装配功能进 `base_prj` | `.agents/skills/assemble-feature/SKILL.md` |
| 从参考工程 / CHM 提取功能包进 `featlib` | `.agents/skills/extract-feature/SKILL.md` |
| 查阅 B&R 官方 API、mapp、IEC、硬件与错误码文档（若全局已安装） | `ashelp` |

---

## 3. 贝加莱工具链（`br-plc-toolchain`）工作流与安全边界

### 3.1 入口与接口选择

- **CLI 启动器**：
  ```powershell
  .\.agents\skills\br-plc-toolchain\scripts\plc-cli.cmd <subcommand> ... --json
  ```
  所有命令统一加 `--json` 并检查退出码：`0` 成功、`1` 运行/工具链错误、`2` 参数/配置错误、`3` 策略/授权拒绝、`4` 锁/保护/限流冲突、`5` 超时/PVI 不可达、`6` 本地 daemon 异常。
- **懒加载 Daemon**：CLI 自动维护本地 `127.0.0.1` daemon（复用 PVI 连接与 Trace/Download 状态，15 分钟空闲退出），可用 `daemon status|restart|stop` 管理，或传 `--no-daemon` 直连诊断。
- **接口选用原则**：
  1. 单次/批量查询与读写、构建、部署、日志、库管理 → 使用 `plc-cli.cmd`。
  2. 短时高频异步采样（最低 20 ms，≤128 变量） → 使用 `plc-cli trace start|status|read|stop`。
  3. 多步闭环逻辑编排与自动化回归测试 → 使用公开 SDK `from br_plc_toolchain import PviClient`（通过工具链 `.venv\Scripts\python.exe` 运行，见 `.agents/skills/br-plc-toolchain/references/local-toolchain.md`）。

### 3.2 标准开发验证闭环

1. **静态体检与环境校验**（开始前及每次改 `.pkg`/`.prg`/`Cpu.sw` 后）：
   - `plc-cli inspect -p base_prj --json`
   - `plc-cli validate -p base_prj -t arsim --json`、`plc-cli doctor -p base_prj -t arsim --json`
2. **官方库查找与添加**：
   - `plc-cli lib find -p base_prj --symbol <Symbol> --json`
   - `plc-cli lib plan -p base_prj --library <LibName> --json` → `plc-cli lib add -p base_prj --library <LibName> --execute --json`
   - *下游工程已知边界*：若 `lib plan`/`lib add` 返回 `project must stay inside repository root`（外置工具链对外部仓库的保护限制），用 `lib find` 确认官方库名后由人工在 AS 中添加，或在引入后立即执行 `plc-cli inspect -p base_prj --json` 校验。
3. **编译与 RUC 打包**：
   - `plc-cli build -p base_prj -t arsim --ruc --json`
4. **ARsim 启停或 RUC 下载**：
   - 新建/替换 ARsim：先查 `plc-cli arsim occupancy --json`（若 Windows 本机 PowerShell `ExecutionPolicy` 为 `Restricted` 导致 `arsim_occupancy.ps1` 报 `exit_code=1`，可用 `netstat -ano` 与 `plc-cli arsim list --json` 辅助核查端口占用），再 `plc-cli arsim provision -p base_prj -t arsim --execute --json`（仅替换同工程同目标受管实例时加 `--replace-existing`）；用 `arsim list|stop|restart|clean` 管理生命周期。
   - 增量更新目标：`plc-cli download check -p base_prj -t <target> --json` → 核对目标身份/告警 → `plc-cli download run -p base_prj -t <target> --request-id <id> --execute --json`。若超时或断连，**先查 `download result --request-id <id> --json` 确认状态再决定是否重试**。
5. **在线验证、日志检查与恢复**：
   - `runtime discover` → `runtime health` / `runtime tasks` → `runtime read` / `read-batch` / `write` / `write-batch --execute` → `logger read --mode aggregate --min-severity warning`。
   - 若 ARsim 或授权测试机进入 `SERVICE` 态，可用 `plc-cli runtime control -p base_prj -t <target> --action warmstart --execute --json` 恢复。

### 3.3 不可逾越的安全与隔离红线

- **严禁反射私有实现**：禁止导入、检查或调用 `tools.mcp_server.toolchain` 内部模块；只允许使用 `plc-cli.cmd`（或 `python -m br_plc_toolchain`）与 `from br_plc_toolchain import PviClient`。
- **严守策略与显式授权**：严格服从 `base_prj/br-auto-dev.json` 中的 `role`、`write_policy`、`write_blacklist` / `write_whitelist`。所有变更状态操作必须显式传 `-t <target>` 和 `--execute`。`production` 目标永久禁写、禁下载、禁重启。
- **零隐式授权**：绝不从 ARsim 权限推断实体 PLC 权限；绝不绕过失败的 `download check`；永久禁止读写 Safety 对象、Safety 日志、Safety 库及未授权物理 IO；禁止抢占或终止其他项目占用的 ARsim IP。

---

## 4. AS 工程结构、XML 变更与调度规范

1. **XML 分层维护规则**：
   - **添加官方标准库**：优先使用 `plc-cli lib plan / add --execute`，不要手拼库目录或手改 `Logical/Libraries/Package.pkg`。
   - **从 `featlib` 装配功能包**：必须走 `python featlib/tools/assemble.py <id> base_prj`（先演练再 `--apply`），不要手改目标 `Package.pkg` / `Cpu.sw`；查阅 `featlib` 时先读 `featlib/features/index.md` → 目标 `CARD.md`，严禁通读 `files/`。
   - **原生新建/改造业务控制包与任务**：允许按 AS XML Schema 最小化精准维护 `Package.pkg`、`.prg` 与 `base_prj/Physical/Config1/PC/Cpu.sw`，但**任何 XML 变更后必须立即执行 `plc-cli inspect -p base_prj --json`，确认 `integrity.ok == true` 且 `error_count == 0`**。
2. **系统级任务调度约定（`Cpu.sw`）**：
   - 遵循 `In（输入 IO 映射）→ Program（业务任务）→ Out（输出 IO 映射）` 挂载顺序；建议预留 `gSimEnable` 仿真旁路。
   - 任务按实时性需求分配至 `Cyclic #1 ~ #8`；任务内部全部超时/计时逻辑在 `_INIT` 中用 `RTInfo` 获取扫描周期，禁止硬编码周期数。
3. **构建产物与 Git 边界**：
   - 严禁手动编辑或提交 `base_prj/Binaries/`、`base_prj/Temp/`、`base_prj/AS/System/`、`base_prj/Diagnosis/`（保留 `.PVM`/`.tc` 外全部忽略）、`base_prj/.br-auto-dev/`，以及根目录忽略项 `featlib/`、`_featlib_backup/`。

---

## 5. 标准化功能块（V4.15）编码全局红线

> 状态机五步骨架、命令三模式、`ResetAllCmdAndFb()` 清场与代码模板见 `.agents/skills/create-fb/SKILL.md`。

1. **面向对象单一接口**：功能块封装为独立 Control Package，对外仅暴露一个全局控制结构体 `g<PkgName>Ctrl`（极简单标量场景除外）；调试变量严禁进入全局结构体。
2. **命名与长度硬限制**：
   - 控制包与任务用 Pascal 命名法；**任务名严格 ≤ 10 字符**；C/ST 同功能控制包名必须一致。
   - 前缀：`g` 全局、`p` 局部指针、`g...Obj (UDINT)` 全局句柄、`di/do/ai/ao` IO、`STEP_` 步常量、`_typ` 结构体后缀。
   - 全局配置常量必须带 `<PKG>_` 前缀；数组长度常量必须成对定义 `CONST` 与 `CONST_MINUS_ONE`（声明 `[0..CONST_MINUS_ONE]`，结构体数组改用成员数组 SoA 并置末尾）。
3. **库禁令**：禁止使用 `AsString` / `AsMath`，统一替换为 `AsBrStr` / `AsBrMath`；C 语言用 `strcpy/memcpy/memset/sin/cos` 时 `#include <string.h>` / `<math.h>`，且含 `<string.h>` 时**严禁变量命名为 `index`**。
4. **C（GCC 11.3）零警告与安全底线**：文件末尾保留换行；行首一律 Tab 缩进；无全角中文标点；指针转 `UDINT` 必须显式 `(UDINT)&...`；严禁对 `REAL` 调用 `abs()`；严禁有符号与无符号隐式比较；`switch` 每分支必有 `break` 且含 `default:`。

---

## 6. 交付与验证门槛

- **静态完整性**：`plc-cli inspect -p base_prj --json` 通过（`integrity.ok == true`，`error_count == 0`）。
- **编译验证**：`plc-cli build -p base_prj -t arsim --ruc --json` 通过，C 功能块追求零警告。
- **在线仿真验证（涉及逻辑/配置变更时）**：部署至 ARsim 并确认进入 `RUN`、`logger read --mode aggregate --min-severity warning` 无新增异常、核心接口经 PVI 读写 / `trace` / `PviClient` 验证；汇报时**分项**列出编译、部署、PVI/运行态、应用逻辑 4 类结果及局限。
- **规范自检**：新建/修改功能块必须完成 `.agents/skills/create-fb/SKILL.md` 全部自检项；涉及 `featlib` 变更必须通过 `python featlib/tools/check.py`。
