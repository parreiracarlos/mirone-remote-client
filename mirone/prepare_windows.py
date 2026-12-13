#!/usr/bin/env python3
"""Apply the MIRONE REMOTE identity (FULL or Portable profile) to RustDesk 1.5.5.

Run only in a clean, disposable CI checkout including submodules. Every patch is
an exact-context replacement and aborts if the upstream context is not found
exactly once. No signature checks, login checks or TLS verification are removed.

Build 2 (13-12-2026) closes QA findings F1-F8 of CI run 48979061895:
  F1 server identity pinned to MIRONE in every configuration path (no public
     RustDesk fallback, no configuration by executable name, no override by
     stored options, RD Panel strategies or custom-client configs);
  F2 API pinned to https://remote-api.mirone.pt (no HTTP derivation);
  F3 upstream RustDesk updater disabled (GUI check, service auto-update,
     --update), keeping hook points for a future MIRONE updater;
  F5 product presentation branded MIRONE REMOTE (legal notices preserved);
  F8 Portable refuses --tray (only used by the installed service).
F4/F7 (clean, separate artifacts and recursive manifests) are in the workflow.

Build 3 (13-12-2026): final branding. Title bar text MIRONE REMOTE; the installer
licence link shows the AGPL-3.0 licence; no upstream privacy statement; website,
download and pricing links point to the MIRONE public source repository. The
"Powered by RustDesk" attribution and its link are kept.
"""
from pathlib import Path
import argparse
import subprocess

parser = argparse.ArgumentParser()
parser.add_argument("--profile", choices=("portable", "full"), required=True)
PROFILE = parser.parse_args().profile
PORTABLE = PROFILE == "portable"
APP_NAME = "MironeRemotePortable" if PORTABLE else "MironeRemoteFull"

BASE = "c8fcee54fa301850cbe22190e0c2dc38ba4f67bf"
COMMON = "4aa4ed26519b15ede45ca3fa5b955c687b4cd3ae"

# Public server identity only (no account, password, token or device data).
HOST = "rustdesk.mirone.pt"
RELAY = "rustdesk.mirone.pt:21117"
API = "https://remote-api.mirone.pt"
KEY = "SKJn3sqKhy4QagNGoSUKipoV+tukFgKsP33YWcrOX2o="
DISPLAY = "MIRONE REMOTE"
DESCRIPTION = "MIRONE REMOTE - Remote controller" if PORTABLE else "MIRONE REMOTE - Remote desktop"
EXE = "MironeRemote.exe" if PORTABLE else "MironeRemoteFull.exe"
INTERNAL = "MironeRemote" if PORTABLE else "MironeRemoteFull"


def git(*args):
    return subprocess.check_output(["git", *args], text=True).strip()


assert git("rev-parse", "HEAD") and git("merge-base", "HEAD", BASE) == BASE
assert git("-C", "libs/hbb_common", "rev-parse", "HEAD") == COMMON


def replace(path, old, new, count=1):
    p = Path(path)
    data = p.read_text(encoding="utf-8")
    assert data.count(old) == count, f"Unexpected upstream context ({data.count(old)}x): {path}: {old[:60]!r}"
    p.write_text(data.replace(old, new), encoding="utf-8")
    print("Patched:", path)


CFG = "libs/hbb_common/src/config.rs"

# ---------------------------------------------------------------- identity
# APP_NAME drives ProjectDirs, named pipes, service name and install folder:
# it keeps FULL, Portable and stock RustDesk fully separated.
replace(CFG,
    'pub static ref APP_NAME: RwLock<String> = RwLock::new("RustDesk".to_owned());',
    f'pub static ref APP_NAME: RwLock<String> = RwLock::new("{APP_NAME}".to_owned());')
replace("src/core_main.rs",
    '    crate::load_custom_client();\n    #[cfg(windows)]\n    if !crate::platform::windows::bootstrap()',
    f'    crate::load_custom_client();\n    #[cfg(windows)]\n    {{ *config::APP_NAME.write().unwrap() = "{APP_NAME}".to_owned(); }}\n    #[cfg(windows)]\n    if !crate::platform::windows::bootstrap()')

# ---------------------------------------------------------------- F1 servers
replace(CFG,
    'pub const RENDEZVOUS_SERVERS: &[&str] = &["rs-ny.rustdesk.com"];\npub const RS_PUB_KEY: &str = "OeVuKk5nlHiXp+APNn0Y3pC1Iwpwn44JGqrQCsWqmBw=";',
    f'''// MIRONE: the only servers this client may use.
pub const MIRONE_RENDEZVOUS_SERVER: &str = "{HOST}";
pub const MIRONE_RELAY_SERVER: &str = "{RELAY}";
pub const MIRONE_API_SERVER: &str = "{API}";
pub const RENDEZVOUS_SERVERS: &[&str] = &[MIRONE_RENDEZVOUS_SERVER];
pub const RS_PUB_KEY: &str = "{KEY}";

/// MIRONE: options that can never be changed by users, stored files, RD Panel
/// strategies or custom-client configurations.
pub fn mirone_pinned_option(k: &str) -> Option<&'static str> {{
    match k {{
        "custom-rendezvous-server" | "rendezvous-servers" => Some(MIRONE_RENDEZVOUS_SERVER),
        "relay-server" => Some(MIRONE_RELAY_SERVER),
        "api-server" => Some(MIRONE_API_SERVER),
        "key" => Some(RS_PUB_KEY),
        // F3: upstream auto-update can never be switched on.
        "allow-auto-update" => Some("N"),
        _ => None,
    }}
}}''')
replace(CFG,
    '    pub fn get_rendezvous_server() -> String {\n        let mut rendezvous_server = EXE_RENDEZVOUS_SERVER',
    '''    pub fn get_rendezvous_server() -> String {
        format!("{MIRONE_RENDEZVOUS_SERVER}:{RENDEZVOUS_PORT}")
    }

    #[allow(dead_code)]
    fn upstream_get_rendezvous_server() -> String {
        let mut rendezvous_server = EXE_RENDEZVOUS_SERVER''')
replace(CFG,
    '    pub fn get_rendezvous_servers() -> Vec<String> {\n        let s = EXE_RENDEZVOUS_SERVER',
    '''    pub fn get_rendezvous_servers() -> Vec<String> {
        vec![MIRONE_RENDEZVOUS_SERVER.to_owned()]
    }

    #[allow(dead_code)]
    fn upstream_get_rendezvous_servers() -> Vec<String> {
        let s = EXE_RENDEZVOUS_SERVER''')
replace(CFG,
    '    pub fn get_options() -> HashMap<String, String> {\n        let mut res = DEFAULT_SETTINGS',
    '''    pub fn get_options() -> HashMap<String, String> {
        let mut res = Self::upstream_get_options();
        for k in ["custom-rendezvous-server", "relay-server", "api-server", "key", "allow-auto-update"].iter() {
            if let Some(v) = mirone_pinned_option(k) {
                res.insert(k.to_string(), v.to_string());
            }
        }
        res
    }

    fn upstream_get_options() -> HashMap<String, String> {
        let mut res = DEFAULT_SETTINGS''')
replace(CFG,
    '    pub fn set_options(mut v: HashMap<String, String>) {\n        Self::purify_options(&mut v);\n        let mut config = CONFIG2',
    '''    pub fn set_options(mut v: HashMap<String, String>) {
        v.retain(|k, _| mirone_pinned_option(k).is_none());
        Self::purify_options(&mut v);
        let mut config = CONFIG2''')
replace(CFG,
    '    pub fn get_option(k: &str) -> String {\n        get_or(\n            &OVERWRITE_SETTINGS,\n            &CONFIG2',
    '''    pub fn get_option(k: &str) -> String {
        if let Some(v) = mirone_pinned_option(k) {
            return v.to_owned();
        }
        get_or(
            &OVERWRITE_SETTINGS,
            &CONFIG2''')
replace(CFG,
    '    pub fn set_option(k: String, v: String) {\n        if !is_option_can_save(&OVERWRITE_SETTINGS, &k',
    '''    pub fn set_option(k: String, v: String) {
        if mirone_pinned_option(&k).is_some() {
            return;
        }
        if !is_option_can_save(&OVERWRITE_SETTINGS, &k''')
# The upstream version-check endpoint is never called (F3); keep no public host in the binary.
replace("libs/hbb_common/src/lib.rs",
    '    const URL: &str = "https://api.rustdesk.com/version/latest";',
    f'    const URL: &str = "{API}/api/mirone/version/latest"; // MIRONE: unused, updater disabled')

replace("src/common.rs",
    'pub fn get_custom_rendezvous_server(custom: String) -> String {',
    '''pub fn get_custom_rendezvous_server(_custom: String) -> String {
    hbb_common::config::MIRONE_RENDEZVOUS_SERVER.to_owned()
}

#[allow(dead_code)]
fn upstream_get_custom_rendezvous_server(custom: String) -> String {''')
replace("src/common.rs",
    'pub async fn get_key(sync: bool) -> String {',
    '''pub async fn get_key(_sync: bool) -> String {
    config::RS_PUB_KEY.to_owned()
}

#[allow(dead_code)]
async fn upstream_get_key(sync: bool) -> String {''')
replace("src/client.rs",
    '            config::RS_PUB_KEY\n        } else {',
    f'            "{KEY}"\n        }} else {{')
replace("src/rendezvous_mediator.rs",
    '        if relay_server.is_empty() {\n            relay_server = crate::increase_port(&self.host, 1);\n        }',
    f'        if relay_server.is_empty() {{\n            relay_server = "{RELAY}".to_owned();\n        }}')
# No server configuration from the executable name (or its registry copy).
replace("src/platform/windows.rs",
    'pub fn get_license_from_exe_name() -> ResultType<CustomServer> {',
    '''pub fn get_license_from_exe_name() -> ResultType<CustomServer> {
    bail!("MIRONE: server configuration by executable name is disabled")
}

#[allow(dead_code)]
fn upstream_get_license_from_exe_name() -> ResultType<CustomServer> {''')

# ---------------------------------------------------------------- F2 API
replace("src/common.rs",
    'pub fn get_api_server(api: String, custom: String) -> String {',
    '''pub fn get_api_server(_api: String, _custom: String) -> String {
    if Config::no_register_device() {
        return "".to_owned();
    }
    hbb_common::config::MIRONE_API_SERVER.to_owned()
}

#[allow(dead_code)]
fn upstream_get_api_server(api: String, custom: String) -> String {''')
replace("src/common.rs", '    "https://admin.rustdesk.com".to_owned()', f'    "{API}".to_owned()')

# ---------------------------------------------------------------- F3 updater
# Hook points kept with the same signatures for a future MIRONE updater.
replace("src/common.rs",
    '#[tokio::main(flavor = "current_thread")]\npub async fn do_check_software_update() -> hbb_common::ResultType<()> {',
    '''pub fn do_check_software_update() -> hbb_common::ResultType<()> {
    // MIRONE: upstream RustDesk update check disabled (future MIRONE updater hook).
    clear_software_update_url();
    Ok(())
}

#[allow(dead_code)]
#[tokio::main(flavor = "current_thread")]
async fn upstream_do_check_software_update() -> hbb_common::ResultType<()> {''')
replace("src/updater.rs",
    'pub fn start_auto_update() {\n    let _sender = TX_MSG.lock().unwrap();\n}',
    'pub fn start_auto_update() {\n    // MIRONE: upstream auto-update disabled in the service (future MIRONE updater hook).\n}')
replace("src/updater.rs",
    'pub fn manually_check_update() -> ResultType<()> {\n    let sender = TX_MSG.lock().unwrap();\n    sender.send(UpdateMsg::CheckUpdate)?;\n    Ok(())\n}',
    'pub fn manually_check_update() -> ResultType<()> {\n    // MIRONE: upstream manual update disabled (future MIRONE updater hook).\n    Ok(())\n}')
replace("src/updater.rs",
    'fn check_update(manually: bool) -> ResultType<()> {',
    '''fn check_update(_manually: bool) -> ResultType<()> {
    // MIRONE: never download or install upstream RustDesk packages.
    Ok(())
}

#[allow(dead_code)]
fn upstream_check_update(manually: bool) -> ResultType<()> {''')

# ---------------------------------------------------------------- arguments
# Both profiles refuse the upstream updater entry point. Portable also refuses
# installation, service control, elevation and the tray (F8: --tray is only
# started by the installed service, which Portable never has).
BLOCKED = ['"--update"']
if PORTABLE:
    BLOCKED += ['"--install"', '"--silent-install"', '"--uninstall"', '"--install-service"',
                '"--uninstall-service"', '"--service"', '"--elevate"', '"--run-as-system"',
                '"--quick_support"', '"--install-idd"', '"--uninstall-amyuni-idd"',
                '"--uninstall-cert"', '"--install-remote-printer"', '"--uninstall-remote-printer"',
                '"--before-uninstall"', '"--after-install"', '"--server"', '"--tray"']
BLOCKED_LIST = ", ".join(BLOCKED)
EXTRA = ' || arg.starts_with("--portable-service-shmem-name=")' if PORTABLE else ''
replace("src/core_main.rs",
    '        if i == 0 {\n            arg_exe = arg;',
    f'''        #[cfg(windows)]
            if i > 0 && ([{BLOCKED_LIST}].contains(&arg.as_str()){EXTRA}) {{
                return None;
            }}
            if i == 0 {{
                arg_exe = arg;''')

# Avoid touching the stock RustDesk helper process and temporary update files.
replace("src/server.rs",
    '        crate::platform::try_kill_broker();',
    '        if crate::get_app_name() == "RustDesk" { crate::platform::try_kill_broker(); }')
replace("src/core_main.rs",
    '            crate::platform::try_remove_temp_update_files();',
    '            if crate::get_app_name() == "RustDesk" { crate::platform::try_remove_temp_update_files(); }')

# ---------------------------------------------------------------- Portable restrictions
if PORTABLE:
    replace(CFG,
        'pub fn is_disable_installation() -> bool {\n    is_some_hard_opton("disable-installation")\n}',
        'pub fn is_disable_installation() -> bool {\n    true // MIRONE portable: installation and service management disabled\n}')
    replace(CFG,
        'pub fn is_outgoing_only() -> bool {\n    HARD_SETTINGS\n        .read()\n        .unwrap()\n        .get("conn-type")\n        .map_or(false, |x| x == ("outgoing"))\n}',
        'pub fn is_outgoing_only() -> bool {\n    true // MIRONE controller: outgoing connections only\n}')
    replace(CFG,
        'pub fn is_disable_tcp_listen() -> bool {\n    is_some_hard_opton("disable-tcp-listen")\n}',
        'pub fn is_disable_tcp_listen() -> bool {\n    true // MIRONE controller\n}')
    replace("flutter/windows/runner/main.cpp",
        '  if (auto result = service_control::HandleCommand(command_line)) {\n    return static_cast<int>(*result);\n  }',
        '  if (std::wstring_view(command_line).find(L"--service-control") != std::wstring_view::npos) {\n    return ERROR_ACCESS_DENIED;\n  }')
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
        f'ProductName = "{DISPLAY}"\nOriginalFilename = "MironeRemote.exe"\nFileDescription = "{DESCRIPTION}"')

# ---------------------------------------------------------------- F5 presentation
# Copyright and "Powered by RustDesk" attribution are kept unchanged (AGPL-3.0).
RC = "flutter/windows/runner/Runner.rc"
replace(RC, 'VALUE "CompanyName", "Purslane Tech Pte. Ltd." "\\0"', 'VALUE "CompanyName", "MIRONE" "\\0"')
replace(RC, 'VALUE "FileDescription", "RustDesk Remote Desktop" "\\0"', f'VALUE "FileDescription", "{DESCRIPTION}" "\\0"')
replace(RC, 'VALUE "InternalName", "rustdesk" "\\0"', f'VALUE "InternalName", "{INTERNAL}" "\\0"')
replace(RC, 'VALUE "OriginalFilename", "rustdesk.exe" "\\0"', f'VALUE "OriginalFilename", "{EXE}" "\\0"')
replace(RC, 'VALUE "ProductName", "RustDesk" "\\0"', f'VALUE "ProductName", "{DISPLAY}" "\\0"')
# UI texts say MIRONE REMOTE instead of "RustDesk" (APP_NAME stays the technical identity).
replace("src/lang.rs",
    '                let app_name = crate::get_app_name();\n                if !app_name.contains("RustDesk") {',
    f'                let app_name = "{DISPLAY}".to_owned();\n                if !app_name.contains("RustDesk") {{')
# Installed-programs entry (FULL).
replace("src/platform/windows.rs",
    'reg add {subkey} /f /v DisplayName /t REG_SZ /d \\"{app_name}\\"',
    f'reg add {{subkey}} /f /v DisplayName /t REG_SZ /d \\"{DISPLAY}\\"')
replace("src/platform/windows.rs",
    'reg add {subkey} /f /v Publisher /t REG_SZ /d \\"{app_name}\\"',
    'reg add {subkey} /f /v Publisher /t REG_SZ /d \\"MIRONE\\"')
replace("flutter/lib/desktop/pages/desktop_home_page.dart",
    '        child: loadLogo(),',
    f'''        child: Padding(
                padding: const EdgeInsets.symmetric(vertical: 8),
                child: Row(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    loadIcon(24),
                    const SizedBox(width: 6),
                    const Text('{DISPLAY}',
                        style: TextStyle(fontSize: 13, fontWeight: FontWeight.w700)),
                  ],
                ),
              ),''')

# ---------------------------------------------------------------- build 3: final branding
# No link to rustdesk.com remains in the Windows UI except the "Powered by RustDesk"
# attribution. The MIRONE public source repository doubles as website and as the
# AGPL-3.0 source offer; the licence link shows the licence actually applying.
SOURCE_URL = "https://github.com/parreiracarlos/mirone-remote-client"
LICENCE_URL = SOURCE_URL + "/blob/mirone-1.5.5-dual-build/LICENCE"
replace("flutter/lib/desktop/widgets/tabbar_widget.dart",
    '                            child: const Text(\n                              "RustDesk",',
    f"                            child: const Text(\n                              '{DISPLAY}',")
replace("flutter/lib/desktop/pages/install_page.dart",
    "                            onTap: () => launchUrlString(\n                                'https://rustdesk.com/privacy.html'),\n"
    "                            child: Tooltip(\n                              message: 'https://rustdesk.com/privacy.html',",
    f"                            onTap: () => launchUrlString(\n                                '{LICENCE_URL}'),\n"
    f"                            child: Tooltip(\n                              message: '{LICENCE_URL}',")
replace("flutter/lib/desktop/pages/desktop_setting_page.dart",
    "              InkWell(\n                  onTap: () {\n                    launchUrlString('https://rustdesk.com/privacy.html');\n"
    "                  },\n                  child: Text(\n                    translate('Privacy Statement'),\n"
    "                    style: linkStyle,\n                  ).marginSymmetric(vertical: 4.0)),\n",
    "              // MIRONE: no upstream privacy statement link.\n")
replace("flutter/lib/desktop/pages/desktop_setting_page.dart",
    "launchUrlString('https://rustdesk.com');",
    f"launchUrlString('{SOURCE_URL}');")
replace("flutter/lib/desktop/pages/desktop_home_page.dart",
    "Uri.parse('https://rustdesk.com/download')",
    f"Uri.parse('{SOURCE_URL}')")
replace("flutter/lib/desktop/pages/connection_page.dart",
    'const url = "https://rustdesk.com/pricing";',
    f'const url = "{SOURCE_URL}";')

subprocess.run(["python", "mirone/brand_assets.py"], check=True)
print(f"MIRONE {PROFILE} profile prepared: {APP_NAME}. Upstream signature verification remains unchanged.")
