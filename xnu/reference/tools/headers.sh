#!/bin/bash
set -euo pipefail
: "${XNU:?local source}" "${KWORK:?local build root}" "${DEVELOPER_DIR:?Xcode}"
umask 077
test "$(git -C "$XNU" rev-parse HEAD)" = ac9718fb1af618d5ce8678d0dc6e8a58f252216f
mkdir -p "$KWORK"/{obj,sym,hdr,tmp}
export TMPDIR="$KWORK/tmp"
make -C "$XNU" installhdrs MAKE_SYMBOL_ALIASING="$KWORK/local-availability" SDKROOT=macosx ARCH_CONFIGS=ARM64 KERNEL_CONFIGS=DEVELOPMENT RC_DARWIN_KERNEL_VERSION=25.5.0 RC_ProjectSourceVersion=12377.121.6 MAKEJOBS=-j4 OBJROOT="$KWORK/obj" SYMROOT="$KWORK/sym" DSTROOT="$KWORK/hdr" >"$KWORK"/headers.log 2>&1 || { tail -20 "$KWORK"/headers.log|cut -c1-168;exit 2; }
find "$KWORK/hdr" -type f |wc -l
