#!/usr/bin/env bash
set -euo pipefail

if [[ $# -ne 1 || ! "$1" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]]; then
  echo "Usage: bash Scripts/package-lab.sh <major.minor.patch>" >&2
  exit 2
fi

root="$(cd "$(dirname "$0")/.." && pwd)"
cd "$root"
version="$1"
app_name="PositiveFinger Research Lab"
release_dir="$root/.build/pf-lab-distribution"
identity="${PF_LAB_SIGN_IDENTITY:--}"

if [[ -n "${PF_RUST_LIBRARY:-}" ]]; then
  platform="$(uname -m)-Rust"
  swift build --configuration release --product pf-lab
  bin_dir="$(swift build --configuration release --show-bin-path)"
else
  platform=Universal
  for arch in arm64 x86_64; do
    swift build --configuration release --arch "$arch" --product pf-lab
  done
  arm64_dir="$(swift build --configuration release --arch arm64 --show-bin-path)"
  x86_64_dir="$(swift build --configuration release --arch x86_64 --show-bin-path)"
fi

# Construct and sign outside the checkout so file providers cannot add Finder metadata.
staging="$(mktemp -d "${TMPDIR:-/tmp}/pf-lab-package.XXXXXX")"
trap 'rm -rf -- "$staging"' EXIT
app="$staging/$app_name.app"
executable="$app/Contents/MacOS/pf-lab"
mkdir -p "$(dirname "$executable")"
if [[ "$platform" == Universal ]]; then
  xcrun lipo -create "$arm64_dir/pf-lab" "$x86_64_dir/pf-lab" -output "$executable"
  xcrun lipo "$executable" -verify_arch arm64 x86_64
else
  cp "$bin_dir/pf-lab" "$executable"
  xcrun lipo "$executable" -verify_arch "$(uname -m)"
fi
mkdir -p "$app/Contents/Resources"
cp "$root/Sources/PositiveFingerJudge/Resources/pf_extended_judge_dictionary.tsv" \
   "$root/Sources/PositiveFingerJudge/Resources/pf_tohoku_judge_dictionary.tsv" \
   "$root/Documentation/TohokuDictionary.md" "$app/Contents/Resources/"

cat > "$app/Contents/Info.plist" <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>CFBundleIdentifier</key>
  <string>io.github.runrun128.PositiveFingerResearchLab</string>
  <key>CFBundleName</key>
  <string>$app_name</string>
  <key>CFBundleDisplayName</key>
  <string>$app_name</string>
  <key>CFBundleExecutable</key>
  <string>pf-lab</string>
  <key>CFBundlePackageType</key>
  <string>APPL</string>
  <key>CFBundleShortVersionString</key>
  <string>$version</string>
  <key>CFBundleVersion</key>
  <string>$version</string>
  <key>LSMinimumSystemVersion</key>
  <string>13.0</string>
  <key>NSHighResolutionCapable</key>
  <true/>
</dict>
</plist>
EOF
plutil -lint "$app/Contents/Info.plist"

if [[ "$identity" == "-" ]]; then
  codesign --force --sign - "$app"
  archive_name="PositiveFinger-Research-Lab-$version-macOS-$platform-local-test.zip"
else
  codesign --force --sign "$identity" --options runtime --timestamp "$app"
  archive_name="PositiveFinger-Research-Lab-$version-macOS-$platform.zip"
fi
codesign --verify --strict "$app"
mkdir -p "$release_dir"
output="$(mktemp -d "$release_dir/$version.XXXXXX")"
archive="$output/$archive_name"
ditto -c -k --keepParent "$app" "$archive"
printf 'ZIP: %s\n' "$archive"
