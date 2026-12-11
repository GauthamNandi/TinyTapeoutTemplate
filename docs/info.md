<!---

This file is used to generate your project datasheet. Please fill in the information below and delete any unused
sections.

You can also include images in this folder and reference them in the markdown. Each image must be less than
512 kb in size, and the combined size of all images must be less than 1 MB.
-->

## How it works

This design generates a 640 by 480 VGA image at approximately 60 Hz using a
25.175 MHz input clock. A 128 by 128 monochrome bitmap bounces around the
screen. Horizontal and vertical sync are active low.

Set `ui[0]` high to repeat the bitmap across the screen instead of displaying
one copy. Set `ui[1]` high to enable the color palette; the color changes when
the moving bitmap reaches a display edge. With `ui[1]` low, the bitmap is white.
The remaining dedicated inputs are unused, and all bidirectional pins are inputs.

## How to test

Connect a TinyVGA PMOD to the output pins and supply a 25.175 MHz clock. Select
the project and pulse `rst_n` low for at least two clock cycles. With `ui[1:0]`
set to zero, a white bitmap should move across a black background. Try all four
settings of `ui[1:0]` to check the tiling and color controls.

The outputs are `uo[0]` = R1, `uo[1]` = G1, `uo[2]` = B1, `uo[3]` = vertical
sync, `uo[4]` = R0, `uo[5]` = G0, `uo[6]` = B0, and `uo[7]` = horizontal sync.
R1, G1, and B1 are the most significant color bits.

For simulation, run `make -B` in `test/`. The Cocotb tests check VGA sync timing,
rendered pixels, and configuration inputs. Run `make -B GATES=yes` after placing
the hardened netlist at `test/gate_level_netlist.v` and setting `PDK_ROOT`.

## External hardware

A TinyVGA PMOD (or equivalent VGA resistor DAC), a VGA monitor, and a clock source.
