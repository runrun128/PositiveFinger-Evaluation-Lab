#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
engine="${PF_ENGINE_DIR:-../PositiveFinger-engine}"
export CARGO_TARGET_DIR="$PWD/.build/rust"
cargo test --manifest-path "$engine/Cargo.toml" --locked --offline
cargo build --manifest-path "$engine/Cargo.toml" --locked --offline --release --lib
# Give SwiftPM a new linker input when only Rust sources change.
archive="$CARGO_TARGET_DIR/release/libpositive_finger_engine.a"
digest="$(shasum -a 256 "$archive" | cut -d " " -f 1)"
export PF_RUST_LIBRARY="$CARGO_TARGET_DIR/libpf-$digest.a"
cp "$archive" "$PF_RUST_LIBRARY"
swift build -c release
swift test -c release
if [[ $# -gt 0 ]]; then
  bash Scripts/package-lab.sh "$1"
fi
