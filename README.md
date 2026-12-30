# AbacusForgeKit

[简体中文](README.md) | [繁體中文](README.zh-TW.md) | [English](README.en.md)

## 1. 简介

AbacusForgeKit 是零依赖 Python 3 算盘/珠算工具：把整数与小数拨到算盘上、读取珠位、渲染 ASCII 盘面，并逐步演示加、减、乘、除的拨珠过程（进位、借位、部分积、试商）。数值内部用 `decimal.Decimal` 精确表示，不受浮点误差影响。支持传统算盘（2 上珠 + 5 下珠）与现代算盘（1 上珠 + 4 下珠），上珠每颗代表 5，下珠每颗代表 1。

## 2. 特性

- 珠位表示与读写：数字 ↔ `(上珠数, 下珠数)`、珠位记法 `u:l,u:l,...` 的解析与格式化，含非规范珠位（如一档 15）与归一化进位。
- 整数与小数：可配置档数与小数档数，半入（ROUND_HALF_UP）舍入，溢出明确报错，支持负数。
- 四则运算步骤：加法逐档进位、减法逐档借位、乘法按位部分积累加、除法长除法试商，每步含中文说明、位名、进/借位与盘面快照。
- ASCII 盘面渲染：`●` 为靠梁珠、`○` 为离梁珠、`═` 为梁，底部标数字与小数点。
- 零依赖、单文件模块，附完整 CLI 与 JSON 输出。

## 3. 安装

需要 Python ≥ 3.9，无第三方依赖。直接使用源码：

```bash
git clone <repo-url> abacusforgekit
cd abacusforgekit
python3 -m abacusforgekit --help
```

或以包方式安装：`pip install .`（提供 `abacusforgekit` 命令）。

## 4. 快速开始

```python
from abacusforgekit import Abacus, add_steps, divide_steps

ab = Abacus(columns=13, decimal_places=2).set_value("1234.56")
print(ab.render())      # ASCII 盘面
print(ab.read())        # 1234.56
print(ab.notation())    # 珠位记法 u:l,...

result, steps = add_steps(999, 1)
for s in steps:
    print(s.description)
print(result)           # 1000

result, steps = divide_steps(1, 3, precision=4)
print(result)           # 0.3333（截断，步骤中注明余数未尽）
```

## 5. API

| 接口 | 说明 |
|---|---|
| `Abacus(columns=13, decimal_places=2, upper_beads=2, lower_beads=5)` | 算盘对象；`set_value(v)` 拨数、`value()`/`read()` 读数、`digits()`、`bead_state()`/`set_bead_state()`、`notation()`、`render()`、`clear()`、`copy()`、`normalize()` |
| `Column` | 单档：`upper_active`、`lower_active`、`digit`、`set_digit()`、`is_canonical` |
| `digit_to_beads(digit, upper_beads=2, lower_beads=5)` | 数字 → 规范珠位 `(上, 下)` |
| `beads_to_digit(upper, lower, ...)` | 珠位 → 数值（允许非规范，如 2 上 5 下 = 15） |
| `parse_bead_notation(text, columns=None, decimal_places=2, ...)` | 解析 `u:l,u:l` 记法（可带负号） |
| `format_bead_notation(abacus, trim_leading=False)` | 格式化珠位记法 |
| `add_steps(a, b)` / `subtract_steps(a, b)` | 返回 `(Decimal 结果, list[Step])`，逐档进/借位 |
| `multiply_steps(a, b)` | 按乘数各位部分积累加演示 |
| `divide_steps(a, b, precision=6)` | 长除法试商，商截断到指定小数位；除数为 0 抛 `ZeroDivisionError` |
| `Step` | 步骤对象：`index/operation/description/position/before/after/carry/snapshot`，`to_dict()` 可 JSON 序列化 |

数值入参接受 `int`、`str`、`Decimal`、`float`（float 经字符串转换）；非法输入抛 `ValueError`/`TypeError`，超容量抛 `OverflowError`。

## 6. CLI

```bash
python3 -m abacusforgekit show 1234.56            # 拨数并显示盘面
python3 -m abacusforgekit show 42 --json          # JSON 输出
python3 -m abacusforgekit show 9 --modern         # 现代算盘 1+4
python3 -m abacusforgekit read 0:1,0:2 --decimals 0   # 读珠位记法 → 12
python3 -m abacusforgekit add 999 1               # 加法步骤
python3 -m abacusforgekit sub 1000 1 --snapshot   # 减法步骤 + 每步盘面
python3 -m abacusforgekit mul 123 45              # 乘法步骤
python3 -m abacusforgekit div 1 3 --precision 4   # 除法步骤
python3 -m abacusforgekit div 1 3 --json          # 步骤 JSON
```

## 7. 测试

```bash
python3 -m unittest discover -s tests -v
```

共 54 个 unittest，覆盖珠位换算、读写/记法、渲染、四则运算步骤与 CLI，全部通过。

## 8. 许可证

MIT，见 [LICENSE](LICENSE)。
