"""AbacusForgeKit - 算盘/珠算工具 (zero-dependency).

Chinese suanpan model: each column has upper beads (value 5 each)
and lower beads (value 1 each).  Traditional frame: 2 upper + 5 lower.
Modern frame: 1 upper + 4 lower.  Both are supported.

Values are handled with decimal.Decimal so integers and decimals
are exact.  Arithmetic returns step-by-step bead demonstrations.
"""
from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from typing import Iterable, List, Optional, Sequence, Tuple, Union

__version__ = "1.0.0"
__all__ = [
    "Abacus", "Column", "Step", "digit_to_beads", "beads_to_digit",
    "parse_bead_notation", "format_bead_notation", "add_steps",
    "subtract_steps", "multiply_steps", "divide_steps", "main",
]

Number = Union[int, str, Decimal, float]


def _to_decimal(value: Number) -> Decimal:
    if isinstance(value, bool):
        raise TypeError("bool is not a valid abacus value")
    if isinstance(value, Decimal):
        d = value
    elif isinstance(value, int):
        d = Decimal(value)
    elif isinstance(value, float):
        d = Decimal(str(value))
    elif isinstance(value, str):
        try:
            d = Decimal(value.strip().replace(",", "").replace("_", ""))
        except InvalidOperation as exc:
            raise ValueError(f"invalid number: {value!r}") from exc
    else:
        raise TypeError(f"unsupported type: {type(value).__name__}")
    if not d.is_finite():
        raise ValueError("value must be finite")
    return d


def digit_to_beads(digit: int, upper_beads: int = 2, lower_beads: int = 5) -> Tuple[int, int]:
    """Canonical (upper_active, lower_active) for a digit 0..9 (or up to capacity)."""
    if not isinstance(digit, int) or isinstance(digit, bool):
        raise TypeError("digit must be int")
    capacity = upper_beads * 5 + lower_beads
    if digit < 0 or digit > capacity:
        raise ValueError(f"digit {digit} exceeds column capacity {capacity}")
    # Prefer using upper beads for 5s, but keep lower <= lower_beads.
    upper = min(upper_beads, digit // 5)
    lower = digit - upper * 5
    if lower > lower_beads:  # e.g. capacity edge, use more upper if available
        upper += 1
        lower -= 5
    if lower < 0 or lower > lower_beads or upper > upper_beads:
        raise ValueError(f"digit {digit} cannot be represented")
    return upper, lower


def beads_to_digit(upper_active: int, lower_active: int,
                   upper_beads: int = 2, lower_beads: int = 5) -> int:
    if not (0 <= upper_active <= upper_beads):
        raise ValueError("upper_active out of range")
    if not (0 <= lower_active <= lower_beads):
        raise ValueError("lower_active out of range")
    return upper_active * 5 + lower_active


@dataclass
class Column:
    """One rod. upper_active beads are pulled down to the beam,
    lower_active beads are pushed up to the beam."""
    upper_active: int = 0
    lower_active: int = 0
    upper_beads: int = 2
    lower_beads: int = 5

    @property
    def digit(self) -> int:
        return beads_to_digit(self.upper_active, self.lower_active,
                              self.upper_beads, self.lower_beads)

    @property
    def is_canonical(self) -> bool:
        return (self.upper_active, self.lower_active) == digit_to_beads(
            self.digit if self.digit <= 9 else 9, self.upper_beads, self.lower_beads) and self.digit <= 9

    def set_digit(self, digit: int) -> None:
        self.upper_active, self.lower_active = digit_to_beads(
            digit, self.upper_beads, self.lower_beads)

    def clear(self) -> None:
        self.upper_active = self.lower_active = 0

    def notation(self) -> str:
        return f"{self.upper_active}:{self.lower_active}"


@dataclass
class Step:
    index: int
    operation: str
    description: str
    position: Optional[int] = None      # power of ten, e.g. 0=ones, -1=tenths
    before: str = ""
    after: str = ""
    carry: int = 0
    snapshot: str = ""

    def to_dict(self) -> dict:
        return {"index": self.index, "operation": self.operation,
                "description": self.description, "position": self.position,
                "before": self.before, "after": self.after,
                "carry": self.carry, "snapshot": self.snapshot}


class Abacus:
    """A suanpan with `columns` rods; rightmost `decimal_places` are fractional."""

    def __init__(self, columns: int = 13, decimal_places: int = 2,
                 upper_beads: int = 2, lower_beads: int = 5):
        if columns < 1:
            raise ValueError("columns must be >= 1")
        if not 0 <= decimal_places < columns:
            raise ValueError("decimal_places must be in [0, columns)")
        if upper_beads not in (1, 2) or lower_beads not in (4, 5):
            raise ValueError("supported frames: 1+4 (modern) or 2+5 (traditional)")
        self.columns_count = columns
        self.decimal_places = decimal_places
        self.upper_beads = upper_beads
        self.lower_beads = lower_beads
        self.negative = False
        self.columns: List[Column] = [Column(upper_beads=upper_beads, lower_beads=lower_beads)
                                      for _ in range(columns)]

    # ---- value read/write -------------------------------------------------
    @property
    def integer_columns(self) -> int:
        return self.columns_count - self.decimal_places

    @property
    def max_value(self) -> Decimal:
        return Decimal(10) ** self.integer_columns - Decimal(1).scaleb(-self.decimal_places)

    def clear(self) -> "Abacus":
        for c in self.columns:
            c.clear()
        self.negative = False
        return self

    def set_value(self, value: Number) -> "Abacus":
        d = _to_decimal(value)
        # Round half-up to available fractional rods.
        quantum = Decimal(1).scaleb(-self.decimal_places)
        d = d.quantize(quantum, rounding=ROUND_HALF_UP)
        if abs(d) > self.max_value:
            raise OverflowError(f"{d} exceeds abacus capacity {self.max_value}")
        self.negative = d < 0
        scaled = int(abs(d).scaleb(self.decimal_places))
        digits = [int(ch) for ch in str(scaled).rjust(self.columns_count, "0")]
        for col, dig in zip(self.columns, digits):
            col.set_digit(dig)
        if scaled == 0:
            self.negative = False
        return self

    def digits(self) -> List[int]:
        return [c.digit for c in self.columns]

    def value(self) -> Decimal:
        # Columns may hold non-canonical values >9 during demos; weight them.
        total = Decimal(0)
        for i, col in enumerate(self.columns):
            power = self.integer_columns - 1 - i
            total += Decimal(col.digit).scaleb(power)
        return -total if self.negative else total

    def read(self) -> str:
        """Human reading, trailing fractional zeros trimmed."""
        v = self.value()
        s = format(v.normalize(), "f") if v != 0 else "0"
        return s

    def bead_state(self) -> List[Tuple[int, int]]:
        return [(c.upper_active, c.lower_active) for c in self.columns]

    def set_bead_state(self, state: Sequence[Tuple[int, int]]) -> "Abacus":
        if len(state) != self.columns_count:
            raise ValueError(f"expected {self.columns_count} columns, got {len(state)}")
        for col, (u, l) in zip(self.columns, state):
            # validate via beads_to_digit
            beads_to_digit(u, l, self.upper_beads, self.lower_beads)
            col.upper_active, col.lower_active = u, l
        return self

    def notation(self) -> str:
        sign = "-" if self.negative else ""
        return sign + ",".join(c.notation() for c in self.columns)

    def copy(self) -> "Abacus":
        other = Abacus(self.columns_count, self.decimal_places,
                       self.upper_beads, self.lower_beads)
        other.negative = self.negative
        other.set_bead_state(self.bead_state())
        return other

    def normalize(self) -> "Abacus":
        """Carry non-canonical columns (>9) leftwards into canonical digits."""
        return self.set_value(self.value())

    # ---- rendering ---------------------------------------------------------
    def render(self) -> str:
        """ASCII picture. ● = bead at beam (active), ○ = away, ═ beam."""
        lines: List[str] = []
        # upper section, top row first
        for row in range(self.upper_beads):
            cells = []
            for c in self.columns:
                # inactive upper beads sit at top, active at bottom of upper section
                inactive = self.upper_beads - c.upper_active
                cells.append("○" if row < inactive else "●")
            lines.append(" ".join(cells))
        lines.append("═" * (self.columns_count * 2 - 1))
        for row in range(self.lower_beads):
            cells = []
            for c in self.columns:
                cells.append("●" if row < c.lower_active else "○")
            lines.append(" ".join(cells))
        # digit row with decimal point marker
        digs = []
        for i, c in enumerate(self.columns):
            d = str(c.digit) if c.digit <= 9 else "*"
            if self.decimal_places and i == self.integer_columns - 1:
                d += "."
            digs.append(d)
        lines.append(" ".join(digs))
        if self.negative:
            lines[0] = "- " + lines[0]
        return "\n".join(lines)

    def __repr__(self) -> str:
        return f"Abacus({self.read()}, columns={self.columns_count}, decimal_places={self.decimal_places})"

    def __eq__(self, other) -> bool:
        if isinstance(other, Abacus):
            return self.value() == other.value()
        try:
            return self.value() == _to_decimal(other)
        except Exception:
            return NotImplemented


def parse_bead_notation(text: str, columns: Optional[int] = None,
                        decimal_places: int = 2, upper_beads: int = 2,
                        lower_beads: int = 5) -> Abacus:
    """Parse 'u:l,u:l,...' (optionally leading '-') into an Abacus."""
    s = text.strip()
    negative = s.startswith("-")
    if negative:
        s = s[1:]
    parts = [p.strip() for p in s.split(",") if p.strip() != ""]
    if not parts:
        raise ValueError("empty bead notation")
    state = []
    for p in parts:
        if ":" not in p:
            raise ValueError(f"bad column notation: {p!r} (expected upper:lower)")
        u, l = p.split(":", 1)
        state.append((int(u), int(l)))
    n = columns if columns is not None else len(state)
    if len(state) < n:  # left-pad with zero columns
        state = [(0, 0)] * (n - len(state)) + state
    ab = Abacus(n, decimal_places, upper_beads, lower_beads)
    ab.set_bead_state(state)
    ab.negative = negative and ab.value() != 0
    return ab


def format_bead_notation(abacus: Abacus, trim_leading: bool = False) -> str:
    if not trim_leading:
        return abacus.notation()
    state = abacus.bead_state()
    keep_from = abacus.integer_columns - 1
    for i in range(abacus.integer_columns):
        if state[i] != (0, 0):
            keep_from = i
            break
    sign = "-" if abacus.negative else ""
    return sign + ",".join(f"{u}:{l}" for u, l in state[keep_from:])


# ---- arithmetic with steps --------------------------------------------------
def _place_name(power: int) -> str:
    names = {0: "个位", 1: "十位", 2: "百位", 3: "千位", 4: "万位",
             5: "十万位", 6: "百万位", 7: "千万位", 8: "亿位",
             -1: "十分位", -2: "百分位", -3: "千分位", -4: "万分位"}
    return names.get(power, f"10^{power}位")


def _scaled_int(d: Decimal, places: int) -> int:
    return int(d.scaleb(places).to_integral_value(rounding=ROUND_HALF_UP))


def _make(columns: int, places: int, value: Decimal) -> Abacus:
    return Abacus(columns, places).set_value(value)


def _needed_columns(values: Sequence[Decimal], places: int) -> int:
    int_digits = 1
    for v in values:
        s = format(abs(v), "f").split(".")[0].lstrip("0")
        int_digits = max(int_digits, len(s))
    return int_digits + places + 1  # headroom for carry


def add_steps(a: Number, b: Number, decimal_places: int = 2) -> Tuple[Decimal, List[Step]]:
    """Column-by-column addition demo (珠算加法, right to left with carry)."""
    da, db = _to_decimal(a), _to_decimal(b)
    places = max(decimal_places, -min(da.as_tuple().exponent, db.as_tuple().exponent, 0))
    result = da + db
    cols = _needed_columns([da, db, result], places)
    work = _make(cols, places, da)
    steps = [Step(0, "add", f"置数 {work.read()} 于算盘", before="", after=work.read(),
                  snapshot=work.render())]
    if da < 0 or db < 0:
        # Sign handling: fall back to magnitude demo via subtraction logic note.
        steps.append(Step(1, "add", "含负数: 按符号规则处理, 结果直接置数",
                          before=work.read(), after=format(result.normalize(), "f") if result else "0"))
        work.set_value(result)
        steps[-1].snapshot = work.render()
        return result, steps
    ai, bi = _scaled_int(da, places), _scaled_int(db, places)
    carry = 0
    idx = 1
    for pos in range(cols):  # pos 0 = rightmost
        power = pos - places
        bd = (bi // 10 ** pos) % 10
        if bd == 0 and carry == 0:
            continue
        before = work.read()
        col_idx = cols - 1 - pos
        cur = work.columns[col_idx].digit
        total = cur + bd + carry
        new_digit, new_carry = total % 10, total // 10
        work.columns[col_idx].set_digit(new_digit)
        desc = (f"{_place_name(power)}: {cur} + {bd}"
                + (f" + 进位{carry}" if carry else "")
                + f" = {total}" + (f", 本位留{new_digit}, 向左进{new_carry}" if new_carry else f", 拨珠为{new_digit}"))
        steps.append(Step(idx, "add", desc, position=power, before=before,
                          after=work.read() if not new_carry else "(待进位)",
                          carry=new_carry, snapshot=work.render()))
        idx += 1
        carry = new_carry
    work.set_value(result)
    steps.append(Step(idx, "add", f"完成: {da} + {db} = {result}",
                      after=work.read(), snapshot=work.render()))
    return result, steps


def subtract_steps(a: Number, b: Number, decimal_places: int = 2) -> Tuple[Decimal, List[Step]]:
    da, db = _to_decimal(a), _to_decimal(b)
    places = max(decimal_places, -min(da.as_tuple().exponent, db.as_tuple().exponent, 0))
    result = da - db
    cols = _needed_columns([da, db, result], places)
    work = _make(cols, places, da)
    steps = [Step(0, "subtract", f"置数 {work.read()} 于算盘", after=work.read(),
                  snapshot=work.render())]
    if da < 0 or db < 0 or result < 0:
        steps.append(Step(1, "subtract", "结果为负或含负数: 按符号规则处理, 结果直接置数",
                          before=work.read(), after=format(result.normalize(), "f") if result else "0"))
        work.set_value(result)
        steps[-1].snapshot = work.render()
        return result, steps
    ai, bi = _scaled_int(da, places), _scaled_int(db, places)
    borrow = 0
    idx = 1
    for pos in range(cols):
        power = pos - places
        bd = (bi // 10 ** pos) % 10
        if bd == 0 and borrow == 0:
            continue
        before = work.read()
        col_idx = cols - 1 - pos
        cur = work.columns[col_idx].digit
        total = cur - bd - borrow
        if total < 0:
            new_digit, new_borrow = total + 10, 1
            desc = (f"{_place_name(power)}: {cur} - {bd}"
                    + (f" - 借位{borrow}" if borrow else "")
                    + f" 不够减, 向左借1当10, 本位得{new_digit}")
        else:
            new_digit, new_borrow = total, 0
            desc = f"{_place_name(power)}: {cur} - {bd}" + (f" - 借位{borrow}" if borrow else "") + f" = {new_digit}, 拨珠为{new_digit}"
        work.columns[col_idx].set_digit(new_digit)
        steps.append(Step(idx, "subtract", desc, position=power, before=before,
                          after=work.read(), carry=-new_borrow, snapshot=work.render()))
        idx += 1
        borrow = new_borrow
    work.set_value(result)
    steps.append(Step(idx, "subtract", f"完成: {da} - {db} = {result}",
                      after=work.read(), snapshot=work.render()))
    return result, steps


def multiply_steps(a: Number, b: Number, decimal_places: int = 4) -> Tuple[Decimal, List[Step]]:
    da, db = _to_decimal(a), _to_decimal(b)
    result = da * db
    places = max(decimal_places, -(da.as_tuple().exponent + db.as_tuple().exponent))
    cols = _needed_columns([result], min(places, 6)) + 2
    places = min(places, cols - 2)
    work = Abacus(cols, places)
    steps = [Step(0, "multiply", f"清盘, 准备计算 {da} × {db}", after="0", snapshot=work.render())]
    # Partial products by each digit of |b| scaled.
    b_places = max(0, -db.as_tuple().exponent)
    b_int = _scaled_int(abs(db), b_places)
    running = Decimal(0)
    idx = 1
    digits_b = str(b_int)
    for i, ch in enumerate(reversed(digits_b)):
        d = int(ch)
        power = i - b_places
        if d == 0:
            steps.append(Step(idx, "multiply", f"{_place_name(power)}为0, 跳过", position=power,
                              before=work.read(), after=work.read(), snapshot=work.render()))
            idx += 1
            continue
        partial = abs(da) * d * (Decimal(10) ** power)
        running += partial
        before = work.read()
        work.set_value(running if (da >= 0) == (db >= 0) else -running)
        steps.append(Step(idx, "multiply",
                          f"{_place_name(power)}数字{d}: {abs(da)} × {d} × 10^{power} = {partial}, 累加到盘面",
                          position=power, before=before, after=work.read(), snapshot=work.render()))
        idx += 1
    work.set_value(result)
    steps.append(Step(idx, "multiply", f"完成: {da} × {db} = {result}",
                      after=work.read(), snapshot=work.render()))
    return result, steps


def divide_steps(a: Number, b: Number, precision: int = 6) -> Tuple[Decimal, List[Step]]:
    da, db = _to_decimal(a), _to_decimal(b)
    if db == 0:
        raise ZeroDivisionError("division by zero")
    if precision < 0:
        raise ValueError("precision must be >= 0")
    sign = -1 if (da < 0) != (db < 0) else 1
    dividend, divisor = abs(da), abs(db)
    # Long division on scaled integers.
    scale = max(0, -divisor.as_tuple().exponent)
    div_int = _scaled_int(divisor, scale)
    # quotient digits with `precision` fractional digits (truncated, then note remainder)
    scaled_dividend = dividend.scaleb(scale + precision)
    q_int = int(scaled_dividend // div_int)
    remainder_scaled = scaled_dividend - Decimal(q_int * div_int)
    result = (Decimal(q_int).scaleb(-precision)) * sign
    cols = max(13, len(str(q_int)) + 2)
    places = min(precision, cols - 2)
    work = Abacus(cols, places)
    steps = [Step(0, "divide", f"置被除数 {da}, 除数 {db}, 求商至小数点后{precision}位",
                  after="0", snapshot=work.render())]
    # Digit-by-digit long division narration.
    rem = dividend.scaleb(scale)
    # integer part first, then fractional
    int_part = int(rem // div_int) if div_int else 0
    steps.append(Step(1, "divide", f"整数部分: {dividend} ÷ {divisor} 商 {int_part}",
                      position=0, after=str(int_part * sign)))
    r = rem - Decimal(int_part * div_int)
    idx = 2
    frac_digits = []
    for i in range(1, precision + 1):
        r *= 10
        d = int(r // div_int)
        frac_digits.append(str(d))
        r -= Decimal(d * div_int)
        steps.append(Step(idx, "divide",
                          f"{_place_name(-i)}: 余数×10 后试商得 {d}, 新余数 {r}",
                          position=-i, after="".join(frac_digits)))
        idx += 1
        if r == 0:
            steps.append(Step(idx, "divide", "余数为0, 除尽", position=-i))
            idx += 1
            break
    try:
        work.set_value(result)
    except OverflowError:
        work = Abacus(len(str(abs(q_int))) + places + 1, places).set_value(result)
    steps.append(Step(idx, "divide",
                      f"完成: {da} ÷ {db} ≈ {result}" + ("" if r == 0 else f" (余数未尽, 截断至{precision}位小数)"),
                      after=work.read(), snapshot=work.render()))
    return result, steps


# ---- CLI --------------------------------------------------------------------
def _print_steps(result: Decimal, steps: List[Step], as_json: bool, show_snapshot: bool) -> None:
    if as_json:
        print(json.dumps({"result": str(result),
                          "steps": [s.to_dict() for s in steps]},
                         ensure_ascii=False, indent=2))
        return
    for s in steps:
        print(f"[{s.index}] {s.description}")
        if show_snapshot and s.snapshot:
            print(s.snapshot)
            print()
    print(f"结果: {result}")


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(prog="abacusforgekit",
                                     description="算盘/珠算工具: 珠位读写与加减乘除步骤演示")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("show", help="把数值拨到算盘上并显示")
    p.add_argument("value")
    p.add_argument("--columns", type=int, default=13)
    p.add_argument("--decimals", type=int, default=2)
    p.add_argument("--modern", action="store_true", help="现代算盘 1上珠+4下珠")
    p.add_argument("--json", action="store_true")

    p = sub.add_parser("read", help="读取珠位记法 u:l,u:l,... 的数值")
    p.add_argument("notation")
    p.add_argument("--decimals", type=int, default=2)
    p.add_argument("--modern", action="store_true")

    for name, help_text in [("add", "加法步骤"), ("sub", "减法步骤"),
                            ("mul", "乘法步骤"), ("div", "除法步骤")]:
        p = sub.add_parser(name, help=help_text)
        p.add_argument("a")
        p.add_argument("b")
        p.add_argument("--json", action="store_true")
        p.add_argument("--snapshot", action="store_true", help="每步显示盘面")
        if name == "div":
            p.add_argument("--precision", type=int, default=6)

    args = parser.parse_args(argv)
    try:
        if args.command == "show":
            ub, lb = (1, 4) if args.modern else (2, 5)
            ab = Abacus(args.columns, args.decimals, ub, lb).set_value(args.value)
            if args.json:
                print(json.dumps({"value": ab.read(), "notation": ab.notation(),
                                  "beads": ab.bead_state(), "render": ab.render()},
                                 ensure_ascii=False, indent=2))
            else:
                print(ab.render())
                print(f"读数: {ab.read()}  珠位: {format_bead_notation(ab, trim_leading=True)}")
        elif args.command == "read":
            ub, lb = (1, 4) if args.modern else (2, 5)
            ab = parse_bead_notation(args.notation, decimal_places=args.decimals,
                                     upper_beads=ub, lower_beads=lb)
            print(ab.render())
            print(f"读数: {ab.read()}")
        elif args.command == "add":
            _print_steps(*add_steps(args.a, args.b), args.json, args.snapshot)
        elif args.command == "sub":
            _print_steps(*subtract_steps(args.a, args.b), args.json, args.snapshot)
        elif args.command == "mul":
            _print_steps(*multiply_steps(args.a, args.b), args.json, args.snapshot)
        elif args.command == "div":
            _print_steps(*divide_steps(args.a, args.b, args.precision), args.json, args.snapshot)
    except (ValueError, OverflowError, ZeroDivisionError, TypeError) as exc:
        print(f"错误: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
