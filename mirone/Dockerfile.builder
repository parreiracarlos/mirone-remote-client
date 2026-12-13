# MIRONE security2 - pinned build environment for static (musl) hbbs/hbbr/rustdesk-utils.
# rust:1-alpine (Rust 1.100.1), pinned by digest on 13-12-2026.
FROM rust@sha256:5c7584b1eeb97b488e5124358520a0d1b00925a0a54c53b00d1175b1947430ef
RUN apk add --no-cache musl-dev make perl git \
 && cargo install --locked cargo-auditable cargo-audit cargo-cyclonedx \
 && rm -rf /usr/local/cargo/registry
