<!---

This file is used to generate your project datasheet. Please fill in the information below and delete any unused
sections.

You can also include images in this folder and reference them in the markdown. Each image must be less than
512 kb in size, and the combined size of all images must be less than 1 MB.
-->

## How it works

This project implements a 4-bit arithmetic and logic unit (`tt_um_alu_top`) with a 2-bit divider and structural multiplexing:

* **Inputs (`ui_in`):** `ui_in[3:0]` provides 4-bit operand `A`, and `ui_in[7:4]` provides 4-bit operand `B`.
* **Control (`uio_in`):** `uio_in[1:0]` selects the operation (`S[1:0]`), and `uio_in[2]` selects arithmetic (`M = 0`) vs. logic (`M = 1`) mode.
* **Outputs (`uo_out`):** `uo_out[7:0]` outputs the 8-bit result `Y[7:0]` (`A + B`, `A - B`, `A * B`, 2-bit quotient/remainder, or logic results).
* **Status flags (`uio_out`):** `uio_out[3]` outputs carry-out (`COUT`), `uio_out[4]` outputs borrow-out (`BOUT`), and `uio_out[5]` outputs division-by-zero error (`ERR`).

## How to test

1. Apply 4-bit operands `A` on `ui_in[3:0]` and `B` on `ui_in[7:4]`.
2. Set mode `M` on `uio_in[2]` and operation select `S[1:0]` on `uio_in[1:0]`:
   * `M = 0, S = 0`: 4-bit addition (`A + B`) with `COUT` on `uio_out[3]`.
   * `M = 0, S = 1`: 4-bit subtraction (`A - B`) with `BOUT` on `uio_out[4]`.
   * `M = 0, S = 2`: 4x4-bit multiplication (`A * B`) on `uo_out[7:0]`.
   * `M = 0, S = 3`: 2-bit division (`A[1:0] / B[1:0]`) with quotient/remainder on `uo_out` and `ERR` on `uio_out[5]`.
   * `M = 1`: logic operations (`S=0` AND, `S=1` OR, `S=2` NAND, `S=3` NOR).
3. Read the result on `uo_out[7:0]` and status flags on `uio_out[5:3]`.

## External hardware

No external hardware is required beyond standard Tiny Tapeout inputs and outputs.

