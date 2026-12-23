ENTRY(inspect)
SECTIONS {
 . = 0x1000;
 .text : { KEEP(*(.text.start)) *(.text .text.*) *(.rodata .rodata.*) }
 .data : { *(.data .data.* .bss .bss.*) *(COMMON) }
 ASSERT(SIZEOF(.data)==0,"unexpected writable data")
 ASSERT(. <= 0x4000,"oversize")
 /DISCARD/ : { *(.comment .note* .eh_frame*) }
}
