#!/usr/bin/env bash
# The voice model is downloaded while running and never stored in the repository.
set -e; D="${KOKORO_DIR:-out/kokoro}"; mkdir -p "$D"; U=https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0
for f in kokoro-v1.0.onnx voices-v1.0.bin; do [ -s "$D/$f" ] || curl -fsSL --retry 3 -o "$D/$f" "$U/$f"; done; ls -l "$D"
