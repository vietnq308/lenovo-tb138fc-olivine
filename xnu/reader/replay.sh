#!/bin/bash
# Host-compiled unit test only. No ADB, raw disks, device access or installer.
set -euo pipefail
umask 077
root="$(cd "$(dirname "$0")" && pwd)"
: "${I001:?path to efi/}" "${XNU:?path to Apple xnu-12377.121.6}" "${EMULATOR_PYTHON:?Python with Unicorn 2.1.4}" "${BUILD:?unused directory}" "${BOARD_BUILD:?path to the I001 build}"
export PYTHONDONTWRITEBYTECODE=1
mkdir "$BUILD"
for mode in stock olivine;do
  extra=()
  if [ "$mode" = olivine ];then extra=(--olivine);fi
  python3 "$root/src/build.py" "$XNU" "$BUILD/$mode" macosx "${extra[@]+"${extra[@]}"}"
  "$EMULATOR_PYTHON" "$root/src/handoff.py" "$I001" "$BUILD/$mode/reader" "${extra[@]+"${extra[@]}"}"
done
