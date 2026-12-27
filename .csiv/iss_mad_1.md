# D89：canvas 像素判据无法区分「不可测」与「像素真错」

## 事实

`tools/canvas_px.py` 在拿不到观测时统一返回 `ok=false`：

- 找不到 chrome（`chrome-missing`）；
- 探针页 `#px` 停在 `PENDING`（脚本抛错、`mount` 第三参指向不存在的元素）；
- `--dump-dom` 里没有 `#px`（chrome 崩、版本不认 `--headless=new`）；
- 统计 JSON 解析失败；
- 缺屏（九屏里少了几块）。

`check_paint` 把这六种情况一律读成 `p84..p89 = False`，于是六条判据全红、`TOTAL ... 红 6`、退 3。
语义上没错（判据 12③：不可测不许记通过），但**机器读不出「红是因为没测」还是「红是因为画错了」**：

- `mut_mad.py` 只按 `[FAIL]` 行数判定 CAUGHT 与否 —— 如果某次运行环境里 chrome 突然不可用，
  14 条变异会**全部 CAUGHT**，而这 14 个 CAUGHT 全是假的（真的 CAUGHT 与工具故障不可区分）；
- `gate.py` 的 `check_paint` 一道同理：没有 chrome 的 CI 机器上它永久红，
  红变成常态之后，真正的像素回归就没人看了（告警疲劳）。

现在唯一的区分手段是**人读那行括号里的中文原因**。中文原因对人是够的，对脚本不够。

## 为什么本段不修

修它要动 `check_paint` 的输出契约（`TOTAL n 项，红 k`），而 `mut_mad.py` / `gate.py` /
历史 12 个段的变异记录都按这个格式解析。本段的目标是「把判据建起来并证明它能转红」，
改输出协议会把已有 14 条结果的可比性一起打掉——那是另一段。

可行的最小修法（下一段）：`TOTAL` 行追加 ` skip=k`（不可测数），`ok=false` 时把六条记成
`[SKIP]` 而不是 `[FAIL]`，`gate.py` 对 `SKIP>0` 单独报「不可测」状态；`mut_mad.py` 读
`[FAIL]` 前先要求 `skip==0`。

## 严重度

minor：不影响本段结论（本机 chrome 在，14/14 是真 CAUGHT，逐条原因都在日志里可核），
影响的是可移植性与告警信噪比。
