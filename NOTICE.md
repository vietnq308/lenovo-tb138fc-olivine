# Source provenance and notices

This independent hardware research project concerns the Lenovo TB138FC, board name olivine. Product names identify the tested hardware and software. No endorsement by a vendor or upstream project is implied.

## Source material

- The [SM8250 include](efi/dts/sm8250.dtsi) adapts the CPU topology, timer-related data, PSCI and GIC description from DevEslam1/UniXNU-pipa-macos27, revision `a68c8130b3c22e181874326ac22f9fc3cfe42118`, file `socs/sm8250/dts/sm8250.dtsi`. The source header and [BSD-2-Clause-Patent notice](licenses/pipa.txt) are retained. The [Lenovo board file](efi/dts/olivine.dts) describes the measured tablet.
- The [board generator](efi/board.py) adapts a local checkout of [uefi-j716f](https://github.com/Denis0x00/uefi-j716f/tree/247bce6b5454237165e1aef3c168ca018d56c075) and uses [Microsoft Mu](https://github.com/microsoft/mu_basecore/tree/cfb93724a06ff86ff5ba971413368a7809ee42a5). See the [firmware notice](licenses/uefi-j716f.txt), [Mu notice](licenses/mu.txt), [Mu Plus](licenses/mu_plus.txt) and [OEM sample](licenses/mu_oem_sample.txt).
- The EFI experiment integrates [UniXNU](https://github.com/UniXNU/UniXNU/tree/484b8a6c688ff05271750ee98a81ebfb4a422453) and [DarwinBoot](https://github.com/UniXNU/DarwinBoot/tree/28bf7aead2e1aa5db8433c58db5d3c9bad8bc71d). See [UniXNU](licenses/unixnu.txt), [UniXNU package](licenses/unixnu-package.txt) and [DarwinBoot](licenses/darwinboot.txt). The build toolchain also uses [libfdt](licenses/libfdt.txt), [Brotli](licenses/brotli.txt) and a pinned [OpenSSL submodule](https://github.com/openssl/openssl/tree/67b5686b4419b4cb8caa502711c41815f5279751).
- The original tablet checkpoints used an instrumented copy of the third-party Inokinoki development build for BCM2837, release v0.20210823, compared with [XNU 7195.81.3](https://github.com/apple-oss-distributions/xnu/tree/xnu-7195.81.3). No kernel image or Apple operating system is included.
- The later experiments use [Apple's published XNU sources](https://github.com/apple-oss-distributions/xnu/tree/ac9718fb1af618d5ce8678d0dc6e8a58f252216f) and the [listed driver revisions](docs/xnu.md). Obtain these separately under their respective terms. Apple SDKs, OS images, device firmware, partition files and physical device captures are excluded.

## Licensing scope

Files with SPDX identifiers retain those terms. For BSD-2-Clause-Patent, see the [license text](https://spdx.org/licenses/BSD-2-Clause-Patent.html). The notices in [licenses](licenses) preserve upstream attribution. Each applies to its respective material. No blanket license has been assigned to unmarked files in this archive.
