# AbacusForgeKit

[简体中文](README.md) | [繁體中文](README.zh-TW.md) | [English](README.en.md)

## 1. Introduction

AbacusForgeKit is a zero-dependency Python 3 abacus (zhusuan / suanpan) toolkit: set integers and decimals on an abacus, read bead states, render an ASCII frame, and walk through addition, subtraction, multiplication, and division step by step (carries, borrows, partial products, trial quotients). Values use `decimal.Decimal` internally, so there is no floating-point error. Both the traditional frame (2 upper + 5 lower beads) and the modern frame (1 upper + 4 lower) are supported; each upper bead is worth 5 and each lower bead 1.

## 2. Features

- Bead representation and I/O: digit ↔ `(upper, lower)` bead counts, parsing/formatting of `u:l,u:l,...` bead notation, non-canonical columns (e.g. 15 on one rod) and normalization.
- Integers and decimals: configurable rod count and fractional rods, ROUND_HALF_UP rounding, explicit overflow errors, negative numbers.
- Step-by-step arithmetic: column-wise carry for addition, borrow for subtraction, partial-product accumulation for multiplication, long-division trial quotients — each step carries a description, place name, carry/borrow, and a frame snapshot.
- ASCII rendering: `●` bead at the beam, `○` bead away, `═` the beam, digits and decimal point along the bottom.
- Zero dependencies, single-file module, full CLI with JSON output.

## 3. Installation

Requires Python ≥ 3.9, no third-party packages. Use the source directly:

```bash
git clone <repo-url> abacusforgekit
cd abacusforgekit
python3 -m abacusforgekit --help
```

Or install as a package: `pip install .` (provides the `abacusforgekit` command).

## 4. Quick Start

```python
from abacusforgekit import Abacus, add_steps, divide_steps

ab = Abacus(columns=13, decimal_places=2).set_value("1234.56")
print(ab.render())      # ASCII frame
print(ab.read())        # 1234.56
print(ab.notation())    # bead notation u:l,...

result, steps = add_steps(999, 1)
for s in steps:
    print(s.description)
print(result)           # 1000

result, steps = divide_steps(1, 3, precision=4)
print(result)           # 0.3333 (truncated; steps note the remainder)
```

## 5. API

| Interface | Description |
|---|---|
| `Abacus(columns=13, decimal_places=2, upper_beads=2, lower_beads=5)` | Abacus object; `set_value(v)`, `value()`/`read()`, `digits()`, `bead_state()`/`set_bead_state()`, `notation()`, `render()`, `clear()`, `copy()`, `normalize()` |
| `Column` | One rod: `upper_active`, `lower_active`, `digit`, `set_digit()`, `is_canonical` |
| `digit_to_beads(digit, upper_beads=2, lower_beads=5)` | Digit → canonical `(upper, lower)` beads |
| `beads_to_digit(upper, lower, ...)` | Beads → value (non-canonical allowed, e.g. 2 upper + 5 lower = 15) |
| `parse_bead_notation(text, columns=None, decimal_places=2, ...)` | Parse `u:l,u:l` notation (optional leading `-`) |
| `format_bead_notation(abacus, trim_leading=False)` | Format bead notation |
| `add_steps(a, b)` / `subtract_steps(a, b)` | Return `(Decimal result, list[Step])` with per-column carry/borrow |
| `multiply_steps(a, b)` | Partial-product accumulation by each multiplier digit |
| `divide_steps(a, b, precision=6)` | Long division; quotient truncated to `precision` decimals; zero divisor raises `ZeroDivisionError` |
| `Step` | Step object: `index/operation/description/position/before/after/carry/snapshot`; `to_dict()` is JSON-serializable |

Numeric inputs accept `int`, `str`, `Decimal`, and `float` (converted via `str`); invalid input raises `ValueError`/`TypeError`, exceeding capacity raises `OverflowError`.

## 6. CLI

```bash
python3 -m abacusforgekit show 1234.56            # set a value and show the frame
python3 -m abacusforgekit show 42 --json          # JSON output
python3 -m abacusforgekit show 9 --modern         # modern 1+4 frame
python3 -m abacusforgekit read 0:1,0:2 --decimals 0   # read bead notation -> 12
python3 -m abacusforgekit add 999 1               # addition steps
python3 -m abacusforgekit sub 1000 1 --snapshot   # subtraction steps + snapshots
python3 -m abacusforgekit mul 123 45              # multiplication steps
python3 -m abacusforgekit div 1 3 --precision 4   # division steps
python3 -m abacusforgekit div 1 3 --json          # steps as JSON
```

## 7. Tests

```bash
python3 -m unittest discover -s tests -v
```

54 unittests covering bead conversion, read/write and notation, rendering, arithmetic steps, and the CLI — all passing.

## 8. License

MIT, see [LICENSE](LICENSE).
