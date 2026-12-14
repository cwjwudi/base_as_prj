"""Standard L3 Function Block Regression Template (PviClient + ScenarioRunner).

Usage:
    plc-python tests/test_<fb_name>.py target_name [--project path.apj] [--batch id]

Copy this template for each new FB and fill in:
  1. PREFIX (global test bench struct, e.g. 'gFltTest')
  2. OUTPUT_FIELDS / TRACE_VARS / ERR_* constants
  3. Business test steps in main() and the required trace thresholds
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from typing import Any

from br_plc_toolchain import PviClient, ScenarioRunner

REPO_ROOT = Path(__file__).resolve().parents[1]
if REPO_ROOT.name == "framework" and Path(__file__).parent.name == "testing":
    REPO_ROOT = REPO_ROOT.parent
sys.path.insert(0, str(REPO_ROOT / "framework" / "scripts"))
from project_context import regression_args, verify_trace

# --- Customize per Function Block ---
FB_NAME = "example_fb"
PREFIX = "gFbTest"
ERR_NONE = 0
TRACE_VARS = [
    f"{PREFIX}.Input",
    f"{PREFIX}.Output",
    f"{PREFIX}.Active",
    f"{PREFIX}.Error",
    f"{PREFIX}.StatusID",
]
TRACE_INTERVAL_MS = 20
MAX_DROPPED = 0  # Set according to the approved specification.


def wait_cycles(plc: PviClient, min_cycles: int = 3, timeout_s: float = 2.0) -> int:
    start = int(plc.read(f"{PREFIX}.CycleCount")["value"])
    target = start + min_cycles
    plc.wait_until(
        f"{PREFIX}.CycleCount",
        lambda v: int(v) >= target,
        timeout_s=timeout_s,
        interval_s=0.02,
    )
    return int(plc.read(f"{PREFIX}.CycleCount")["value"])


def read_fields(plc: PviClient, fields: list[str]) -> dict[str, Any]:
    names = [f"{PREFIX}.{f}" for f in fields]
    res = plc.read_many(names)
    items = res.get("values", res)
    if isinstance(items, dict):
        return {
            k.split(".")[-1]: (v["value"] if isinstance(v, dict) and "value" in v else v)
            for k, v in items.items()
        }
    return {item["name"].split(".")[-1]: item["value"] for item in items}


def assert_close(actual: float, expected: float, tol: float = 1e-3, label: str = "") -> None:
    if not math.isclose(float(actual), float(expected), rel_tol=0.0, abs_tol=tol):
        raise AssertionError(f"{label}: actual={actual}, expected={expected}, tol={tol}")


# --- Reusable Coding-Spec Compliance Checks (C1-C6) ---
def check_disabled_outputs_zero(plc: PviClient, data_outputs: list[str]) -> None:
    plc.write_many(
        {f"{PREFIX}.Enable": False, f"{PREFIX}.Update": False, f"{PREFIX}.Reset": False},
        execute=True,
    )
    wait_cycles(plc, 3)
    out = read_fields(plc, ["Active", "UpdateDone", "Error", "StatusID", *data_outputs])
    assert not out["Active"], f"Active must be FALSE when disabled: {out}"
    assert not out["UpdateDone"], f"UpdateDone must be FALSE when disabled: {out}"
    assert not out["Error"], f"Error must be FALSE when disabled: {out}"
    assert int(out["StatusID"]) == ERR_NONE, f"StatusID must be 0 when disabled: {out}"
    for key in data_outputs:
        assert_close(out[key], 0.0, tol=1e-6, label=f"Disabled {key}")


def apply_update_and_verify_c4(
    plc: PviClient, par_writes: dict[str, Any], expect_ok: bool = True
) -> dict[str, Any]:
    """Verify Update edge latching and C4 (PLC must never self-clear caller Update)."""
    plc.write(f"{PREFIX}.Update", False, execute=True)
    wait_cycles(plc, 2)
    if par_writes:
        plc.write_many(par_writes, execute=True)
        wait_cycles(plc, 2)
    plc.write(f"{PREFIX}.Update", True, execute=True)
    wait_cycles(plc, 3)
    while_high = read_fields(plc, ["Active", "Update", "UpdateDone", "Error", "StatusID"])
    assert bool(while_high["Update"]) is True, "C4 violation: PLC self-cleared caller Update input"
    if expect_ok:
        assert bool(while_high["UpdateDone"]) is True, f"Expected UpdateDone=TRUE, got {while_high}"
        assert not bool(while_high["Error"]), f"Unexpected Error on valid Update: {while_high}"
    plc.write(f"{PREFIX}.Update", False, execute=True)
    wait_cycles(plc, 3)
    after_fall = read_fields(plc, ["Active", "Update", "UpdateDone", "Error", "StatusID"])
    assert bool(after_fall["UpdateDone"]) is False, f"UpdateDone must fall after Update=FALSE: {after_fall}"
    return after_fall


def apply_reset_and_verify_c4(plc: PviClient) -> dict[str, Any]:
    """Verify Reset clears Error and C4 (PLC must never self-clear caller Reset)."""
    plc.write(f"{PREFIX}.Reset", False, execute=True)
    wait_cycles(plc, 2)
    plc.write(f"{PREFIX}.Reset", True, execute=True)
    wait_cycles(plc, 3)
    while_high = read_fields(plc, ["Reset", "Error", "StatusID", "Active"])
    assert bool(while_high["Reset"]) is True, "C4 violation: PLC self-cleared caller Reset input"
    assert not bool(while_high["Error"]), f"Error did not clear on Reset edge: {while_high}"
    assert int(while_high["StatusID"]) == ERR_NONE, f"StatusID did not clear on Reset edge: {while_high}"
    plc.write(f"{PREFIX}.Reset", False, execute=True)
    wait_cycles(plc, 2)
    return read_fields(plc, ["Active", "Error", "StatusID"])


def main() -> int:
    if FB_NAME == "example_fb":
        raise SystemExit("Copy to tests/ and implement the approved cases first")
    project, target_name, evidence = regression_args(FB_NAME)

    with PviClient.from_project(project, target=target_name) as plc:
        plc.discover()
        wait_cycles(plc, 3)

        runner = ScenarioRunner(
            plc,
            name=f"{FB_NAME}_l3_regression",
            report_dir=str(evidence),
            trace_variables=TRACE_VARS,
            # Default 20 ms avoids drop bursts during concurrent PVI read/write;
            # use a dedicated short window for 5~10 ms or CoTrace for 1 ms hard real-time.
            trace_interval_ms=TRACE_INTERVAL_MS,
            auto_logger_on_fail=True,
            auto_restore=True,
        )

        with runner.run() as ctx:
            def disable_test_bench():
                commands = {f"{PREFIX}.{field}": False for field in ("Enable", "Update", "Reset")}
                result = plc.write_many(commands, execute=True)
                if not result.get("ok"):
                    raise RuntimeError(f"Failed to disable test bench: {result}")

            ctx.on_cleanup(disable_test_bench, name="disable_test_bench")

            ctx.step("tc01_disabled_outputs_zero", lambda: check_disabled_outputs_zero(plc, ["Output"]))
            # Add business test steps here:
            # ctx.step("tc_b01_nominal", lambda: ...)

        assert runner.last_report is not None
        summary_path = evidence / "scenario_summary.json"
        summary_path.write_text(json.dumps(runner.last_report, indent=2, ensure_ascii=False), encoding="utf-8")
        report = runner.last_report
        if not report.get("ok") or not report.get("restore_ok"):
            raise RuntimeError(f"Scenario or cleanup failed: {summary_path}")
        if TRACE_VARS:
            verify_trace(report.get("trace"), TRACE_INTERVAL_MS, MAX_DROPPED)
        print(f"Scenario PASS: {runner.last_report.get('markdown_report_path', summary_path)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
