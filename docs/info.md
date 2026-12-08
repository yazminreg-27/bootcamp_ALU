<!---
This file is used to generate your project datasheet. Please fill in the information below.
--->

## How it works

Este diseño implementa una ALU de 4 bits por operando (`A = ui_in[3:0]`, `B = ui_in[7:4]`) con salida de 8 bits (`uo_out`) y banderas de estado en `uio_out`.
- Modo aritmético (`M = 0`): `S = 00` suma de 4 bits (`cout_sum` en `uio_out[3]`), `S = 01` resta de 4 bits (`bout_sub` en `uio_out[4]`), `S = 10` multiplicación de 4x4 bits y `S = 11` división de 2 bits con indicador de error por divisor cero (`err_div` en `uio_out[5]`).
- Modo lógico (`M = 1`): `S = 00` AND, `S = 01` OR, `S = 10` NAND y `S = 11` NOR.

## How to test

Aplica los valores de `A` y `B` en `ui_in`, selecciona el modo `M` en `uio_in[2]` y la operación `S` en `uio_in[1:0]`, y lee el resultado en `uo_out` junto con las banderas en `uio_out[5:3]`.
