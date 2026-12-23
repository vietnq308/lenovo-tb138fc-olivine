#!/bin/bash
set -eu
ROOT="$(cd "$(dirname "$0")" && pwd)"
SRC=${SOURCES:-"$ROOT/../sources"}
SRC=$(cd "$SRC" && pwd)
cd "$SRC/uefi-j716f"
export WORKSPACE="$PWD"
export EDK_TOOLS_PATH="$SRC/mu/BaseTools"
export CONF_PATH="$PWD/Conf"
export CLANG_BIN="${LLVM_BIN:-$HOME/Library/Android/sdk/ndk/29.0.14206865/toolchains/llvm/prebuilt/darwin-x86_64/bin}/"
export PYTHON_COMMAND=python3
export PATH="$EDK_TOOLS_PATH/Source/C/bin:$EDK_TOOLS_PATH/BinWrappers/PosixLike:/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin:$PATH"
export PACKAGES_PATH="$PWD:$PWD/Platforms/Lenovo:$PWD/Common/Mu:$PWD/Common/Mu_OEM_Sample:$SRC/mu:$PWD/Silicon/Qualcomm:$PWD/Silicon/Silicium:$SRC/UniXNU/package:$SRC/UniXNU/drivers/DarwinBoot"
mkdir -p "$CONF_PATH"
for f in target tools_def build_rule; do
  cp "$EDK_TOOLS_PATH/Conf/${f}.template" "$CONF_PATH/${f}.txt"
done
export PYTHONPATH="$EDK_TOOLS_PATH/Source/Python"
export PYTHON_COMMAND=/usr/local/bin/python3
# Release builds do not emit PDBs on this host.
sed -i '' '/-$(CP).*\.pdb $(OUTPUT_DIR)/d' "$CONF_PATH/build_rule.txt"
build -p Platforms/Lenovo/olivinePkg/olivine.dsc -a AARCH64 -b RELEASE -t CLANGPDB -n 6 \
 -D FD_BASE=0xCE000000 -D FD_SIZE=0x700000 -D FD_BLOCKS=1792 -D DEVICE_MODEL=olivine -D ENABLE_SECUREBOOT=1
