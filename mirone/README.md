# MIRONE REMOTE — Windows x64, FULL and Portable (build 3)

Based on RustDesk 1.5.5 (`c8fcee54fa301850cbe22190e0c2dc38ba4f67bf`) and its pinned `hbb_common` submodule (`4aa4ed26519b15ede45ca3fa5b955c687b4cd3ae`). AGPL-3.0; upstream copyright, `LICENCE` and the "Powered by RustDesk" attribution are retained. Source, deterministic patches (`mirone/prepare_windows.py`) and the build workflow are in this public fork.

## Server identity (both profiles, fixed at build time)

- Rendezvous / ID server: `rustdesk.mirone.pt`
- Relay: `rustdesk.mirone.pt:21117`
- API (login, address book): `https://remote-api.mirone.pt`
- Server public key: embedded in the client binary.

These values are the only servers the client uses. They cannot be changed by the settings dialog, stored configuration files, `--config`, the executable name, RD Panel strategies or custom-client configurations, and there is no fallback to public RustDesk servers. No account name, password, login token, device identity, session or user profile is embedded: each Windows user signs in normally.

The upstream RustDesk updater is disabled in both profiles (no version check, no service auto-update, `--update` refused). A MIRONE updater can later be connected to the same entry points.

## Portable profile

Artifacts: `MIRONE-Remote-1.5.5-b3-portable-windows-x64` (single file `MironeRemote.exe`) and `MIRONE-Remote-1.5.5-b3-portable-folder-windows-x64` (the same application as a folder).

- Emergency controller: no installation, no Windows service, no tray.
- Outgoing connections only; it never listens for or accepts incoming sessions.
- Refuses installation, service, elevation, update, server and tray arguments.
- Data namespace `MironeRemotePortable`, separate from FULL and from stock RustDesk.

## FULL profile

Artifact: `MIRONE-Remote-1.5.5-b3-FULL-windows-x64` (application folder; start `MironeRemoteFull.exe` and use its Install button).

- Standard Windows client with installation, service, incoming and outgoing connections and unattended access where explicitly configured.
- Installs to `C:\Program Files\MironeRemoteFull`, service `MironeRemoteFull`, data namespace `MironeRemoteFull`: it coexists with stock RustDesk without touching it.

## Integrity

Every artifact contains a recursive `SHA256SUMS.txt` (`sha256sum -c` format) and the exact patches applied (`mirone-main.patch`, `mirone-hbb-common.patch`). The CI build fails if a public RustDesk server, the other profile, a RustDesk-branded version resource or a file from the other build is found (`mirone/ci_verify.ps1`).

The CI artifacts are not yet code-signed. Do not distribute fleet-wide before the manual validation of both profiles.

## Build 3

Final branding on top of build 2, with no functional change: title bar text MIRONE REMOTE; the installer licence link opens the AGPL-3.0 `LICENCE` of this repository; the upstream privacy statement link is removed; website, download and pricing links open this repository. The "Powered by RustDesk" attribution is kept. The server source (hbbs/hbbr, AGPL-3.0) used by the MIRONE server is in the branches `server/hbbs-mirone-security2` and `server/hbb_common-mirone-security2` of this repository.
