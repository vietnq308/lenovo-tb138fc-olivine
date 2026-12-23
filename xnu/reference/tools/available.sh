#!/bin/bash
set -euo pipefail
: "${XNU:?local source}" "${KWORK:?local build root}" "${DEVELOPER_DIR:?Xcode}"
umask 077
test "$(git -C "$KWORK/AvailabilityVersions" rev-parse HEAD)" = 149b1777f3e8c2133042d8e188f72e3adf6a7110
make -C "$KWORK/AvailabilityVersions" install -j4 OBJROOT="$KWORK/av-obj" SYMROOT="$KWORK/av-sym" DSTROOT="$KWORK/av-sdk" CMAKE="$(command -v cmake)" NINJA="$(command -v ninja)" >"$KWORK"/avail.log 2>&1 || { tail -10 "$KWORK"/avail.log;exit 1; }
cat >"$KWORK/local-availability" <<'WRAP'
#!/bin/bash
set -eu
exec "$XNU/bsd/sys/make_symbol_aliasing.sh" "$KWORK/av-sdk" "$2"
WRAP
chmod u+x "$KWORK/local-availability"
test -x "$KWORK/av-sdk/usr/local/libexec/availability.pl"
"$KWORK/av-sdk/usr/local/libexec/availability.pl" --macosx |tail -1|cut -c1-95
