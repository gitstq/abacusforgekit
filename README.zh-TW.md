# AbacusForgeKit

[简体中文](README.md) | [繁體中文](README.zh-TW.md) | [English](README.en.md)

## 1. 簡介

AbacusForgeKit 是零依賴 Python 3 算盤/珠算工具：把整數與小數撥到算盤上、讀取珠位、渲染 ASCII 盤面，並逐步示範加、減、乘、除的撥珠過程（進位、借位、部分積、試商）。數值內部用 `decimal.Decimal` 精確表示，不受浮點誤差影響。支援傳統算盤（2 上珠 + 5 下珠）與現代算盤（1 上珠 + 4 下珠），上珠每顆代表 5，下珠每顆代表 1。

## 2. 特性

- 珠位表示與讀寫：數字 ↔ `(上珠數, 下珠數)`、珠位記法 `u:l,u:l,...` 的解析與格式化，含非規範珠位（如一檔 15）與歸一化進位。
- 整數與小數：可設定檔數與小數檔數，半入（ROUND_HALF_UP）捨入，溢出明確報錯，支援負數。
- 四則運算步驟：加法逐檔進位、減法逐檔借位、乘法按位部分積累加、除法長除法試商，每步含中文說明、位名、進/借位與盤面快照。
- ASCII 盤面渲染：`●` 為靠梁珠、`○` 為離梁珠、`═` 為梁，底部標數字與小數點。
- 零依賴、單檔案模組，附完整 CLI 與 JSON 輸出。

## 3. 安裝

需要 Python ≥ 3.9，無第三方依賴。直接使用原始碼：

```bash
git clone <repo-url> abacusforgekit
cd abacusforgekit
python3 -m abacusforgekit --help
```

或以套件方式安裝：`pip install .`（提供 `abacusforgekit` 命令）。

## 4. 快速開始

```python
from abacusforgekit import Abacus, add_steps, divide_steps

ab = Abacus(columns=13, decimal_places=2).set_value("1234.56")
print(ab.render())      # ASCII 盤面
print(ab.read())        # 1234.56
print(ab.notation())    # 珠位記法 u:l,...

result, steps = add_steps(999, 1)
for s in steps:
    print(s.description)
print(result)           # 1000

result, steps = divide_steps(1, 3, precision=4)
print(result)           # 0.3333（截斷，步驟中註明餘數未盡）
```

## 5. API

| 介面 | 說明 |
|---|---|
| `Abacus(columns=13, decimal_places=2, upper_beads=2, lower_beads=5)` | 算盤物件；`set_value(v)` 撥數、`value()`/`read()` 讀數、`digits()`、`bead_state()`/`set_bead_state()`、`notation()`、`render()`、`clear()`、`copy()`、`normalize()` |
| `Column` | 單檔：`upper_active`、`lower_active`、`digit`、`set_digit()`、`is_canonical` |
| `digit_to_beads(digit, upper_beads=2, lower_beads=5)` | 數字 → 規範珠位 `(上, 下)` |
| `beads_to_digit(upper, lower, ...)` | 珠位 → 數值（允許非規範，如 2 上 5 下 = 15） |
| `parse_bead_notation(text, columns=None, decimal_places=2, ...)` | 解析 `u:l,u:l` 記法（可帶負號） |
| `format_bead_notation(abacus, trim_leading=False)` | 格式化珠位記法 |
| `add_steps(a, b)` / `subtract_steps(a, b)` | 回傳 `(Decimal 結果, list[Step])`，逐檔進/借位 |
| `multiply_steps(a, b)` | 按乘數各位部分積累加示範 |
| `divide_steps(a, b, precision=6)` | 長除法試商，商截斷到指定小數位；除數為 0 拋 `ZeroDivisionError` |
| `Step` | 步驟物件：`index/operation/description/position/before/after/carry/snapshot`，`to_dict()` 可 JSON 序列化 |

數值入參接受 `int`、`str`、`Decimal`、`float`（float 經字串轉換）；非法輸入拋 `ValueError`/`TypeError`，超容量拋 `OverflowError`。

## 6. CLI

```bash
python3 -m abacusforgekit show 1234.56            # 撥數並顯示盤面
python3 -m abacusforgekit show 42 --json          # JSON 輸出
python3 -m abacusforgekit show 9 --modern         # 現代算盤 1+4
python3 -m abacusforgekit read 0:1,0:2 --decimals 0   # 讀珠位記法 → 12
python3 -m abacusforgekit add 999 1               # 加法步驟
python3 -m abacusforgekit sub 1000 1 --snapshot   # 減法步驟 + 每步盤面
python3 -m abacusforgekit mul 123 45              # 乘法步驟
python3 -m abacusforgekit div 1 3 --precision 4   # 除法步驟
python3 -m abacusforgekit div 1 3 --json          # 步驟 JSON
```

## 7. 測試

```bash
python3 -m unittest discover -s tests -v
```

共 54 個 unittest，涵蓋珠位換算、讀寫/記法、渲染、四則運算步驟與 CLI，全部通過。

## 8. 授權條款

MIT，見 [LICENSE](LICENSE)。
