#!/bin/bash
set -euo pipefail
: "${XNU:?local source}" "${KWORK:?local build root}" "${DEVELOPER_DIR:?Xcode}"
umask 077
sdk="$(xcrun --sdk macosx --show-sdk-path)"
ds="$KWORK/libdispatch"
lp="$KWORK/libplatform"
f="$KWORK/hdr/System/Library/Frameworks/Kernel.framework/Versions/A"
out="$KWORK/firehose-library"
mkdir -p "$out"/include/os
test "$(git -C "$ds" rev-parse HEAD)" = 701f4d1a24ae9c6863901bbbb22624b7d1b87321
test "$(git -C "$lp" rev-parse HEAD)" = b7ed7cf5cf7dd12b98672435db2225a860f199d8
for h in "$ds"/os/*.h;do
 unifdef -DKERNEL=1 -DOS_FIREHOSE_SPI=1 -DOS_VOUCHER_ACTIVITY_SPI_TYPES=1 -UOS_VOUCHER_ACTIVITY_SPI "$h" >"$out/include/os/$(basename "$h")" || test "$?" = 1
done
for arch in arm64 arm64e;do
 xcrun --sdk macosx clang -target "$arch-apple-macos15.4" -std=gnu11 -Os -mkernel -nostdinc -Wno-packed \
  -DKERNEL=1 -DDISPATCH_USE_DTRACE=0 -DOS_ATOMIC_CONFIG_MEMORY_ORDER_DEPENDENCY=1 -DOS_ATOMIC_CONFIG_STARVATION_FREE_ONLY=0 \
  -I"$ds" -I"$f/PrivateHeaders" -I"$f/Headers" -I"$lp/private" -I"$lp/include" \
  -I"$KWORK/hdr/usr/local/include/firehose" -I"$out/include/os" -I"$out/include" -I"$KWORK/hdr/usr/include" -I"$KWORK/hdr/usr/local/include" \
  -I"$XNU/EXTERNAL_HEADERS" -I"$sdk/usr/include" -c "$ds/src/firehose/firehose_buffer.c" -o "$out/buffer-$arch.o"
 xcrun --sdk macosx libtool -static -o "$out/libfirehose_kernel-$arch.a" "$out/buffer-$arch.o"
 test "$(xcrun lipo -archs "$out/libfirehose_kernel-$arch.a")" = "$arch"
 echo "PASS libfirehose_kernel $arch"
done
