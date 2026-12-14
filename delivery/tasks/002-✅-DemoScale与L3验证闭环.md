# ✅ DemoScale 与 L3 验证闭环

> **日期**：2026-12-07
>
> **依据**：遵循 `AGENTS.md`、`framework/standards/plc-command-status-design-guide.md`、`framework/standards/coding-spec.md`
>
> **范围**：新建通用 ANSI-C 示例库 `DemoLib/DemoScale` 与 L3 测试控制包 `DemoTest/ScaleTest`（挂载 `Cyclic#1`）；在 `br-auto-dev.json` 新增隔离槽位 `arsim_slot2 (127.0.0.2)`；编写 `tests/test_demo_scale.py` 并跑通 L1/L2/L3 全闭环。
>
> **非范围**：不涉及实物 PLC 下载（L4）与特定行业工艺。
>
> **验收等级**：**L3**（选定骨架：**B（无副作用流水线）+ 单一出口**）

---

## 1. 结论摘要

1. 建成通用演示库 `DemoLib/DemoScale`（线性缩放 + 限幅开关），完整落实 `C1–C5`、`B1`、`B4` 规范契约：`Enable=FALSE` 输出全清零、`Update` 沿锁存参数并保持 `UpdateDone` 至输入回落（接收方绝不私自清零调用方输入）、非法参数精确锁存 32 位 `StatusID`。
2. 跑通 `inspect` → `validate` → `build --ruc` → `arsim_slot2` 部署 → `tests/test_demo_scale.py`（**8/8 PASS** + Trace（请求 20 ms））→ `logger read` → `arsim stop` 全闭环。

## 2. 变更清单

| 文件 / 模块 | 变更内容 | 对应规范 |
| --- | --- | --- |
| `base_prj/Logical/Libraries/DemoLib/*` | 新建 `ANSIC.lby`、`DemoLib.var/.typ/.fun`、`DemoScale.c` | `N1`, `B1`, `B4`, `C1–C5` |
| `base_prj/Logical/DemoTest/*` | 新建测试控制包与 `ScaleTest` 任务（9 字符 ≤10），暴露单一 `gScaleTest` 接口 | `N2`, `B2` |
| `base_prj/Logical/Package.pkg`, `Libraries/Package.pkg`, `Physical/Config1/PC/Cpu.sw` | 注册 `DemoLib` 与 `ScaleTest`（`Cyclic#1`） | `B6` |
| `base_prj/br-auto-dev.json` | 新增隔离仿真目标 `arsim_slot2 (127.0.0.2)` | 安全红线（零抢占） |
| `tests/test_demo_scale.py`、`delivery/evidence/l3-demo/*` | 编写可复用回归脚本并归档 `regression_report.json`、`scale_sweep_trace.json`、`logger_snapshot.json` | `A3` |

## 3. 验收证据（运行实测）

| 检查项 | 命令 / 环境 | 实测结果 | 结论 |
| --- | --- | --- | --- |
| L1 XML 完整性 | `plc-cli --no-daemon inspect -p base_prj --json` | `integrity.ok = true`, `0 error / 0 warning` | ✅ 通过 |
| L2 全量构建 + RUC | `plc-cli --no-daemon build -p base_prj -t arsim --ruc --json` | `0 error / 0 warning / 4 security risk`（`ruc_fallback.ok = true`） | ✅ 通过 |
| L3 `PviClient` 回归 | `tests/test_demo_scale.py arsim_slot2` | **`8/8 PASSED, 0 FAILED`**（含 Trace（请求 20 ms，末次间隔 125 ms，丢 31 点） 12 样本 `Output: 0.00 -> 10.00`） | ✅ 通过 |
| L3 Logger 检查 | `plc-cli --no-daemon logger read --mode aggregate --min-severity warning` | `User/$arlogusr` 0 告警，`Fieldbus/$fieldbus` 0 告警，`System/$arlogsys` 仅首次 hwd 提示 `30028` | ✅ 通过 |
| ARsim 清理 | `plc-cli --no-daemon arsim stop -p base_prj -t arsim_slot2 --execute` | `port_11169_released = true`, `127.0.0.2` 恢复 `free` | ✅ 通过 |

## 4. 未执行项与收口

- **未执行项**：`ClangTidy`（未部署，环境豁免）；L4 实物硬件切换（不适用）。
- 静态门禁、运行实测与 `todo.md` 索引均已完成。
