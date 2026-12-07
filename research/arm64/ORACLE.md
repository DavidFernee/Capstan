# A0 external encoding oracle

2026-12-07: Clang 17.0.0 (10999b6d034fe318f3d56c83bddb6572593a8bb0), target aarch64-linux-gnu, assembled the following instructions in an isolated environment; llvm-objdump -d confirmed the words.

| Assembly | Word |
|---|---|
| movz x0,#42 | d2800540 |
| movz x30,#65535,lsl #48 | d2fffffe |
| adds x0,x1,x2 | ab020020 |
| subs x0,x1,x2 | eb020020 |
| b.vs .-4 | 54ffffe6 |
| b.vs .+4 | 54000026 |
| b.vs .-1048576 | 54800006 |
| b.vs .+1048572 | 547fffe6 |
| ret x30 | d65f03c0 |

All nine positive expected words match the external assembler. This is an independent implementation oracle, not an independent reviewer or a run of the Capstan encoder. The Capstan compiler and QEMU were unavailable in the oracle environment; negative tests and actual encoder execution remain outstanding.
