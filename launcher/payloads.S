/* Embeds the two component payloads, unmodified, into the launcher.
 * KSTUFF_ELF and BACKPORK_ELF are passed by the Makefile as quoted paths.
 *
 * SPDX-License-Identifier: GPL-3.0-or-later
 */
    .section .rodata
    .balign 16
    .globl kstuff_elf_start
    .globl kstuff_elf_end
kstuff_elf_start:
    .incbin KSTUFF_ELF
kstuff_elf_end:

    .balign 16
    .globl backpork_elf_start
    .globl backpork_elf_end
backpork_elf_start:
    .incbin BACKPORK_ELF
backpork_elf_end:

#if defined(__linux__) || defined(__ELF__)
    .section .note.GNU-stack,"",@progbits
#endif
