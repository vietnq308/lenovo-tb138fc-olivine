#!/bin/bash
set -euo pipefail
umask 077
: "${KWORK:?temporary build directory}"
export JWORK="$KWORK"
: "${DEVELOPER_DIR:?Xcode 16.4 developer directory}"
export CLANG_MODULE_CACHE_PATH="$JWORK/ModuleCache"
test -d "$DEVELOPER_DIR"
xcodebuild -license check
xcodebuild -checkFirstLaunchStatus
test "$(xcrun --sdk iphoneos --show-sdk-version)" = 18.5
sdk="$(xcrun --sdk iphoneos --show-sdk-path)"
case "$sdk" in "$DEVELOPER_DIR"/*) true;; *) exit 3;;esac
xcodebuild -version
xcrun --sdk iphoneos --show-sdk-build-version
xcrun --find iig | grep -Fq "$DEVELOPER_DIR"/
echo "PASS iig, license and first launch"
xcrun --sdk macosx --show-sdk-version
out="$(mktemp -d "$JWORK/xc-check.XXXXXXXX")"
cat >"$out/ios-check.m" <<'OBJC'
#import <Foundation/Foundation.h>
#import <TargetConditionals.h>
#if !TARGET_OS_IOS || TARGET_OS_SIMULATOR
#error Expected the iPhone device SDK
#endif
int main(void) {
 @autoreleasepool {
  NSLog(@"%@", [[NSProcessInfo processInfo] operatingSystemVersionString]);
  return 0;
 }
}
OBJC
for a in arm64 arm64e;do
 xcrun --sdk iphoneos clang -arch "$a" -miphoneos-version-min=18.5 -fobjc-arc -isysroot "$sdk" -Werror -c "$out/ios-check.m" -o "$out/check-$a.o"
 archs="$(xcrun --sdk iphoneos lipo -archs "$out/check-$a.o")"
 test "$a" = "$archs"
 echo "PASS iPhoneOS SDK compile $archs"
done
