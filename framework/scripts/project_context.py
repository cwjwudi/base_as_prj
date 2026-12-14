"""Offline project discovery and shared ARsim regression argument checks."""
import argparse
import json
import os
import re
from datetime import datetime
from ipaddress import ip_address
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
IGNORE = {".git", ".agents", ".venv", "customer", "framework", "delivery", "tests",
          "binaries", "temp", "diagnosis", "upgrades", "node_modules", ".br-auto-dev"}


def discover(root):
    for folder, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d.lower() not in IGNORE and
                   not (Path(folder) / d).is_symlink() and
                   not getattr(Path(folder) / d, "is_junction", lambda: False)()]
        for name in files:
            if name.lower().endswith(".apj"):
                yield Path(folder) / name


def resolve_project(project=None, root=ROOT):
    root = root.resolve()
    if project:
        selected = (root / project).resolve()
        if not selected.is_relative_to(root):
            raise ValueError("Project must be inside the workspace")
        candidates = list(selected.glob("*.apj")) if selected.is_dir() else [selected]
    else:
        candidates = sorted(discover(root))
    if len(candidates) != 1:
        raise ValueError(f"Expected one .apj, found {len(candidates)}. "
                         f"Use --project <relative .apj>: {candidates}")
    apj = candidates[0].resolve()
    if not apj.is_relative_to(root) or apj.suffix.lower() != ".apj" or not apj.is_file():
        raise ValueError(f"Invalid AS project: {apj}")
    config = apj.parent / "br-auto-dev.json"
    if config.exists():
        settings = json.loads(config.read_text(encoding="utf-8-sig"))
        configured = settings.get("project_path")
        if not configured or (apj.parent / configured).resolve() != apj:
            raise ValueError(f"project_path in {config} must identify {apj.name}")
    return apj


def simulation(project, target):
    config = project.parent / "br-auto-dev.json"
    settings = json.loads(config.read_text(encoding="utf-8-sig"))
    entry = settings["targets"][target]
    address = ip_address(entry["ip"])
    if entry.get("role") != "arsim" or address.version != 4 or not address.is_loopback:
        raise ValueError("Regression requires a configured loopback ARsim target")
    if address == ip_address("127.0.0.1"):
        raise ValueError("127.0.0.1 is reserved for manual AS simulation; use 127.0.0.2 or higher")
    return entry


def regression_args(name):
    parser = argparse.ArgumentParser(description="Test an owned, running ARsim instance")
    parser.add_argument("target", help="Explicit provisioned ARsim target")
    parser.add_argument("--project", help="Workspace-relative .apj")
    parser.add_argument("--batch", default=f"{name}-{datetime.now():%Y%m%d-%H%M%S-%f}")
    args = parser.parse_args()
    if not __debug__:
        parser.error("Python assertions must be enabled")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", args.batch) or Path(args.batch).is_reserved():
        parser.error("Expected an alphanumeric batch ID with optional dashes or underscores")
    try:
        project = resolve_project(args.project)
        simulation(project, args.target)
    except (KeyError, ValueError, OSError) as exc:
        parser.error(str(exc))
    evidence = ROOT / "delivery" / "evidence" / args.batch
    evidence.mkdir(parents=True, exist_ok=True)
    if any(
        (evidence / file).exists() for file in
        ("scenario_summary.json", "regression_report.json", "scale_sweep_trace.json")
    ):
        parser.error("Existing regression evidence. Choose a new --batch")
    return project, args.target, evidence


def verify_trace(trace, interval_ms, max_dropped):
    if (not trace or not trace.get("ok") or trace.get("stop_error")
            or trace.get("state") not in {"stopped", "completed"}
            or trace.get("error_count") != 0 or trace.get("error_code")
            or trace.get("requested_interval_ms") != interval_ms
            or trace.get("sample_count", 0) < 2
            or not trace.get("actual_interval_ms")
            or not isinstance(trace.get("dropped_samples"), int)
            or (max_dropped is not None and trace["dropped_samples"] > max_dropped)):
        raise RuntimeError(f"Trace incomplete or outside approved thresholds: {trace}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", help="Workspace-relative AS folder or .apj")
    args = parser.parse_args()
    try:
        chosen = resolve_project(args.project)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(chosen.relative_to(ROOT).as_posix())
