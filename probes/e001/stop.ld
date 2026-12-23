ENTRY(prepare)
SECTIONS {
 . = 0x314000;
 .text : { KEEP(*(.text.entry)) *(.text .text.*) *(.rodata .rodata.*) }
 .rw : { *(.data .data.* .bss .bss.*) *(COMMON) }
 ASSERT(SIZEOF(.rw)==0,"unexpected data")
 ASSERT(. <= 0x318000,"diagnostic overlap")
 . = 0x318000;
 .vectors : { KEEP(*(.vectors)) }
 ASSERT(SIZEOF(.vectors)==2048,"bad vector table")
 /DISCARD/ : { *(.comment .eh_frame* .note*) }
}
resume = 0x163290;
