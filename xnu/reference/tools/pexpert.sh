#!/bin/bash
set -euo pipefail
: "${XNU:?local source}" "${KWORK:?local build root}" "${DEVELOPER_DIR:?Xcode}"
umask 077
test "$(git -C "$XNU" rev-parse HEAD)" = ac9718fb1af618d5ce8678d0dc6e8a58f252216f
export TMPDIR="$KWORK/tmp"
export CLANG_MODULE_CACHE_PATH="$KWORK/mod"
includes="-I$KWORK/libplatform/private -I$KWORK/libplatform/include -I$KWORK/firehose-library/include -I$KWORK/hdr/usr/local/include -I$KWORK/hdr/usr/include -I$KWORK/xnu-headers/EXTERNAL_HEADERS"
make -C "$XNU" build ALL_SUBDIRS=pexpert MAKE_SYMBOL_ALIASING="$KWORK/local-availability" SDKROOT=macosx ARCH_CONFIGS=ARM64 KERNEL_CONFIGS=DEVELOPMENT RC_DARWIN_KERNEL_VERSION=25.5.0 RC_ProjectSourceVersion=12377.121.6 MAKEJOBS=-j4 OBJROOT="$KWORK/obj" SYMROOT="$KWORK/sym" DSTROOT="$KWORK/hdr" BUILD_WERROR=0 DO_CTFMERGE=0 BUILD_LTO=0 INCFLAGS_SDK="$includes" INCFLAGS_PLATFORM="-I$KWORK/libplatform/private/platform" >"$KWORK"/pexpert.log 2>&1 || { grep -m6 -E 'error:|Error |not found|failed|No .*rule' "$KWORK"/pexpert.log |cut -c1-180;exit 2; }
