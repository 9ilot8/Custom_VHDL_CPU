# INP Project 2024 - 8-bit CPU (Brainfuck Interpreter)

This repository contains a VHDL implementation of a simple 8-bit CPU designed as a Brainfuck interpreter for the INP course (FIT VUT).

The CPU uses a finite state machine and works with synchronous RAM through separate control/data signals.

![Project diagram](24INP24.png)

## Repository contents

- `cpu.vhd` - main VHDL implementation of the CPU entity and FSM.
- `login.b` - sample Brainfuck program (prints `xtahaa00`).
- `24INP24.png` - project diagram/image.
- `requirements.txt` - Python dependencies present in this workspace.
- `parse.py` - separate Python parser experiment (not part of the VHDL CPU implementation).

## CPU overview

The CPU executes Brainfuck-like instructions read from memory and controls:

- data memory addressing and read/write
- input handshake (`IN_REQ`/`IN_VLD`)
- output handshake (`OUT_WE`/`OUT_BUSY`)
- status flags (`READY`, `DONE`)

The implementation includes:

- program counter (`PC`)
- data pointer (`PTR`)
- bracket counter for loop matching (`CNT`)
- temporary register (`TMP`)
- control FSM (`DEFAULT`, `INITIAL`, `FETCH`, `DECODE`, instruction states, `HALT`)

## Supported instructions

The decoder in `cpu.vhd` supports standard Brainfuck instructions plus custom extensions:

| Instruction | Meaning |
| --- | --- |
| `>` | Increment data pointer |
| `<` | Decrement data pointer |
| `+` | Increment current cell |
| `-` | Decrement current cell |
| `.` | Output current cell |
| `,` | Read one byte into current cell |
| `[` | Loop start |
| `]` | Loop end |
| `$` | Save current cell to temporary register (`TMP`) |
| `!` | Load `TMP` into current cell |
| `@` | Halt |
| other chars | Treated as comments/no-op |

## How to run/simulate

This repository does not include a testbench file, so simulation is done with your own harness (for example the course-provided one).

Typical flow with GHDL:

```bash
ghdl -a cpu.vhd
ghdl -a tb_cpu.vhd
ghdl -e tb_cpu
ghdl -r tb_cpu --vcd=wave.vcd
```

If you use cocotb, adapt the test runner to instantiate `cpu` and drive the memory/input/output interfaces.

## Sample program

`login.b` is an example Brainfuck program that prints:

```text
xtahaa00
```

It can be used to quickly validate basic functionality (pointer movement, arithmetic, loops, output).

## Notes

- `parse.py` is a separate Python script for SOL25 parsing and XML generation; it is not required for the CPU project.
- `requirements.txt` only applies to Python tooling, not to VHDL synthesis/simulation itself.
