#!/bin/bash
# Replay locally built I001 components. Does not start or use adb, fastboot or EDL.
set -euo pipefail
umask 077
root="$(cd "$(dirname "$0")/.." && pwd)"
export PYTHONDONTWRITEBYTECODE=1
: "${EMULATOR_PYTHON:?set the Python interpreter with Unicorn 2.1.4}"
(cd "$root";shasum -a 256 -c SHA256SUMS)
(cd "${BOARD_BUILD:?absolute path to the I001 build}";shasum -a 256 -c "$root/results/binaries.sha256")
for c in api no_smccc old_smccc missing unsupported_version no_rnd64 zero ones repeat late_error bad_status exhausted stall_error retry fresh;do
 "$EMULATOR_PYTHON" "$root/tools/handoff.py" "$BOARD_BUILD" "$c"
done
