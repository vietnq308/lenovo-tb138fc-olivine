# Hardware findings

[Overview](../README.md) · [Offline tests](reproduce.md)

The observations below come from one TB138FC on ZUI 14.0.820 ST. An inherited framebuffer, firmware memory descriptors and an early kernel checkpoint were observed on the tablet. The I001 firmware bundle and later host tests were never installed on it.

## Physical memory

A002 printed hexadecimal address and length pairs on the display. The [transcription](../efi/fixtures/a002.json) preserves the values in screen order. All intervals below have an exclusive end.

| Region | Start | End | Notes |
| --- | --- | --- | --- |
| Bank 0 | `0x80000000` | `0xBBB00000` | 955 MiB, includes reserved areas |
| Hole | `0xBBB00000` | `0xC0000000` | 69 MiB excluded from the UEFI map |
| Bank 1 | `0xC0000000` | `0x280000000` | 7 GiB, includes reserved areas |
| Inherited display | `0x9C000000` | `0x9E300000` | 35 MiB reserved |
| Lab conventional window | `0xD0000000` | `0xE8000000` | 384 MiB within bank 1 |

The bank lengths sum to `0x1FBB00000`. Rounding the total to the advertised capacity hides the hole. The loader was limited to a 256 MiB allocation within the lab window. These figures describe overlapping views of memory. They must not be added together.

The framebuffer is 2560 × 1536 at 32 bits per pixel, with 10,240 bytes per row. [Android input capabilities](../efi/fixtures/touch.json) report portrait dimensions for touch and pen. Rotation direction and input delivery under XNU remain untested.

## CPU and translation

The [F001 and G001 records](../evidence/hardware.json) are screen transcriptions. F001 recorded a counter frequency of 19.2 MHz. G001 sampled ISAR1, ISAR2, TCR and MIDR in [assembly](../probes/g001/stop.S). The MMU experiment validated a high mapping with 16 KiB pages and a low identity mapping with 4 KiB pages. It did not establish that a complete kernel runs with that combination.

| Android CPUs | MIDR | REVIDR | CPUFreq maximum |
| --- | --- | --- | --- |
| 0–3 | `0x51df805e` | `0x1f` | 1,804,800 kHz |
| 4–6 | `0x411fd0d0` | `0x03` | 2,419,200 kHz |
| 7 | `0x411fd0d0` | `0x03` | 3,187,200 kHz |

The boot MIDR matches the first group. It does not identify a unique logical CPU. The second MIDR matches Cortex-A77 in the [Linux CPU type definitions](https://github.com/torvalds/linux/blob/master/arch/arm64/include/asm/cputype.h). [Arm's Cortex-A77 manual, figure 13-49](https://documentation-service.arm.com/static/64ac62b4df6cd61d528c60a0#page=191) marks the relevant ISAR1 fields as reserved zero. No per-core ISAR2 samples exist for CPUs 4–7.

[Linux feature reporting](https://docs.kernel.org/arch/arm64/cpu-feature-registers.html) can expose a system-wide capability set. The [Android HWCAP](https://www.kernel.org/doc/html/latest/arch/arm64/elf_hwcaps.html) value of `0x119fff` is a separate observation from the single EL1 measurement. Neither reading provides evidence that the boot CPU meets the required PAC feature set.

## Board-specific work

The reference Xiaomi Pad 6 description contributed CPU, PSCI and GIC layout information. The Lenovo memory map, reservations, display and peripheral descriptions were checked separately against the device. The [board DTS](../efi/dts/olivine.dts) retains the UFS, SPI, touch, display and GPU addresses as disabled nodes. The [SoC include](../efi/dts/sm8250.dtsi) supplies the CPU topology and interrupt controller. No Xiaomi partition layout is assumed.

The GIC distributor is at `0x17A00000`. The eight redistributor frames start at `0x17A60000` with a stride of `0x20000`. Virtual timer PPI 11 corresponds to INTID 27. Matching these ranges in a host test does not demonstrate delivery of a physical interrupt.

## Storage and recovery

The tested tablet returned to ZUI on slot A. Following each of F001 and G001, recovery A was restored and 20 records matched the original reads. The comparison covered boot, recovery, DTBO and vbmeta for both slots, plus primary and backup GPTs for six UFS logical units. The total was 461,774,848 bytes. This did not cover user data or every partition.

The [offline GPT analysis](../evidence/media.json) found no unallocated extent on LUN 0. The largest gap on any other LUN was 632,041,472 bytes. Its availability for reuse has not been established. Free space inside Android's data filesystem does not establish a free partition. Recovery A is 100 MiB.

The [UFS inventory](../xnu/reference/results/storage.json) describes the two-lane Qualcomm controller and QMP v4 PHY. The pinned UniXNU catalog's ShengUfs entry targets SM8550 with a different board layout. No UFS driver was exercised against the Lenovo hardware. The project has no automatic rollback path.
