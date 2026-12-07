# 全局交付与验收索引（按日期倒序）

| 日期 | 任务单 | 等级 | 骨架 | 状态 | 摘要与证据 |
| --- | --- | --- | --- | --- | --- |
| 2026-12-07 | [002-✅-DemoScale与L3验证闭环.md](docs/tasks/002-✅-DemoScale与L3验证闭环.md) | L3 | 骨架 B | ✅ 完成 | 建成通用演示库 `DemoLib/DemoScale` + `DemoTest/ScaleTest`（`Cyclic#1`）与 `tests/test_demo_scale.py`；L2 `0 error / 0 warning`，L3 `arsim_slot2` 回归 **8/8 PASS**（含 20 ms Trace 与 Logger），证据见 `docs/evidence/l3-demo/` |
| 2026-12-07 | [001-✅-底座基线建立与规范治理落地.md](docs/tasks/001-✅-底座基线建立与规范治理落地.md) | L2 | 不适用 | ✅ 完成 | 统一 `.agents/skills/`（移除 `.codex/.cursor/.gemini` 重复拷贝，升级脱敏 `create-fb`）、建立 `AGENTS.md`/`CLAUDE.md`/`docs/spec/`/`docs/templates/`；L2 `inspect`/`validate`/`build --ruc` 全过（`0 error / 0 warning / 4 security risk`），证据见 `docs/evidence/l2-demo/build-summary.md` |
