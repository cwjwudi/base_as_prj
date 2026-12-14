# L2 构建与静态检查摘要（`p000_base_as_prj` DEMO）

- **日期**：2026-12-07
- **工程**：`base_prj/base_prj.apj`（`Config1` / `PC_any` / AS `6.7.0.187` / AR `6.7.8` / GCC `11.3.0`）
- **包含 DEMO 模块**：`DemoLib/DemoScale`（ANSI-C 库）、`DemoTest/ScaleTest`（`Cyclic#1`）

## 实测结果

| 检查项 | 命令 | 实测结果 | 结论 |
| --- | --- | --- | --- |
| L1 静态完整性 | `plc-cli --no-daemon inspect -p base_prj --json` | `integrity.ok = true`，`0 error / 0 warning`，`total_tasks = 1`（`ScaleTest`） | ✅ 通过 |
| L2 环境校验 | `plc-cli --no-daemon validate -p base_prj -t arsim --json` | `7/7 checks passed`，`0 error / 0 warning` | ✅ 通过 |
| L2 构建 + RUC | `plc-cli --no-daemon build -p base_prj -t arsim --ruc --json` | `0 error / 0 warning / 4 security risk`（`804/834/835/845` 基线项），`ruc_fallback.ok = true` | ✅ 通过 |

## 备注
- 新增源码 `DemoScale.c` 与 `Main.c` 均 **0 error / 0 warning**。
- `PC_any/AR000` RUC `error 511` 自动回退由 `BR.AS.RUCPackageCreator.exe -C 1A4000.00` 生成 `RUCPackage.zip`，符合 `docs/spec/warning-baseline.md` 登记的豁免项。
