---
name: br-plc-toolchain
description: 使用全局 br_device_autodev 执行 B&R 工程检查、构建、ARsim、下载、PVI、Trace 和 Logger 操作。先加载当前安装的上游技能。
---

# PLC 工具链入口

本文件只负责定位。执行工具链任务前，在项目根目录运行以下 PowerShell，读取当前全局工具链的完整 Skill。按需从同一目录读取 references。上游由工具链维护，项目不固定版本。

```powershell
$skill = plc-python -B framework/scripts/toolchain_skill.py
if ($LASTEXITCODE -ne 0) { throw 'Toolchain skill unavailable' }
Get-Content -LiteralPath (Join-Path $skill 'SKILL.md') -Encoding UTF8
```

遵守项目 AGENTS.md 与 framework/workflows/verification.md。将上游的仓库内启动器和虚拟环境示例映射为全局 plc-cli 和 plc-python。示例文件位于工具仓库。项目参数来自所选 .apj 和同目录 br-auto-dev.json。不可猜测目标、操作生产或 Safety、抢占仿真槽位或导入工具私有实现。
