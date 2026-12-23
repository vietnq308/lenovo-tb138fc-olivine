#!/bin/bash
# Offline input verification and integration test. No device access or Android image.
set -euo pipefail
umask 077
root="$(cd "$(dirname "$0")" && pwd)"
: "${SOURCES:?use a fresh dependency tree}" "${BOARD_BUILD:?scratch destination}" "${IMAGES:?TB138FC backup images}" "${XNU_BOOT_H:?XNU boot.h}" "${EMULATOR_PYTHON:?Python with Unicorn 2.1.4}"
test ! -e "$BOARD_BUILD" || { echo "Please use an unused build path" >&2; exit 1; }
mkdir -p "$BOARD_BUILD/unixnu"
export BOARD_BUILD="$(cd "$BOARD_BUILD" && pwd)"
export SOURCES="$(cd "$SOURCES" && pwd)"
export PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH="$BOARD_BUILD"
test "$(git -C "$SOURCES/UniXNU" rev-parse HEAD)" = "484b8a6c688ff05271750ee98a81ebfb4a422453"
for f in __init__.py util.py devicetree.py;do
 git -C "$SOURCES/UniXNU" show "HEAD:scripts/unixnu/$f" > "$BOARD_BUILD/unixnu/$f"
done
python3 "$root/tools/merge.py" "$IMAGES" "$BOARD_BUILD"
dtc -I dts -O dtb -i "$root/dts" -o "$BOARD_BUILD/olivine.dtb" "$root/dts/olivine.dts"
python3 "$root/tools/match.py" "$BOARD_BUILD"
python3 "$root/tools/adt.py" "$BOARD_BUILD"
python3 "$root/tools/consumer.py" "$BOARD_BUILD" "$XNU_BOOT_H"
python3 "$root/board.py"
cmp "$root/fixtures/uefi-map.json" "$SOURCES/uefi-j716f/Platforms/Lenovo/olivinePkg/memory-map.json"
bash "$root/uefi-build.sh" >"$BOARD_BUILD/edk.log" 2>&1 || { tail -12 "$BOARD_BUILD/edk.log";exit 1; }
a="$SOURCES/uefi-j716f/Build/olivinePkg/RELEASE_CLANGPDB"
cp "$a/AARCH64/"{DarwinBoot,UniXNU,J716fIoConsoleBdsDxe,OlivineRngDxe}.efi "$BOARD_BUILD/"
python3 "$root/tools/inspect_fv.py" "$a"
for c in api no_smccc old_smccc missing unsupported_version no_rnd64 zero ones repeat late_error bad_status exhausted stall_error retry fresh;do "$EMULATOR_PYTHON" "$root/tools/handoff.py" "$BOARD_BUILD" "$c";done
(cd "$BOARD_BUILD";shasum -a 256 -c "$root/results/binaries.sha256")
