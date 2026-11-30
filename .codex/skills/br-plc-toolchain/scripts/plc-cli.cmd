@echo off
setlocal
set "DEFAULT_ROOT=C:\Users\CNWECUI2\codex_ws\br_device_autodev"
if defined BR_PLC_TOOLCHAIN_ROOT (
  set "TOOLCHAIN_ROOT=%BR_PLC_TOOLCHAIN_ROOT%"
) else (
  set "TOOLCHAIN_ROOT=%DEFAULT_ROOT%"
)
if not exist "%TOOLCHAIN_ROOT%\plc-cli.cmd" (
  echo [br-plc-toolchain] plc-cli.cmd not found under "%TOOLCHAIN_ROOT%". Set BR_PLC_TOOLCHAIN_ROOT or re-run install-skill. 1>&2
  exit /b 6
)
call "%TOOLCHAIN_ROOT%\plc-cli.cmd" %*
exit /b %ERRORLEVEL%
