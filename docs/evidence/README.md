# 实测证据归档目录（`docs/evidence/`）

本目录用于归档 L2（编译构建）与 L3（ARsim 自动化回归 / Trace / Logger）的**只读实测产物**，与顶层可重复执行的测试脚本目录 `tests/` 职责分离。

## 目录约定
- `l2-YYYY-MM-DD/` 或 `l2-demo/`：构建摘要（`build-summary.md`），记录 `inspect`、`validate`、`build --ruc` 的实测数据与基线比对。
- `l3-YYYY-MM-DD/` 或 `l3-demo/`：在线仿真回归报告（`regression_report.json`）、Trace 采样数据（`*_trace.json`）、Logger 快照（`logger_snapshot.json`）。
