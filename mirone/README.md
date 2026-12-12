# MIRONE REMOTE — Windows x64 dual profile

Based on RustDesk 1.5.5 (`c8fcee54fa301850cbe22190e0c2dc38ba4f67bf`) and its pinned `hbb_common` submodule. AGPL-3.0; upstream attribution and `LICENCE` retained. Source, deterministic patches and build workflow are in this public fork.

## Server defaults embedded in both profiles

- Rendezvous / ID server: `rustdesk.mirone.pt`
- Relay: `rustdesk.mirone.pt:21117`
- API: `https://remote-api.mirone.pt`
- Server public key: embedded in the client binary.

These are public connection settings only. No account name, password, login token, device identity, session, or user profile is embedded. Each Windows user must sign in normally.

## Portable profile

Artifact: `MIRONE-Remote-1.5.5-pilot2-portable-windows-x64`.

- Single-file emergency controller; no installation or Windows service.
- Outgoing connections only; cannot accept incoming sessions.
- Dedicated application identity and per-user data namespace: `MironeRemotePortable`.
- Intended to run temporarily on another PC, then close.

## Full profile

Artifact: `MIRONE-Remote-1.5.5-FULL-Windows-x64`.

- Standard Windows client build, with installation and hosting/service functionality retained.
- Incoming and outgoing connections.
- Dedicated application identity and per-user data namespace: `MironeRemoteFull`, separate from Portable and stock RustDesk.
- Intended for Carlos's PC and hotel endpoints, including unattended access where explicitly configured.

The FULL artifact is currently delivered as a ZIP containing the Windows application folder. It is not yet a signed MSI/EXE setup installer. Install/enable its service only through the supported application installation flow and test with a non-critical endpoint first.

## Security and validation

The CI artifacts are unsigned. Verify the SHA-256 manifest and Windows security warnings according to company policy. Do not distribute fleet-wide until both profiles have passed tests for server connection, fresh login, profile isolation, coexistence with stock RustDesk, incoming/outgoing behavior, and service startup. Do not embed user credentials or reuse a Windows profile between profiles.
