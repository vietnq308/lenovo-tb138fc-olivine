#!/bin/bash
set -eu
cd "$(dirname "$0")"
BIN=${LLVM_BIN:-"$HOME/Library/Android/sdk/ndk/29.0.14206865/toolchains/llvm/prebuilt/darwin-x86_64/bin"}
mkdir -p build
"$BIN/clang" --target=aarch64-none-elf -march=armv8-a -mstrict-align -mgeneral-regs-only -O2 -fpie -ffreestanding -fno-builtin -fno-stack-protector -Wall -Wextra -Werror -c probe/probe.c -o build/probe.o
"$BIN/clang" --target=aarch64-none-elf -c probe/start.S -o build/start.o
"$BIN/ld.lld" -T probe/layout.ld build/start.o build/probe.o -o build/probe.elf
"$BIN/llvm-objcopy" -O binary build/probe.elf build/probe.bin
"$BIN/llvm-nm" -n build/probe.elf >build/symbols
"$BIN/llvm-readelf" -r build/probe.elf
"$BIN/llvm-objdump" -d build/probe.elf >build/probe.asm
