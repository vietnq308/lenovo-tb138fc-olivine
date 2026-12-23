#!/bin/bash
# Compile the four stand-alone arm64 checkpoint routines for byte comparison.
# No OS, boot image, network access or device connection is involved.
set -euo pipefail
umask 077
cd "$(dirname "$0")"
BIN="${LLVM_BIN:-$HOME/Library/Android/sdk/ndk/29.0.14206865/toolchains/llvm/prebuilt/darwin-x86_64/bin}"
for trial in d001 e001 f001 g001; do
  (
    mkdir -p "$trial/build"
    cd "$trial/build"
    for name in stop.S stop.c; do
      "$BIN/clang" --target=aarch64-none-elf -march=armv8-a -mstrict-align \
        -mgeneral-regs-only -Os -fpie -ffreestanding -fno-builtin \
        -fno-stack-protector -c "../$name" -o "$name.o"
    done
    "$BIN/ld.lld" --no-relax -T ../stop.ld stop.S.o stop.c.o --oformat=binary -o stop.bin
  )
done
python3 - <<'PY'
from pathlib import Path
import hashlib,json
expected=json.loads(Path('../evidence/checkpoint-hashes.json').read_text())
for stage,digest in expected.items():
    code=(Path(stage)/'build/stop.bin').read_bytes()
    if hashlib.sha256(code).hexdigest()!=digest:
        raise SystemExit(f'{stage}: code differs from archived build. Check toolchain version.')
    print(f'PASS {stage.upper()} {len(code)} bytes, SHA-256 match')
PY
