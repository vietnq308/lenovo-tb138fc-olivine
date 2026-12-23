#!/bin/bash
# Build-only workspace, in a NEW directory. Does not access a connected device.
set -euo pipefail
root="$(cd "$(dirname "$0")" && pwd)"
export SOURCES=${SOURCES:-"$root/../sources"}
if test -e "$SOURCES"; then echo 'Use a new, empty path for SOURCES.' >&2; exit 2; fi
mkdir -p "$SOURCES"
SOURCES=$(cd "$SOURCES" && pwd)
case "$SOURCES" in *' '*) echo 'EDK II needs a path without spaces.' >&2; exit 2;; esac
export PATH=/usr/bin:/bin:/usr/sbin:/sbin:/usr/local/bin:/opt/homebrew/bin:$PATH
checkout_pinned() {
    local dest="$SOURCES/$1"
    git init -q "$dest"
    git -C "$dest" remote add origin "https://github.com/$2.git"
    git -C "$dest" fetch --depth 1 origin "$3"
    git -C "$dest" -c advice.detachedHead=false checkout --detach "$3"
    test "$(git -C "$dest" rev-parse HEAD)" = "$3"
}
checkout_pinned uefi-j716f Denis0x00/uefi-j716f 247bce6b5454237165e1aef3c168ca018d56c075
checkout_pinned UniXNU UniXNU/UniXNU 484b8a6c688ff05271750ee98a81ebfb4a422453
checkout_pinned mu microsoft/mu_basecore cfb93724a06ff86ff5ba971413368a7809ee42a5
git -C "$SOURCES/uefi-j716f" submodule update --init --depth 1 Common/Mu Common/Mu_OEM_Sample Silicon/Silicium/OpensslPkg/Library/OpensslLib/openssl
git -C "$SOURCES/UniXNU" submodule update --init --depth 1 drivers/DarwinBoot
git -C "$SOURCES/mu" submodule update --init --depth 1 MdePkg/Library/BaseFdtLib/libfdt \
 MdePkg/Library/MipiSysTLib/mipisyst BaseTools/Source/C/BrotliCompress/brotli \
 MdeModulePkg/Library/BrotliCustomDecompressLib/brotli SecurityPkg/DeviceSecurity/SpdmLib/libspdm
export SDKROOT="$(xcrun --show-sdk-path)"
export CPLUS_INCLUDE_PATH="$SDKROOT/usr/include/c++/v1"
make -j6 -C "$SOURCES/mu/BaseTools/Source/C" AR=/usr/bin/ar
