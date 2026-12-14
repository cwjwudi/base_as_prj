# 项目识别与验收

从客户仓库根目录开始。先读 AGENTS.md 和相关客户资料。L0 只读，不启动工具服务。常规开发先确认方案，自动执行仅适用用户要求开发且已勾选自动执行的完整规格。

## 识别工程

```powershell
$apj = plc-python -B framework/scripts/project_context.py
if ($LASTEXITCODE -ne 0 -or !$apj) { throw 'Select an AS project' }
```

识别范围含仓库根目录和子目录，跳过资料区、框架、交付区及构建产物。找不到或存在多个 .apj 时，请依据用户明确选择添加 `--project 'Machine/Line.apj'`，不得默认选第一个。工具链配置必须位于所选 .apj 旁且 project_path 一致。缺配置时可做静态识别，禁止猜测地址、写策略或部署。

## L1 静态检查

```powershell
plc-cli inspect -p $apj --json
```

要求退出码为 0，结果 ok、integrity.checked 和 integrity.ok 均为 true，integrity.error_count 为 0。核对 hardware.cpu_sw 和实际任务类。每次改动 .pkg、.prg、Cpu.sw 都要重查。

## L2 构建

从所选工程的 br-auto-dev.json 读取明确的仿真目标 `$target`。仅对 `role` 为 `arsim` 且 IP 从 `127.0.0.2` 起的本地回环目标运行下列流程（`127.0.0.1` 保留给工程师在 AS 内手动仿真）。每步独立检查退出码和 JSON 的 ok，失败立即停止。

```powershell
plc-cli validate -p $apj -t $target --json
plc-cli build -p $apj -t $target --ruc --json
```

构建错误为零、变更文件警告为零，按项目基线核查总量和环境豁免。将结果及实际版本写入批次目录的 build-summary.md。

## L3 仿真

1. 从配置筛出 `127.0.0.2` 起的本地 ARsim 回环地址（严禁使用 `127.0.0.1`，默认按 `arsim_slot2`~`arsim_slot11` 共 10 个槽位规划，参考模板见 `framework/templates/br-auto-dev.example.json`），使用 `plc-cli arsim occupancy -p $apj --addresses $addresses --json` 查询。仅选配置与返回结果均匹配的 free 槽。结果不清晰或无空位则停止。free 不代表预留。
2. **同一 PowerShell 会话**内用 try/finally 完成部署、测试、日志和清理。部署用 `plc-cli arsim provision -p $apj -t $slot --readiness run --execute --json`。不强制替换。必须确认退出码、ok、目标、RUN 和本次 run_id，部署失败禁止继续测试。若已生成实例但未就绪，先核实归属再释放。
3. 在该会话调用 `plc-python tests/test_<fb>.py $slot --project $apj --batch $batch`。立即保存退出码。检查每个业务断言、恢复结果、Trace 启停、样本数、丢点和规格要求。actual_interval_ms 仅为末次间隔，性能指标按原始时间戳统计。测试脚本直接运行仅适用于已确认由本次任务占用的仿真实例。
4. 对已核实实例，测试失败也要采集 `plc-cli logger read -p $apj -t $slot --mode aggregate --min-severity warning --json`，保存 logger_snapshot.json，核查业务告警，严禁 Safety 日志。保留测试失败状态。
5. finally 中仅在所有权已确认时执行 `plc-cli arsim stop -p $apj -t $slot --run-id $runId --execute --json`。确认本实例释放。严禁只按 IP 停机。任何步骤失败或证据缺失须明确记录，清理成功不能抵消先前失败。

## 归档与硬件边界

批次建议采用 `任务号-日期-序号`，如 `003-2026-12-14-01`。每次重测换新批次。路径统一为 `delivery/evidence/<批次>/` 与 `delivery/reports/<批次>.md`。关联任务单和 todo.md。历史演示保留原目录。L4 先审批 [决策单](../templates/decision-gate.md)，仅限获准测试硬件。生产目标永久禁写、禁下载、禁重启。
