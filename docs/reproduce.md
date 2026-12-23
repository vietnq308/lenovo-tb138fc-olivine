# Reproduce the tests

[Overview](../README.md) · [Hardware findings](hardware.md) · [XNU reference build](xnu.md)

Start from a fresh checkout. Run commands at the repository root unless stated otherwise. Use Python 3.11+ without optimization. The checks rely on assertions. No device is needed for the default suite.

## Archived evidence

```sh
python3 tools/check.py
python3 -m unittest discover -s tests -v
python3 tools/cpu.py
```

The CPU command uses the recorded inventory by default. It compares G001 with F001 and checks that the saved assessment follows from the records. The tests also cover dropped cores, inconsistent MIDRs, incorrect RAM totals, a descriptor crossing the RAM hole and malformed Apple device-tree input.

Two optional modes are separate from this offline suite.

- `python3 tools/cpu.py --catalog /path/to/UniXNU` checks the pinned source catalog. Only default OS profile fields are counted. Independent ports and per-board overrides are outside the query.
- `python3 tools/cpu.py --read-device` uses Android Platform Tools to read sysfs, properties and process capabilities from one already authorized TB138FC on build 14.0.820 ST, slot A. Set `ADB` if needed. It never borrows the archived EL1 measurement for a different device. It does not reboot, install an app, request root or write partitions.

## Build the ARM64 probes

The recorded toolchain was Android NDK 29.0.14206865 on macOS. Set `LLVM_BIN` to the absolute directory containing clang, ld.lld and the LLVM utilities if the default NDK location differs. Build products remain under ignored directories.

```sh
bash probes/build-checkpoints.sh
```

D001 through G001 each have a checkpoint routine, a display renderer and a linker script. The script compiles and links just those routines. SHA-256 is compared with the [four recorded digests](../evidence/checkpoint-hashes.json). A compiler change can change the result. These objects depend on specific kernel addresses and do not boot independently.

The A002 exercise runs the survey against synthetic device trees. The CPU emulator stops before a reset call. The B001 and C001 sources preserve EFI application and RAM menu code as historical examples. They depend on the original EDK II integration and generated headers.

```sh
mkdir -p local
python3 -m venv local/python
export EMULATOR_PYTHON="$PWD/local/python/bin/python3"
"$EMULATOR_PYTHON" -m pip install unicorn==2.1.4
bash probes/a002/build-probe.sh
"$EMULATOR_PYTHON" probes/a002/test-probe.py
```

## Rebuild the I001 EFI lab

This optional experiment uses a Mac, Xcode tools, GNU make, flex, bison, Git, a Python 3.12 interpreter at `/usr/local/bin/python3`, the NDK above, Unicorn 2.1.4 and device-tree-compiler 1.7.2 with fdtoverlay. The tested build used dtc revision `2d10aa2afe35527728db30b35ec491ecb6959e5c`. Ensure both dtc and fdtoverlay are on PATH. Use an absolute path without spaces and fresh working directories.

Provide your own local `boot_a.img` and `dtbo_a.img` from the matching ZUI build. The [two input hashes](../efi/fixtures/baseline.sha256) are checked before parsing. Keep private inputs outside Git. The test extracts DTB 0 and applies DTBO 9 in scratch space. It never opens a block device. The data extraction and compiler steps do not require a connected tablet.

The following commands fetch public source dependencies. Review [the pins](../efi/prepare-sources.sh) before starting. The generator modifies disposable checkouts. Use a new directory rather than an existing project tree.

```sh
export I001="$PWD/efi"
export SOURCES="$PWD/local/efi-sources"
export BOARD_BUILD="$PWD/local/efi-build"
export IMAGES="/absolute/path/to/private/stock-images"
export XNU="$PWD/local/xnu"
export XNU_BOOT_H="$XNU/pexpert/pexpert/arm64/boot.h"
export EMULATOR_PYTHON="$PWD/local/python/bin/python3"
git clone --depth 1 --branch xnu-12377.121.6 https://github.com/apple-oss-distributions/xnu.git "$XNU"
test "$(git -C "$XNU" rev-parse HEAD)" = ac9718fb1af618d5ce8678d0dc6e8a58f252216f
bash efi/prepare-sources.sh
bash efi/rebuild.sh
```

The published build includes the upstream Secure Boot configuration and its pinned OpenSSL dependency. A firmware volume check matches the four test components and inspects RNG references inside the volume. The test harness supplies simulated EFI services and ARM firmware responses. This does not qualify a chain of trust on the tablet.

To repeat the EFI tests with an existing local build, keep `BOARD_BUILD` and `EMULATOR_PYTHON` set and run the following command.

```sh
bash efi/tools/replay.sh
```

The suite covers 15 cases. One tests the RNG protocol, 12 cause early aborts and two reach the ABI reader with fresh input. The 16 KiB Mach-O fixture is a small program from [args.c](../efi/abi/args.c) that checks boot arguments. It does not contain XNU. The firmware's actual TRNG service, entropy quality, IRQ delivery and persistent storage are unverified.

The public build was checked with locally cached, pinned dependency trees and a fresh OpenSSL submodule checkout. The complete dependency download from an empty machine was not tested. See [the eight hashes](../efi/results/binaries.sha256), [volume inspection](../efi/results/firmware.log) and [handoff log](../efi/results/handoff.log).

## Check private restoration records

`python3 tools/media.py /path/to/image-directory /path/to/hash-directory` checks existing files offline. The second directory must contain byte-identical `baseline.sha256` and `readback.sha256` files in the original two-space SHA-256 format. The test expects the 20 files and 4 KiB block layout described in [hardware findings](hardware.md). It checks GPT CRCs, mirrored entries, partition ranges and overlaps. It cannot recover data, establish that the hashes came from a particular tablet or verify a live device. Keep images and full manifests private.
