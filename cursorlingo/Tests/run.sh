#!/bin/zsh
set -euo pipefail
ROOT="${0:A:h:h}"
TEST_DIR="$(mktemp -d)"
trap 'rm -rf "$TEST_DIR"' EXIT
swiftc -parse-as-library -swift-version 5 \
  "$ROOT/Sources/Models.swift" "$ROOT/Sources/ProviderSettings.swift" \
  "$ROOT/Sources/API.swift" "$ROOT/Sources/TranslationParsing.swift" \
  "$ROOT/Sources/ShortcutSettings.swift" "$ROOT/Sources/OptionTapDetector.swift" \
  "$ROOT/Tests/ConfigurationProbe.swift" -o "$TEST_DIR/ConfigurationProbe"
"$TEST_DIR/ConfigurationProbe"
