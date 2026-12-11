#!/usr/bin/env python3
"""Apply a minimal, reproducible Windows pilot identity to RustDesk 1.5.5.
No signature checks, login checks or TLS verification are removed.
Run only in a clean, disposable CI checkout including submodules.
"""
from pathlib import Path
import subprocess

BASE = "c8fcee54fa301850cbe22190e0c2dc38ba4f67bf"
COMMON = "4aa4ed26519b15ede45ca3fa5b955c687b4cd3ae"

def git(*args):
    return subprocess.check_output(["git", *args], text=True).strip()

assert git("rev-parse", "HEAD") and git("merge-base", "HEAD", BASE) == BASE
assert git("-C", "libs/hbb_common", "rev-parse", "HEAD") == COMMON

def replace(path, old, new):
    p = Path(path)
    data = p.read_text(encoding="utf-8")
    assert data.count(old) == 1, f"Unexpected upstream context: {path}"
    p.write_text(data.replace(old, new), encoding="utf-8")
    print("Patched:", path)

# The upstream APP_NAME is used for ProjectDirs, named pipes, and window identity.
replace("libs/hbb_common/src/config.rs",
    'pub static ref APP_NAME: RwLock<String> = RwLock::new("RustDesk".to_owned());',
    'pub static ref APP_NAME: RwLock<String> = RwLock::new("MironeRemote".to_owned());')
replace("libs/hbb_common/src/config.rs",
    'pub fn is_disable_installation() -> bool {\n    is_some_hard_opton("disable-installation")\n}',
    'pub fn is_disable_installation() -> bool {\n    true // MIRONE pilot: no installation UI or silent installer\n}')
# Avoid touching the stock RustDesk helper process and temporary update files.
replace("src/server.rs",
    '        crate::platform::try_kill_broker();',
    '        if crate::get_app_name() == "RustDesk" { crate::platform::try_kill_broker(); }')
replace("src/core_main.rs",
    '            crate::platform::try_remove_temp_update_files();',
    '            if crate::get_app_name() == "RustDesk" { crate::platform::try_remove_temp_update_files(); }')
# Never allow the upstream signed custom configuration to replace this pilot identity.
# Leave verification unchanged; restore the compiled identity after normal parsing.
replace("src/core_main.rs",
    '    crate::load_custom_client();\n    #[cfg(windows)]\n    if !crate::platform::windows::bootstrap()',
    '    crate::load_custom_client();\n    #[cfg(windows)]\n    { *config::APP_NAME.write().unwrap() = "MironeRemote".to_owned(); }\n    #[cfg(windows)]\n    if !crate::platform::windows::bootstrap()')
# Do not expose the installer's Windows service-control command in this pilot.
replace("flutter/windows/runner/main.cpp",
    '  if (auto result = service_control::HandleCommand(command_line)) {\n    return static_cast<int>(*result);\n  }',
    '  if (std::wstring_view(command_line).find(L"--service-control") != std::wstring_view::npos) {\n    return ERROR_ACCESS_DENIED;\n  }')
# Keep CMake and FFI names upstream-compatible. The final executable is renamed in CI.
replace("flutter/windows/runner/Runner.rc",
    'VALUE "ProductName", "RustDesk" "\\0"',
    'VALUE "ProductName", "MIRONE REMOTE" "\\0"')
replace("flutter/windows/runner/Runner.rc",
    'VALUE "OriginalFilename", "rustdesk.exe" "\\0"',
    'VALUE "OriginalFilename", "MironeRemote.exe" "\\0"')
print("MIRONE identity applied. Upstream signature verification remains unchanged.")
