#!/bin/sh
# MIRONE security2 - reproducible-as-possible build of hbbs, hbbr and rustdesk-utils.
#   mirone/build-hbb.sh <out-dir>
# Runs from the repository root (libs/hbb_common checked out). Produces in <out-dir>:
#   bin/{hbbs,hbbr,rustdesk-utils}  (static musl, cargo-auditable dependency metadata embedded)
#   sbom/hbbs.cdx.json               (CycloneDX)
#   audit.json / audit.txt           (cargo audit against the RustSec database)
#   build.log, env.txt, SHA256SUMS
set -eu
OUT=${1:?usage: mirone/build-hbb.sh <out-dir>}
[ -f Cargo.toml ] && [ -f libs/hbb_common/Cargo.toml ] || { echo "run from the repo root with submodules" >&2; exit 1; }
mkdir -p "$OUT"; OUT=$(cd "$OUT" && pwd); SRC=$(pwd)
docker build -q -t mirone/hbb-builder:security2 -f mirone/Dockerfile.builder mirone >/dev/null
docker run --rm -v "$SRC":/src:ro -v "$OUT":/out -w /work \
  -v mirone-hbb-registry:/usr/local/cargo/registry -v mirone-hbb-git:/usr/local/cargo/git \
  -e DATABASE_URL=sqlite:///work/db_v2.sqlite3 -e SOURCE_DATE_EPOCH=1765584000 \
  mirone/hbb-builder:security2 sh -euc '
    cp -a /src/. /work/ && rm -rf /work/target
    {
      echo "date: $(date -u +%Y-%m-%dT%H:%M:%SZ)"
      echo "source: $(git -C /work rev-parse HEAD 2>/dev/null || echo n/a) hbb_common: $(git -C /work/libs/hbb_common rev-parse HEAD 2>/dev/null || echo n/a)"
      echo "dirty: $(git -C /work status --porcelain 2>/dev/null | wc -l)"
      rustc -Vv; cargo -V; cargo auditable --version; cargo audit --version; cargo cyclonedx --version
      echo "--- apk"; apk info -v | sort
    } > /out/env.txt 2>&1
    cargo auditable build --release --locked --bin hbbs --bin hbbr --bin rustdesk-utils > /out/build.log 2>&1 \
      || { tail -50 /out/build.log; exit 1; }
    mkdir -p /out/bin /out/sbom
    for b in hbbs hbbr rustdesk-utils; do install -m 0755 "target/release/$b" "/out/bin/$b"; done
    cargo cyclonedx --format json --override-filename hbbs.cdx --target x86_64-unknown-linux-musl >> /out/build.log 2>&1 || cargo cyclonedx --format json --override-filename hbbs.cdx >> /out/build.log 2>&1
    find . -maxdepth 1 -name "hbbs.cdx.json" -exec cp {} /out/sbom/ \;
    cargo audit --json > /out/audit.json 2>/dev/null || true
    cargo audit > /out/audit.txt 2>&1 || true
    cargo audit bin /out/bin/hbbs /out/bin/hbbr > /out/audit-bin.txt 2>&1 || true
    cp Cargo.lock /out/Cargo.lock
    cd /out && find . -type f ! -name SHA256SUMS | LC_ALL=C sort | xargs sha256sum > SHA256SUMS
    chmod -R a+rX /out
  '
echo "OK: $OUT"; cat "$OUT/SHA256SUMS"
