# M2-BB 偏差取证 B1：layout_json 的 esc 按 UTF-16 码元切片，盒表 JSON 丢失非 BMP 字符（emoji）

M2-BB 的 `cmd/api/m2bb_wbtest.mbt` 第一次跑就红了：

```
[walkzzz/lumen-moon] test cmd/api/m2bb_wbtest.mbt:3 ("M2BB max_chars 按扩展字素簇（API）") failed:
cmd/api/m2bb_wbtest.mbt:10:3-10:51@walkzzz/lumen-moon FAILED:
`"‍‍‍‍" != "👨‍👩‍👧‍👦👨‍👩‍👧‍👦"`
Total tests: 351, passed: 350, failed: 1.
```

`state` 里是两个完整的家庭 emoji（`value=a:👨‍👩‍👧‍👦👨‍👩‍👧‍👦`），但盒表的 `label` 只剩 6 个 ZWJ
（调试脚本 `_dbg_bb.py` 逐码点打印：`label_cps=200d,200d,200d,200d,200d,200d`）。
根包 `S40`–`S42` 全绿——问题不在字素簇切分，而在**盒表 JSON 的字符串转义**。

## 原因

`probe/lumen-moon/layout.mbt` 的 `esc(s : String)` 原来是：

```moonbit
let mut i = 0
while i < s.length() {
  let c = s[i]
  ...
  } else {
    out = out + s[i:i + 1].to_owned()   // 按 UTF-16 码元切片
  }
  i = i + 1
}
```

MoonBit 的 `String` 是 UTF-16；`s[i:i+1]` 对非 BMP 字符（emoji 是代理对）只切出半个代理对，
拼进 JSON 后那个字符就丢了（只剩同簇里的 BMP 字符如 ZWJ）。
`lumen_input` 的 `state` 走 `api.mbt` 的 `jesc`（`for c in s` 按码点遍历）所以是好的；
盒表 JSON 走 `layout_json` → `esc`，于是 `label`/`sub`/`tr` 等字段里的 emoji 消失。
12 屏语料只有 ASCII/中文（BMP），所以这个潜伏缺陷一直没暴露。

## 修复

`esc` 改为按码点遍历（与 `jesc`/`esc_val` 同口径）：

```moonbit
fn esc(s : String) -> String {
  let mut out = ""
  for c in s.iter() {
    let n = c.to_int()
    if n == 34 { out = out + "\\\"" }
    else if n == 92 { out = out + "\\\\" }
    else if n == 10 || n == 13 { out = out + " " }
    else { out = out + c.to_string() }
  }
  out
}
```

重跑：`moon build --target js --release` → `sync_api.py --apply` → `moon test` 全绿、
`moon test -p walkzzz/lumen-moon/cmd/api` 全绿、`check_api` 的 11h/13d 与 `M2BB-1/2` 全绿。

## 判读与处置

- 这是**真缺陷**（任何带 emoji 的 `Text`/`Button`/`TextField` label 在盒表 JSON 里都会丢字），
  由 M2-BB 的新用例以「state 对、label 错」的对照抓出；
- 记入规格卡 §6 B1、E127 与台账（minor，当场关）；`S40–S42` + `M2BB-1/2` + `check_api` 11h/13d 钉住；
- 同文件其它字符串循环（`first_quoted`/`rgb_ink`）只解析 ASCII 声明，未改；`jesc`/`esc_val` 已是码点遍历。
