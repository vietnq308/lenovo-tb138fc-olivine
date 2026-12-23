# Lenovo TB138FC · olivine

ARM64 boot research for the Lenovo XiaoXin Pad Pro 2022 with a Snapdragon 870, 8 GB RAM, 128 GB UFS and ZUI 14.0.820 ST.

**Native macOS has not booted on this tablet.** The hardware reached an early memory-management checkpoint in an instrumented XNU 7195.81.3 development kernel. The later XNU 12377.121.6 work ran on a Mac. This repository contains source code, measurements and offline tests. It contains no installer or flashable image.

[Hardware findings](docs/hardware.md) · [Reproduce the tests](docs/reproduce.md) · [XNU reference build](docs/xnu.md) · [Sources and notices](NOTICE.md)

## What ran on the tablet

| Stage | Observation | Evidence |
| --- | --- | --- |
| A002 | The survey identified two RAM banks, a 69 MiB gap and a 35 MiB display reservation. | [Display transcription](efi/fixtures/a002.json) |
| B001 | An AArch64 EFI application reported 49 memory descriptors and working GOP at 2560 × 1536. | [EFI application](probes/b001/Olivine.c) |
| C001 | UniXNU handed control to an EFI test application in RAM. | [Handoff check](probes/c001/Olivine.c) |
| D001–E001 | XNU built the initial page tables, enabled the MMU and reached `arm_init`. | [D001](probes/d001/stop.c) · [E001](probes/e001/stop.c) |
| F001–G001 | The diagnostic reached the first nine instructions of `arm_vm_init`. The high mapping used 16 KiB pages. | [Checkpoint](probes/g001/stop.S) · [Recorded observations](evidence/hardware.json) |

The last checkpoint stops before the kernel completes virtual memory initialization. No macOS userspace, login screen, working UFS driver or graphics acceleration was observed.

## Why progress stopped

The [UniXNU macOS 27.3 profile](https://unixnu.com/porting/macos) targets build `26C5035r`. It [requires hardware pointer authentication](https://unixnu.com/porting/arm64e) on every enabled CPU. The boot core reported `ID_AA64ISAR1_EL1 = 0x100001` and `ID_AA64ISAR2_EL1 = 0`. Neither address nor generic pointer authentication was advertised. Android also reported neither PACA nor PACG. Only **one** CPU was sampled directly at EL1. See the [CPU inventory](tools/inventory.json) for the scope of each observation.

The reference kernel build also stopped on missing entitlement headers. No compatible storage path has been validated for this board. A 16 KiB mapping alone does not establish macOS compatibility.

## Run the offline checks

Use Python 3.11 or later from the repository root. These two commands use the standard library and the included records. They need no tablet, network, Apple SDK or firmware.

```sh
python3 tools/check.py
python3 -m unittest discover -s tests -v
```

A successful check ends with `PASS  Archived records are consistent. Native macOS was not reached.` It checks the internal consistency of the archived observations. It cannot repeat a physical boot or read back a partition.

## Reuse the work

- [Board description](efi/dts/olivine.dts) and [memory checks](efi/OlivineGuard.h) document the specific panel, RAM, GICv3, timer and disabled peripherals.
- [ARM64 probes](probes) cover the RAM survey, EFI applications and kernel checkpoints. [Build the checkpoint code](docs/reproduce.md#build-the-arm64-probes) without obtaining a kernel.
- [EFI lab](efi) contains the board generator, the experimental ARM firmware RNG driver and a simulated handoff to a small ABI reader.
- [XNU experiments](xnu) contain the host reader, build scripts, selected object metadata and driver input tests. [Recorded build errors](xnu/reference/results/build.log) are included.
- [Offline GPT verifier](tools/media.py) accepts private local inputs. The repository publishes only [aggregate storage results](evidence/media.json).

> [!WARNING]
> The probes assume specific physical addresses and firmware behavior. Do not flash these sources or build products. The tested unit had an unusable slot B. Restoring recovery required a separate recovery path. No recovery images, partition dumps, device-writing scripts, Apple system files or private keys are distributed here.

## Contributing

Useful reports include the exact board code, RAM variant, firmware build, the test stage and whether the result came from hardware or a host test. Please remove serial numbers, account details, keys, personal files and unredacted logs. Reports of a complete boot should identify the kernel and the furthest verified userspace process. Keep authentication and integrity checks intact.
