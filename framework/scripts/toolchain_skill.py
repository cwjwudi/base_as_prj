"""Locate documentation shipped with the active plc-python installation."""
from pathlib import Path
import br_plc_toolchain


def locate():
    for parent in Path(br_plc_toolchain.__file__).resolve().parents:
        folder = parent / ".agents" / "skills" / "br-plc-toolchain"
        if (parent / "plc-cli.cmd").is_file() and (folder / "SKILL.md").is_file():
            return folder
    raise SystemExit("Missing upstream Skill. Point plc-python at the complete toolchain checkout.")


if __name__ == "__main__":
    print(locate())
