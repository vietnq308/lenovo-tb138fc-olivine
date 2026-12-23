ENTRY(checkpoint)
SECTIONS {
 . = 0x163268;
 .text : { KEEP(*(.text.entry)) *(.text .text.*) *(.rodata .rodata.*) }
 .rw : { *(.data .data.* .bss .bss.*) *(COMMON) }
 ASSERT(SIZEOF(.rw)==0,"unexpected data")
 ASSERT(. - 0x163268 < 0xc000,"stop size")
 /DISCARD/ : { *(.comment .eh_frame* .note*) }
}
