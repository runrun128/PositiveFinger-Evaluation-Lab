#!/usr/bin/env bash
# Copy the four PositiveFinger engine sources verbatim into the lab and record
# their provenance. Run from anywhere:
#
#   Scripts/sync-engine.sh [SOURCE_REPO] [sync|check]
#
# SOURCE_REPO defaults to ../PositiveFinger (a sibling checkout).
# `check` verifies the vendored copies against the recorded hashes without
# touching the files (used after a sync to prove the engine was not edited).
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SOURCE_REPO="${1:-$ROOT/../PositiveFinger}"
MODE="${2:-sync}"
SRC_DIR="$SOURCE_REPO/PositiveFinger"
DEST_DIR="$ROOT/Sources/PositiveFingerJudge/Engine"

FILES=(
  PositiveJudgeEngine.swift
  PositiveJudgeLexicon.swift
  PositiveJudgeAdapter.swift
  PositiveEngine.swift
)

if [[ ! -d "$SRC_DIR" ]]; then
  echo "error: source engine directory not found: $SRC_DIR" >&2
  echo "usage: Scripts/sync-engine.sh [SOURCE_REPO] [sync|check]" >&2
  exit 2
fi

if [[ "$MODE" != "sync" && "$MODE" != "check" ]]; then
  echo "error: mode must be sync or check" >&2
  exit 2
fi

if [[ "$MODE" == "sync" ]]; then
  mkdir -p "$DEST_DIR"
  for file in "${FILES[@]}"; do
    cp "$SRC_DIR/$file" "$DEST_DIR/$file"
  done
fi

SOURCE_COMMIT="$(git -C "$SOURCE_REPO" rev-parse HEAD 2>/dev/null || echo unknown)"
DIRTY_COUNT="$(git -C "$SOURCE_REPO" status --porcelain -- \
  "PositiveFinger/PositiveJudgeEngine.swift" \
  "PositiveFinger/PositiveJudgeLexicon.swift" \
  "PositiveFinger/PositiveJudgeAdapter.swift" \
  "PositiveFinger/PositiveEngine.swift" 2>/dev/null | wc -l | tr -d ' ')"

python3 - "$ROOT" "$SOURCE_REPO" "$SOURCE_COMMIT" "$DIRTY_COUNT" "$MODE" "${FILES[@]}" <<'PY'
import hashlib
import json
import os
import sys
from datetime import datetime, timezone

root, source_repo, commit, dirty_count, mode, *files = sys.argv[1:]
manifest_path = os.path.join(root, "Documentation", "EngineProvenance.json")
vendored_dir = os.path.join(root, "Sources", "PositiveFingerJudge", "Engine")
source_dir = os.path.join(source_repo, "PositiveFinger")


def sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


entries = []
for name in files:
    source_path = os.path.join(source_dir, name)
    vendored_path = os.path.join(vendored_dir, name)
    entries.append({
        "file": name,
        "source_path": os.path.relpath(source_path, root),
        "vendored_path": os.path.relpath(vendored_path, root),
        "source_sha256": sha256(source_path) if os.path.exists(source_path) else None,
        "vendored_sha256": sha256(vendored_path) if os.path.exists(vendored_path) else None,
    })

if mode == "check":
    if not os.path.exists(manifest_path):
        print("manifest missing:", manifest_path, file=sys.stderr)
        sys.exit(1)
    with open(manifest_path, encoding="utf-8") as handle:
        previous = json.load(handle)
    expected = {item["file"]: item["vendored_sha256"] for item in previous.get("files", [])}
    failed = False
    for item in entries:
        name = item["file"]
        actual = item["vendored_sha256"]
        if expected.get(name) != actual:
            failed = True
            print(f"MISMATCH {name}: expected {expected.get(name)} actual {actual}", file=sys.stderr)
    if failed:
        sys.exit(1)
    print("engine provenance OK")
    sys.exit(0)

manifest = {
    "engine": "PositiveFinger PositiveJudge",
    "source_repo": "runrun128/PositiveFinger",
    "source_checkout": os.path.relpath(source_repo, root),
    "source_commit": commit,
    "source_dirty": int(dirty_count) > 0,
    "synced_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
    "note": (
        "Copied verbatim by Scripts/sync-engine.sh. Do not edit the vendored "
        "engine files; judgment logic must stay identical to the app."
    ),
    "files": entries,
}

os.makedirs(os.path.dirname(manifest_path), exist_ok=True)
with open(manifest_path, "w", encoding="utf-8") as handle:
    json.dump(manifest, handle, ensure_ascii=False, indent=2)
    handle.write("\n")

print(f"synced {len(entries)} engine files from {source_repo} @ {commit[:12]}")
for item in entries:
    print(f"  {item['file']}: {item['vendored_sha256'][:16]}…")
print("manifest:", os.path.relpath(manifest_path, root))
PY
