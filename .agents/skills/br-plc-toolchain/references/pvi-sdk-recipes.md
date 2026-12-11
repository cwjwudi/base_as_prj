# PviClient Python SDK Recipes

Use the public `PviClient` SDK when a workflow requires multi-step closed-loop orchestration (*write command -> wait condition -> staged high-density tracing -> transition assertions*), >128 variable reads, or automated regression scripts.

Run scripts with the globally installed `plc-python` command (e.g. `plc-python tests\test_demo_scale.py`; see `references/local-toolchain.md`).

## Standard Closed-Loop Template

```python
from br_plc_toolchain import PviClient

with PviClient.from_project(r"C:\path\to\project", target="arsim") as plc:
    plc.discover()
    trace = plc.start_trace(["Main:eState", "gAlive"], duration_seconds=10, interval_ms=20)
    plc.write("Main:bStart", True, execute=True)
    plc.wait_until("Main:eState", lambda v: v == 3, timeout_s=5.0, interval_s=0.05)
    summary = plc.stop_trace(trace["trace_id"])
    data = plc.read_trace(trace["trace_id"], max_samples=1000)
    print(summary["trace_file"], summary["actual_interval_ms"], summary["dropped_samples"])
```

## Large Snapshots & Batch Writes

- **>128 variables**: `plc.read_chunked(variables)` or `plc.read_many(variables, chunked=True)`.
- **Structure expansion & snapshot**: `plc.expand_variable("Main:stCtrl", max_depth=3)` or `plc.read_structure("Main:stCtrl")`.
- **Policy-checked batch writes**: `plc.write_many({"Main:bStart": True, "Main:nSpeed": 1200}, execute=True)` — runs preflight `RuntimePolicy` checks on every item before writing and performs unified readback verification.
- **Controlled restart**: `plc.restart(mode="warm", execute=True)` (blocked on `production`).

## High-Frequency Tracing & Official CoTrace

- **PVI Trace (`>=5 ms`, up to 128 vars)**: pass `sampling_mode="auto"` (default; selects ANSL `cyclic_push` for `<=50 ms` with `>=4` vars, and Win32 `hEvent` async C-API batch read otherwise), or explicitly `"cyclic_push"`, `"async_batch"`, `"polling_fast"`.
- **Official B&R `CoTrace` (`CoTraceClient`)**: for `1 ms` / `400 us` hard real-time recording, triggers, and ACOPOS ParIDs when `CoTraceAgent` (upstream `docs/examples/cotrace_agent/`) is deployed:
  ```python
  from br_plc_toolchain import CoTraceClient, CoTraceSpec, PviClient

  with PviClient.from_project(r"C:\path\to\project", target="arsim") as plc:
      ct = CoTraceClient(plc)
      spec = CoTraceSpec(
          data_points=["gPos", "Main:gVel"],
          duration_seconds=1.0,
          sample_time_seconds=0.001,
          pv_task_class=1,
          file_device="USER",
          file_name="cli_trace",
      )
      res = ct.run(spec, execute=True, local_user_dir=r"C:\path\to\runtime\USER")
      print(res["csv_path"], res["parsed"]["interval_p50_ms"])
  ```
- **Continuous `<=1 ms` PLC Ring Buffer (`RingBufferCollector`)**: pair upstream `docs/examples/plc_ring_buffer_template.st` with `plc.collect_ring_buffer(RingBufferSpec(...), duration_seconds=60, poll_interval_ms=50)` for multi-minute/hour lossless streaming.
- **Reusable Regression Scenarios**: use `from br_plc_toolchain import ScenarioRunner` (auto-trace, auto-logger snapshot on failure, `finally` variable restore, JSON + Markdown reports).

## Post-Mortem Trace Analysis (`var/traces/*.jsonl`)

For large traces, inspect `summary["trace_file"]` directly with a read-only Python script:
- Line 1 is a JSON header (`kind == "header"`, containing `variables`, `types`, `requested_interval_ms`, `started_at`).
- Subsequent lines are sample records (`t_ms`, `values` aligned to `variables`) suitable for computing state transition timelines, dropped-sample intervals, and timing jitter.

## Isolation Reminder

- A standalone `PviClient` script owns its own persistent PVI worker and closes it automatically when exiting `with PviClient...:` — it does **not** share in-memory handles with the CLI daemon or MCP server.
- **Never** import private internals from `tools.mcp_server.toolchain`.
