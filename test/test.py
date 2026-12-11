import re
from pathlib import Path

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import ClockCycles, FallingEdge, ReadOnly, Timer
from PIL import Image, ImageChops


H_DISPLAY, H_FRONT, H_SYNC, H_BACK = 640, 16, 96, 48
V_DISPLAY, V_FRONT, V_SYNC, V_BACK = 480, 10, 2, 33
H_TOTAL = H_DISPLAY + H_FRONT + H_SYNC + H_BACK
V_TOTAL = V_DISPLAY + V_FRONT + V_SYNC + V_BACK
OUTPUT = Path(__file__).parent / "output"


def bitmap_mask():
    """Decode the checked-in image data as a test fixture, LSB first per byte."""
    source = Path(__file__).parents[1] / "src" / "bitmap_rom.v"
    entries = re.findall(r"mem\[(\d+)\]\s*=\s*8'h([0-9a-fA-F]+)", source.read_text())
    memory = {int(address): int(value, 16) for address, value in entries}
    assert set(memory) == set(range(2048)), "Bitmap fixture is incomplete"
    pixels = bytes(
        255 if memory[y * 16 + x // 8] & (1 << (x % 8)) else 0
        for y in range(128)
        for x in range(128)
    )
    return Image.frombytes("L", (128, 128), pixels)


def expected_frame(mask, frame_number, tile, color):
    left, top = 200 + frame_number, 200 - frame_number
    expected = Image.new("RGB", (H_DISPLAY, V_DISPLAY))
    ink = (0, 170, 255) if color else (255, 255, 255)
    if tile:
        for y in range(top % 128 - 128, V_DISPLAY, 128):
            for x in range(left % 128 - 128, H_DISPLAY, 128):
                expected.paste(ink, (x, y, x + 128, y + 128), mask)
    else:
        expected.paste(ink, (left, top, left + 128, top + 128), mask)
    return expected


@cocotb.test()
@cocotb.parametrize(config=[0, 1, 2, 3])
async def test_project(dut, config):
    """Check complete VGA frames, motion, blanking and both input controls."""
    cocotb.start_soon(Clock(dut.clk, 40, unit="ns").start())
    dut.ena.value = 1
    dut.ui_in.value = config | 0xFC  # Unused inputs must not affect the picture.
    dut.uio_in.value = 0xAA
    dut.rst_n.value = 0
    await ClockCycles(dut.clk, 10)
    await FallingEdge(dut.clk)
    dut.rst_n.value = 1

    rgb = []
    for value in range(256):
        rgb.append(bytes((
            170 * ((value >> 0) & 1) + 85 * ((value >> 4) & 1),
            170 * ((value >> 1) & 1) + 85 * ((value >> 5) & 1),
            170 * ((value >> 2) & 1) + 85 * ((value >> 6) & 1),
        )))

    mask = bitmap_mask()
    OUTPUT.mkdir(exist_ok=True)
    # Three frames exercise movement; the other cases exercise the controls.
    for frame_number in range(3 if config == 0 else 1):
        framebuffer = bytearray()
        for y in range(V_TOTAL):
            for x in range(H_TOTAL):
                # Sample halfway through the cycle, after gate delays settle.
                await FallingEdge(dut.clk)
                await ReadOnly()
                value = int(dut.uo_out.value)
                hsync = not (H_DISPLAY + H_FRONT <= x < H_DISPLAY + H_FRONT + H_SYNC)
                vsync = not (V_DISPLAY + V_FRONT <= y < V_DISPLAY + V_FRONT + V_SYNC)
                assert (value >> 7) == hsync, f"HSync mismatch at ({x}, {y})"
                assert ((value >> 3) & 1) == vsync, f"VSync mismatch at ({x}, {y})"
                if x < H_DISPLAY and y < V_DISPLAY:
                    framebuffer.extend(rgb[value])
                else:
                    assert value & 0x77 == 0, f"RGB active during blanking at ({x}, {y})"
            assert int(dut.uio_out.value) == 0
            assert int(dut.uio_oe.value) == 0

        frame = Image.frombytes("RGB", (H_DISPLAY, V_DISPLAY), bytes(framebuffer))
        basename = f"config{config}_frame{frame_number}"
        frame.save(OUTPUT / f"{basename}.png")
        expected = expected_frame(mask, frame_number, config & 1, config & 2)
        diff = ImageChops.difference(frame, expected)
        if diff.getbbox() is not None:
            expected.save(OUTPUT / f"{basename}_expected.png")
            diff.save(OUTPUT / f"{basename}_diff.png")
            assert False, f"Rendered {basename} differs from the expected bitmap"

    # Leave the simulator in a writable phase for the next parametrized test.
    await Timer(1, unit="ns")