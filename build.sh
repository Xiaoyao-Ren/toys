#!/bin/zsh
set -euo pipefail

ROOT="${0:A:h}"
if [[ "${1:-}" == "--help" ]]; then
  cat <<'HELP'
Build CursorLingo for macOS using the installed Swift Command Line Tools.

Usage: ./build.sh

Output: dist/CursorLingo.app.zip (extract to obtain CursorLingo.app)
The script does not install or launch the application.

Environment:
  CURSORLINGO_ARCH           Target architecture (defaults to uname -m).
  CURSORLINGO_SIGN_IDENTITY  Local code-signing identity (defaults to ad hoc).

The current source requires the macOS 27 SDK and macOS 27 or newer.
Ad hoc signing is intended for local builds. Use your own stable signing
identity for repeat builds where you want to preserve macOS permissions.
Public binary distribution may also require Developer ID signing/notarization.

Tests: zsh Tests/run.sh
HELP
  exit 0
fi
if [[ $# -ne 0 ]]; then
  print -u2 "Unknown argument. Run ./build.sh --help."
  exit 2
fi

TARGET_ARCH="${CURSORLINGO_ARCH:-$(uname -m)}"
SIGN_IDENTITY="${CURSORLINGO_SIGN_IDENTITY:--}"
OUT_DIR="$ROOT/dist"
BUILD_DIR="$(mktemp -d "${TMPDIR:-/tmp}/CursorLingo-build.XXXXXX")"
trap 'rm -rf "$BUILD_DIR"' EXIT
STAGE="$BUILD_DIR/CursorLingo.app"
mkdir -p "$OUT_DIR" "$STAGE/Contents/MacOS"
cp "$ROOT/Info.plist" "$STAGE/Contents/Info.plist"
xcrun swiftc -target "$TARGET_ARCH-apple-macosx27.0" -swift-version 5 -O \
  -framework AppKit -framework SwiftUI -framework Vision \
  -framework NaturalLanguage -framework ScreenCaptureKit -framework Security \
  -framework ApplicationServices "$ROOT"/Sources/*.swift \
  -o "$STAGE/Contents/MacOS/CursorLingo"
xattr -cr "$STAGE"
codesign --force --sign "$SIGN_IDENTITY" "$STAGE"
codesign --verify --deep --strict "$STAGE"
# Archive outside synced folders, where Finder metadata can invalidate a bundle's signature.
ditto -c -k --sequesterRsrc --keepParent "$STAGE" "$BUILD_DIR/CursorLingo.app.zip"
mv "$BUILD_DIR/CursorLingo.app.zip" "$OUT_DIR/CursorLingo.app.zip"
print "$OUT_DIR/CursorLingo.app.zip"
