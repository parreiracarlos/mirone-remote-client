# MIRONE security2 — Corresponding Source (AGPL-3.0)

This branch is the complete corresponding source of the `hbbs`, `hbbr` and `rustdesk-utils`
binaries shipped in the MIRONE Remote server image `mirone/rdpanel:0.27.0-security2`.

- Upstream: `bropines/rustdesk-server` @ `23b46a639f7bc0389e5208ae528b2a7f750ff4b6` (hbbs 1.1.17),
  itself a fork of `rustdesk/rustdesk-server`. Licence: GNU AGPL-3.0 (`LICENSE`), unchanged.
- Binaries were built from commit `40fcb393` of this branch with the submodule `libs/hbb_common`
  at `2dce2e44` (branch `server/hbb_common-mirone-security2` of this repository).
- This publication commit only adds this file, points `.gitmodules` at this repository and
  removes the upstream `.github/workflows` so that publishing does not trigger CI here.
  No source file used by the build is changed.

## Changes from upstream

- `src/main.rs`: the daily upstream version check (`api.rustdesk.com`) is removed.
- Dependencies updated to remove known vulnerabilities: openssl 0.10.82, sqlx 0.9 /
  libsqlite3-sys 0.40 without TLS, reqwest with native-tls, jsonwebtoken 9 (audience check
  disabled to keep the 8.x behaviour), axum/headers/tower-http removed (unused);
  `hbb_common`: unused `users` crate removed.
- `mirone/Dockerfile.builder`, `mirone/build-hbb.sh`: pinned, reproducible build
  (`cargo auditable build --release --locked`, CycloneDX SBOM, cargo audit).

## Build

    git clone -b server/hbbs-mirone-security2 --recurse-submodules <this repository>
    cd <checkout> && sh mirone/build-hbb.sh ../out

Two clean builds produced bit-identical binaries (SHA-256):

    7862be72a698c24f1988070f5535b5ff2699a6ef1e16f07b4690735ec22a48f9  hbbs
    a85c8e5ce8662f6576bedc4e429526d6cc183dc16cd8112032694df827ba16da  hbbr
    91a8bd763ca5bdcfc6e7c7d897d48b0c792b633c4dbcbdb90fe843f89ca37cf2  rustdesk-utils
