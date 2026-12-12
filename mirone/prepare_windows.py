#!/usr/bin/env python3
"""Apply a minimal, reproducible Windows pilot identity to RustDesk 1.5.5.
No signature checks, login checks or TLS verification are removed.
Run only in a clean, disposable CI checkout including submodules.
"""
from pathlib import Path
import argparse
import subprocess

parser = argparse.ArgumentParser()
parser.add_argument("--profile", choices=("portable", "full"), required=True)
PROFILE = parser.parse_args().profile
APP_NAME = "MironeRemotePortable" if PROFILE == "portable" else "MironeRemoteFull"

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
    f'pub static ref APP_NAME: RwLock<String> = RwLock::new("{APP_NAME}".to_owned());')
if PROFILE == "portable":
    replace("libs/hbb_common/src/config.rs",
        'pub fn is_disable_installation() -> bool {\n    is_some_hard_opton("disable-installation")\n}',
        'pub fn is_disable_installation() -> bool {\n    true // MIRONE portable: installation and service management disabled\n}')
# Embed only public server connection data. No user/account credentials are included.
replace("src/common.rs",
    '    "\\".to_owned()\n}\n\n#[inline]\npub fn get_api_server(api: String, custom: String) -> String {',
    '    "rustdesk.mirone.pt".to_owned()\n}\n\n#[inline]\npub fn get_api_server(api: String, custom: String) -> String {')
replace("src/common.rs",
    '    "https://admin.rustdesk.com".to_owned()',
    '    "https://remote-api.mirone.pt".to_owned()')
replace("src/common.rs",
    '        key = config::RS_PUB_KEY.to_owned();',
    '        key = "SKJn3sqKhy4QagNGoSUKipoV+tukFgKsP33YWcrOX2o=".to_owned();')
replace("src/client.rs",
    '            config::RS_PUB_KEY\n        } else {',
    '            "SKJn3sqKhy4QagNGoSUKipoV+tukFgKsP33YWcrOX2o="\n        } else {')
replace("src/rendezvous_mediator.rs",
    '        if relay_server.is_empty() {\n            relay_server = crate::increase_port(&self.host, 1);\n        }',
    '        if relay_server.is_empty() {\n            relay_server = "rustdesk.mirone.pt:21117".to_owned();\n        }')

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
    f'    crate::load_custom_client();\n    #[cfg(windows)]\n    {{ *config::APP_NAME.write().unwrap() = "{APP_NAME}".to_owned(); }}\n    #[cfg(windows)]\n    if !crate::platform::windows::bootstrap()')
# Do not expose the installer's Windows service-control command in this pilot.
if PROFILE == "portable":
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


if PROFILE == "portable":
    # Pilot 2: the controller must never host remote sessions or manage stock services.
    replace("libs/hbb_common/src/config.rs",
        'pub fn is_outgoing_only() -> bool {\n    HARD_SETTINGS\n        .read()\n        .unwrap()\n        .get("conn-type")\n        .map_or(false, |x| x == ("outgoing"))\n}',
        'pub fn is_outgoing_only() -> bool {\n    true // MIRONE controller: outgoing connections only\n}')
    replace("libs/hbb_common/src/config.rs",
        'pub fn is_disable_tcp_listen() -> bool {\n    is_some_hard_opton("disable-tcp-listen")\n}',
        'pub fn is_disable_tcp_listen() -> bool {\n    true // MIRONE controller\n}')
    replace("src/core_main.rs",
        '        if i == 0 {\n            arg_exe = arg;',
        '''        #[cfg(windows)]
            if i > 0 && (["--install", "--silent-install", "--uninstall",
                "--install-service", "--uninstall-service", "--service", "--update",
                "--elevate", "--run-as-system", "--quick_support",
                "--install-idd", "--uninstall-amyuni-idd", "--uninstall-cert",
                "--install-remote-printer", "--uninstall-remote-printer",
                "--before-uninstall", "--after-install", "--server"].contains(&arg.as_str())
                || arg.starts_with("--portable-service-shmem-name=")) {
                return None;
            }
            if i == 0 {
                arg_exe = arg;''')
    # The upstream portable launcher otherwise kills the stock RustDesk RuntimeBroker
    # helper before copying it. The controller does not need the hosting helper.
    replace("libs/portable/src/main.rs",
        '    #[cfg(windows)]\n    win::copy_runtime_broker(&dir);',
        '    // MIRONE controller: never copy or terminate the stock hosting helper.')
    replace("libs/portable/src/main.rs",
        '            dir.join(app_dir_name(&reader.exe))',
        '            dir.join("MironeRemotePortable").join(app_dir_name(&reader.exe))')
    replace("libs/portable/Cargo.toml",
        'ProductName = "RustDesk"\nOriginalFilename = "rustdesk.exe"\nFileDescription = "RustDesk Remote Desktop"',
        'ProductName = "MIRONE REMOTE"\nOriginalFilename = "MironeRemote.exe"\nFileDescription = "MIRONE REMOTE - Remote controller"')
    replace("flutter/windows/runner/Runner.rc",
        'VALUE "FileDescription", "RustDesk Remote Desktop" "\\0"',
        'VALUE "FileDescription", "MIRONE REMOTE - Remote controller" "\\0"')
    replace("flutter/windows/runner/Runner.rc",
        'VALUE "InternalName", "rustdesk" "\\0"',
        'VALUE "InternalName", "MironeRemote" "\\0"')
    # The visible brand is distinct while retaining the upstream attribution link.
    replace("flutter/lib/desktop/pages/desktop_home_page.dart",
        '        child: loadLogo(),',
        '''        child: Padding(
                padding: const EdgeInsets.symmetric(vertical: 8),
                child: Row(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    loadIcon(24),
                    const SizedBox(width: 6),
                    const Text('MIRONE REMOTE',
                        style: TextStyle(fontSize: 13, fontWeight: FontWeight.w700)),
                  ],
                ),
              ),''')
subprocess.run(["python", "mirone/brand_assets.py"], check=True)
print(f"MIRONE {PROFILE} profile prepared: {APP_NAME}.")
