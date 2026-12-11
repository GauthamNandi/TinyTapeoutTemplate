# Sample testbench for a Tiny Tapeout project

This is a sample testbench for a Tiny Tapeout project. It uses [cocotb](https://docs.cocotb.org/en/stable/) to drive the DUT and check the outputs.
See below to get started or for more information, check the [website](https://tinytapeout.com/hdl/testing/).

## Setting up

The [Makefile](Makefile) lists all four design sources, and [tb.v](tb.v)
instantiates `tt_um_GauthamNandi_testproject` for both RTL and gate-level simulation.

Install the dependencies from `requirements.txt` and make sure Icarus Verilog
and GNU Make are available. The tests exercise all four settings of the tiling
and color inputs. They check sync pulses, blanking, unused outputs, rendered
pixels, and movement over three frames. Expected images are calculated from the
checked-in bitmap data; no separate reference-image download is needed.

## How to run

To run the RTL simulation:

```sh
make -B
```

To run gatelevel simulation, first harden your project and copy `../runs/wokwi/results/final/verilog/gl/{your_module_name}.v` to `gate_level_netlist.v`.

Then run:

```sh
make -B GATES=yes
```

If you wish to save the waveform in VCD format instead of FST format, edit tb.v to use `$dumpfile("tb.vcd");` and then run:

```sh
make -B FST=
```

This will generate `tb.vcd` instead of `tb.fst`.

Rendered frames are saved in `output/`. A pixel mismatch also saves an expected
image and a difference image there. To check the test result explicitly, run:

```sh
python -m cocotb_tools.check_results results.xml
```

## How to view the waveform file

Using GTKWave

```sh
gtkwave tb.fst tb.gtkw
```

Using Surfer

```sh
surfer tb.fst
```
