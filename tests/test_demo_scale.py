"""L3 Automated Regression Suite for DemoLib/DemoScale on ARsim via public PviClient SDK."""

from __future__ import annotations

import json
import math
import sys
import time
from pathlib import Path
from typing import Any

from br_plc_toolchain import PviClient

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "framework" / "scripts"))
from project_context import regression_args, verify_trace

ERR_NONE = 0
ERR_INVALID_RANGE = -1070000001
ERR_INVALID_OUT_LIMIT = -1070000002


def wait_cycles(plc: PviClient, min_cycles: int = 3, timeout_s: float = 2.0) -> int:
    start = int(plc.read("gScaleTest.CycleCount")["value"])
    target = start + min_cycles
    plc.wait_until("gScaleTest.CycleCount", lambda v: int(v) >= target, timeout_s=timeout_s, interval_s=0.02)
    return int(plc.read("gScaleTest.CycleCount")["value"])


def read_outputs(plc: PviClient) -> dict[str, Any]:
    names = [
        "gScaleTest.Active",
        "gScaleTest.UpdateDone",
        "gScaleTest.Error",
        "gScaleTest.StatusID",
        "gScaleTest.Output",
        "gScaleTest.Clamped",
        "gScaleTest.Update",
        "gScaleTest.CycleCount",
    ]
    res = plc.read_many(names)
    items = res.get("values", res)
    if isinstance(items, dict):
        return {k.split(".")[-1]: (v["value"] if isinstance(v, dict) and "value" in v else v) for k, v in items.items()}
    return {item["name"].split(".")[-1]: item["value"] for item in items}


def apply_update(plc: PviClient, par_writes: dict[str, Any], expect_ok: bool = True) -> dict[str, Any]:
    plc.write("gScaleTest.Update", False, execute=True)
    wait_cycles(plc, 2)
    if par_writes:
        plc.write_many(par_writes, execute=True)
        wait_cycles(plc, 2)
    plc.write("gScaleTest.Update", True, execute=True)
    wait_cycles(plc, 3)
    out_while_high = read_outputs(plc)
    if expect_ok:
        assert bool(out_while_high["Update"]) is True, "PLC must NOT self-clear caller Update input (C4)"
        assert bool(out_while_high["UpdateDone"]) is True, f"Expected UpdateDone=TRUE, got {out_while_high}"
    plc.write("gScaleTest.Update", False, execute=True)
    wait_cycles(plc, 3)
    out_after_fall = read_outputs(plc)
    assert bool(out_after_fall["UpdateDone"]) is False, f"UpdateDone must fall after Update=FALSE, got {out_after_fall}"
    return out_after_fall


def assert_close(actual: float, expected: float, tol: float = 1e-3, label: str = "") -> None:
    if not math.isclose(float(actual), float(expected), rel_tol=0.0, abs_tol=tol):
        raise AssertionError(f"{label}: actual={actual}, expected={expected}, tol={tol}")


def main() -> int:
    project, target_name, evidence = regression_args("demo_scale")
    results: list[dict[str, Any]] = []

    def run_case(name: str, fn) -> None:
        t0 = time.perf_counter()
        try:
            detail = fn()
            results.append({"case": name, "status": "PASS", "elapsed_ms": round((time.perf_counter() - t0) * 1000, 1), "detail": detail})
            print(f"[PASS] {name}: {detail}")
        except Exception as exc:
            results.append({"case": name, "status": "FAIL", "elapsed_ms": round((time.perf_counter() - t0) * 1000, 1), "error": str(exc)})
            print(f"[FAIL] {name}: {exc}")

    with PviClient.from_project(project, target=target_name) as plc:
        plc.discover()
        wait_cycles(plc, 3)

        def tc01() -> str:
            plc.write_many({"gScaleTest.Enable": False, "gScaleTest.Update": False}, execute=True)
            wait_cycles(plc, 3)
            out = read_outputs(plc)
            assert not out["Active"] and not out["Error"] and not out["UpdateDone"] and not out["Clamped"]
            assert int(out["StatusID"]) == ERR_NONE
            assert_close(out["Output"], 0.0, label="Disabled Output")
            return "All outputs strictly zero when Enable=FALSE"

        def tc02() -> str:
            plc.write_many({
                "gScaleTest.Parameters.InMin": 0.0,
                "gScaleTest.Parameters.InMax": 100.0,
                "gScaleTest.Parameters.OutMin": 0.0,
                "gScaleTest.Parameters.OutMax": 10.0,
                "gScaleTest.Parameters.ClampEnable": True,
                "gScaleTest.Input": 50.0,
                "gScaleTest.Enable": True,
            }, execute=True)
            wait_cycles(plc, 3)
            out = read_outputs(plc)
            assert out["Active"] and not out["Error"] and not out["Clamped"] and int(out["StatusID"]) == ERR_NONE
            assert_close(out["Output"], 5.0, label="Midpoint Output")
            return f"Input=50.0 -> Output={out['Output']:.3f}, Clamped={out['Clamped']}"

        def tc03() -> str:
            plc.write("gScaleTest.Input", -25.0, execute=True)
            wait_cycles(plc, 3)
            low_out = read_outputs(plc)
            assert low_out["Clamped"] and not low_out["Error"]
            assert_close(low_out["Output"], 0.0, label="Low Clamp")

            plc.write("gScaleTest.Input", 150.0, execute=True)
            wait_cycles(plc, 3)
            hi_out = read_outputs(plc)
            assert hi_out["Clamped"] and not hi_out["Error"]
            assert_close(hi_out["Output"], 10.0, label="High Clamp")
            return f"Low={low_out['Output']:.2f}(clamped), High={hi_out['Output']:.2f}(clamped)"

        def tc04() -> str:
            apply_update(plc, {"gScaleTest.Parameters.ClampEnable": False}, expect_ok=True)
            plc.write("gScaleTest.Input", 150.0, execute=True)
            wait_cycles(plc, 3)
            out = read_outputs(plc)
            assert out["Active"] and not out["Clamped"] and not out["Error"]
            assert_close(out["Output"], 15.0, label="Extrapolated Output")
            return f"ClampEnable=FALSE: Input=150.0 -> Output={out['Output']:.3f}"

        def tc05() -> str:
            plc.write("gScaleTest.Input", 50.0, execute=True)
            # Modify OutMax WITHOUT Update edge -> must NOT take effect (C3)
            plc.write("gScaleTest.Parameters.OutMax", 20.0, execute=True)
            wait_cycles(plc, 3)
            before = read_outputs(plc)
            assert_close(before["Output"], 5.0, label="Before Update edge")

            # Trigger Update rising edge -> latches OutMax=20.0 and holds UpdateDone (C3/C4)
            after = apply_update(plc, {}, expect_ok=True)
            assert_close(after["Output"], 10.0, label="After Update edge")
            return f"Latched on edge: Output {before['Output']:.2f} -> {after['Output']:.2f}, UpdateDone held until fall"

        def tc06() -> str:
            out = apply_update(plc, {
                "gScaleTest.Parameters.InMin": 100.0,
                "gScaleTest.Parameters.InMax": 100.0,
            }, expect_ok=False)
            assert out["Error"] and not out["Active"] and int(out["StatusID"]) == ERR_INVALID_RANGE
            return f"InMax<=InMin rejected with StatusID={out['StatusID']}"

        def tc07() -> str:
            out_err = apply_update(plc, {
                "gScaleTest.Parameters.InMin": 0.0,
                "gScaleTest.Parameters.InMax": 100.0,
                "gScaleTest.Parameters.OutMin": 10.0,
                "gScaleTest.Parameters.OutMax": 5.0,
                "gScaleTest.Parameters.ClampEnable": True,
            }, expect_ok=False)
            assert out_err["Error"] and not out_err["Active"] and int(out_err["StatusID"]) == ERR_INVALID_OUT_LIMIT

            out_rec = apply_update(plc, {
                "gScaleTest.Parameters.OutMin": 0.0,
                "gScaleTest.Parameters.OutMax": 10.0,
                "gScaleTest.Parameters.ClampEnable": True,
            }, expect_ok=True)
            assert out_rec["Active"] and not out_rec["Error"] and int(out_rec["StatusID"]) == ERR_NONE
            return f"Fault {out_err['StatusID']} latched and recovered cleanly on valid Update"

        def tc08() -> str:
            plc.write("gScaleTest.Input", 0.0, execute=True)
            wait_cycles(plc, 3)
            trace = plc.start_trace(
                ["gScaleTest.Input", "gScaleTest.Output"],
                duration_seconds=5,
                interval_ms=20,
            )
            try:
                for val in (25.0, 50.0, 75.0, 100.0):
                    plc.write("gScaleTest.Input", val, execute=True)
                    wait_cycles(plc, 2)
            finally:
                summary = plc.stop_trace(trace["trace_id"])
            data = plc.read_trace(trace["trace_id"], max_samples=500)
            samples = data.get("samples", [])
            assert len(samples) >= 5, f"Too few trace samples: {len(samples)}"

            def extract_output(sample: Any) -> float:
                if isinstance(sample, dict):
                    vals = sample.get("values", sample)
                    if isinstance(vals, dict):
                        return float(vals["gScaleTest.Output"])
                    return float(vals[1])
                if isinstance(sample, list):
                    return float(sample[2] if len(sample) >= 3 else sample[1])
                raise TypeError(f"Unsupported sample shape: {type(sample)} {sample}")

            first_y = extract_output(samples[0])
            last_y = extract_output(samples[-1])
            assert last_y > first_y, f"Expected increasing Output, got {first_y} -> {last_y}"
            trace_out = evidence / "scale_sweep_trace.json"
            trace_out.write_text(
                json.dumps({"summary": summary, "sample_count": len(samples), "first": samples[0], "last": samples[-1]}, indent=2),
                encoding="utf-8",
            )
            verify_trace(summary, 20, max_dropped=None)  # Functional sweep, no timing SLA.
            return (f"Captured {len(samples)} samples, requested 20 ms, "
                    f"last interval {summary['actual_interval_ms']} ms, "
                    f"dropped {summary['dropped_samples']}, output {first_y:.2f} -> {last_y:.2f}")

        for name, fn in [
            ("TC01_DisabledOutputsZero", tc01),
            ("TC02_BasicLinearScale", tc02),
            ("TC03_ClampEnabledHighLow", tc03),
            ("TC04_ClampDisabledExtrapolate", tc04),
            ("TC05_UpdateLatchAndHoldHandshake", tc05),
            ("TC06_InvalidInputRangeError", tc06),
            ("TC07_InvalidOutputClampRangeErrorAndRecovery", tc07),
            ("TC08_TraceSweepCapture", tc08),
        ]:
            run_case(name, fn)

    passed = sum(1 for r in results if r["status"] == "PASS")
    failed = sum(1 for r in results if r["status"] == "FAIL")
    report = {"total": len(results), "passed": passed, "failed": failed, "results": results}
    (evidence / "regression_report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nSUMMARY: {passed}/{len(results)} PASSED, {failed} FAILED")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
