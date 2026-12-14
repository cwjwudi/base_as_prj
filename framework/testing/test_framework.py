"""Offline framework checks. Run with plc-python -B framework/testing/test_framework.py."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "framework" / "scripts"))
from project_context import resolve_project, simulation, verify_trace


class FrameworkTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="as_framework_")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()

    def put(self, name, data="customer-owned"):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(data, encoding="utf-8")
        return path

    def sync(self, *options):
        cmd = ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
               str(ROOT / "framework/scripts/sync-framework.ps1"), "-Targets", str(self.root), *options]
        result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        self.assertEqual(result.returncode, 0, result.stdout.decode(errors="replace"))
        return result.stdout

    def test_custom_project(self):
        with self.assertRaises(ValueError):
            resolve_project(root=self.root)
        for folder in ("customer/references", "Temp", "Binaries", "delivery", "framework"):
            self.put(folder + "/archived.apj")
        apj = self.put("Machine/Line.apj")
        self.assertEqual(resolve_project(root=self.root), apj)
        self.put("Other.apj")
        with self.assertRaises(ValueError):
            resolve_project(root=self.root)
        self.assertEqual(resolve_project("Machine/Line.apj", self.root), apj)
        self.assertEqual(resolve_project("Other.apj", self.root), self.root / "Other.apj")
        self.put("Machine/br-auto-dev.json", '{"project_path":"Wrong.apj"}')
        with self.assertRaises(ValueError):
            resolve_project("Machine", self.root)

    def test_target_policy(self):
        apj = self.put("Line.apj")
        targets = {"slot": {"role": "arsim", "ip": "127.0.0.2"},
                   "slot11": {"role": "arsim", "ip": "127.0.0.11"},
                   "manual_as": {"role": "arsim", "ip": "127.0.0.1"},
                   "prod": {"role": "production", "ip": "127.0.0.3"},
                   "external": {"role": "arsim", "ip": "192.0.2.1"}}
        self.put("br-auto-dev.json", json.dumps({"project_path": apj.name, "targets": targets}))
        self.assertEqual(simulation(apj, "slot"), targets["slot"])
        self.assertEqual(simulation(apj, "slot11"), targets["slot11"])
        for name in ("manual_as", "prod", "external", "missing"):
            with self.assertRaises((KeyError, ValueError)):
                simulation(apj, name)

    def test_trace_gate(self):
        trace = dict(ok=True, state="stopped", error_count=0, requested_interval_ms=10,
                     actual_interval_ms=10, dropped_samples=0, sample_count=25)
        verify_trace(trace, 10, 0)
        for changes in ({"ok": False}, {"stop_error": "timeout"}, {"dropped_samples": 1},
                        {"state": "failed"}, {"sample_count": 1}, {"error_count": 1}):
            with self.assertRaises(RuntimeError):
                verify_trace({**trace, **changes}, 10, 0)

    def test_sync(self):
        self.sync("-DryRun")
        self.assertEqual(list(self.root.iterdir()), [])
        self.sync()
        for name in ("AGENTS.md", ".gitignore", "customer/config/profile.md",
                     "delivery/reports/.gitkeep", "customer/requirements/.gitkeep",
                     "framework/scripts/project_context.py", ".agents/skills/br-plc-toolchain/SKILL.md"):
            self.assertTrue((self.root / name).exists(), name)
        self.assertNotIn("base_prj", (self.root / "customer/config/profile.md").read_text(encoding="utf8"))
        self.assertNotIn("base_prj", (self.root / "README.md").read_text(encoding="utf8"))
        self.assertEqual([p.name for p in (self.root / "customer/requirements").iterdir()], [".gitkeep"])
        files = [self.put(n) for n in ("customer/config/profile.md", "customer/config/warning-baseline.md",
                 "customer/project.md", "customer/requirements/mine.md", "Line/Line.apj",
                 "Line/br-auto-dev.json", "tests/test_mine.py", "delivery/tasks/mine.md",
                 "delivery/evidence/raw.json", "README.md", "todo.md", ".gitignore",
                 ".agents/skills/custom/SKILL.md", ".agents/skills/br-plc-toolchain/SKILL.md",
                 "framework/local-extra.md")]
        (self.root / "customer/requirements/.gitkeep").unlink()
        managed = self.put("framework/README.md", "stale")
        self.assertIn(b"Changed files: 1", self.sync())
        self.assertEqual(managed.read_bytes(), (ROOT / "framework/README.md").read_bytes())
        self.assertFalse((self.root / "customer/requirements/.gitkeep").exists())
        self.assertIn(b"Changed files: 0", self.sync())
        for f in files:
            self.assertEqual(f.read_text(encoding="utf8"), "customer-owned", str(f))

    def test_legacy_config(self):
        self.put("docs/spec/project-profile.md", "old profile")
        self.put("docs/spec/warning-baseline.md", "old baseline")
        self.sync()
        for name, value in (("profile", "old profile"), ("warning-baseline", "old baseline")):
            self.assertEqual((self.root / f"customer/config/{name}.md").read_text(), value)


if __name__ == "__main__":
    unittest.main(verbosity=2)
