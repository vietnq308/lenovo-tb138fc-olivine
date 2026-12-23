ENTRY(_start)
SECTIONS {
  . = 0;
  .image : { KEEP(*(.text.start)) *(.text .text.*) *(.rodata .rodata.*) *(.data .data.*) }
  .bss : { *(.bss .bss.*) *(COMMON) }
  image_size = .;
  ASSERT(SIZEOF(.bss) == 0, "No implicit BSS on bare metal")
  ASSERT(image_size < 0x10000, "Image too large")
  /DISCARD/ : { *(.comment) *(.note*) *(.eh_frame*) }
}
