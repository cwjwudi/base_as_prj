# 警告基线与工具豁免清单

> **定位**：记录 `base_prj` 存量构建基线与工具链已知环境豁免项。**基线是上限快照，不是目标值**；允许减少，禁止无理由增加。衍生业务项目可独立维护本文件而不改动通用规范。

## 1. 当前已批准基线

| 检查项 / 构建配置 | 命令 | 基线数值（Error / Warning / Security Risk） | 采样日期 | 依据任务 |
| --- | --- | --- | --- | --- |
| AS6 ARsim Build (`Config1`, `--ruc`) | `.\.agents\skills\br-plc-toolchain\scripts\plc-cli.cmd build -p base_prj -t arsim --ruc --json` | `0 error / 0 warning / 4 security risk`（804, 834, 835, 845） | 2026-12-07 | `001` |
| Static Inspect (`base_prj`) | `.\.agents\skills\br-plc-toolchain\scripts\plc-cli.cmd inspect -p base_prj --json` | `0 error / 0 warning`（`integrity.ok = true`） | 2026-12-07 | `001` |

## 2. 高风险阻断项（即使未超基线也阻断）
- 新增/修改文件中的**任意 warning**；
- 未初始化变量、空指针/越界风险、隐式截断、有符号/无符号混比、对 `REAL` 调用 `abs()`；
- `plc-cli inspect` 报告 `integrity.ok != true` 或任意 XML 断链。

## 3. 环境与工具豁免项
| 工具 / 提示 | 豁免原因 | 报告写法 |
| --- | --- | --- |
| AS6 仿真配置 Security Risk `804/834/835/845` | `Config1/PC_any` 仿真底座默认配置提示，非业务代码缺陷 | 归入基线（≤4），新增风险仍须排查 |
| AS6 `PC_any/AR000` RUC `error 511` 自动回退 | `br-plc-toolchain` 自动调用 `BR.AS.RUCPackageCreator.exe -C 1A4000.00` 生成 `RUCPackage.zip` | 注明 `ruc_fallback.ok = true` 即算通过 |
| `ClangTidy` | 当前环境未独立部署 | 报告中如实写“未执行（环境豁免）”，以 GCC 11.3 编译零警告门禁为准 |
| `plc-cli lib add` | 外置工具链对外部仓库存在 `project must stay inside repository root` 保护限制 | `lib find` 定位库名后人工在 AS 中引入并立即执行 `plc-cli inspect` 校验 |
| `plc-cli arsim occupancy` | 若本机 PowerShell `ExecutionPolicy` 受限导致脚本失败 | 用 `netstat -ano` + `plc-cli arsim list --json` 辅助核查并如实记录 |
| AS 授权提示 Warning 447 | 仿真/评估环境正常提示 | 报告中注明“环境提示豁免” |
