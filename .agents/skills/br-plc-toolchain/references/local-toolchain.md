# Local Toolchain Commands

- **Upstream Repository**: `https://github.com/cwjwudi/br_device_autodev`

Use the globally installed commands directly from `PATH` (no `BR_PLC_TOOLCHAIN_ROOT` environment variable or project-local wrapper script is required):

- **CLI**: `plc-cli <subcommand> ... --json`
- **Python Runtime (for `PviClient` SDK scripts)**: `plc-python <script.py> ...`

Verify installation in any terminal:

```powershell
plc-cli --version
plc-python -c "import br_plc_toolchain; print(br_plc_toolchain.__file__)"
```
