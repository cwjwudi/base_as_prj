# 实测证据

新任务按 `<批次>/` 归档。L1 保留检查结果，L2 增加构建摘要，L3 增加场景报告、Trace、Logger 和实例释放结果。原始数据与验收结论分别保存。

历史 [L2 构建](l2-demo/build-summary.md) 和 [L3 回归](l3-demo/regression_report.json) 保留原名。[原始 Trace 摘要](l3-demo/scale_sweep_trace.json) 中 20 ms 为请求周期，actual_interval_ms 为 125 ms，丢 31 点，不能作为 20 ms 采样性能达标的证明。
