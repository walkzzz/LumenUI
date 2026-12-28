# M2-BA 偏差取证 B2：paintAll 重构后旧变异 BAR-19 锚点失效（assert 中断全量、残留 _mut.lock）

M2-BA 把 canvas 的 `paintAll` 重构成 `paintGroup(ctx, boxes)`（drawBox 全部 → overlayTabs → overlayBars），
`paintAll` 本身只剩 `CLIP_INDEX = ...; paintGroup(ctx, boxes); CLIP_INDEX = null;`。
但旧变异 BAR-19 的锚点还指向重构前 `paintAll` 里的四行内联顺序：

```python
("    boxes.forEach(b => drawBox(ctx, b));\n    overlayTabs(ctx, boxes);\n    overlayBars(ctx, boxes);\n    CLIP_INDEX = null;", ...)
```

第一次全量 `python .csiv/mut_bar.py`：BAR-1..BAR-18 全部 PASS（其中 BAR-1/3/4 因改滚动条几何会连带让新
M2-BA 滚动条判据红，属预期；`okpaint` 只要求期望红名出现），到 BAR-19 时：

```
Traceback (most recent call last):
  File "D:\forMoonbit365\LumenUI\.csiv\mut_bar.py", line 348, in <module>
    assert t.count(old) == 1, c["id"] + " 锚点不唯一/不在：" + old[:60]
AssertionError: BAR-19 锚点不唯一/不在：    boxes.forEach(b => drawBox(ctx, b));
    overlayTabs(ctx
exit=1
```

脚本在 `for c in CASES` 循环里直接 `assert` 崩掉：每例的 `finally` 已把被改文件还原，但脚本末尾的
`os.remove(LOCK)` 没执行，`.csiv/_mut.lock` 残留（下次运行会报「另一个 mut_bar 正在跑」而 ABORT）。

## 修复

1. BAR-19 锚点改到 `paintGroup` 的函数体（语义仍是「后置层在盒之前画，被白底盖住」，但锚在重构后的代码上）：

```python
case("BAR-19", CANVAS,
     [("  function paintGroup(ctx, boxes) {\n    boxes.forEach(b => drawBox(ctx, b));\n"
       "    overlayTabs(ctx, boxes);\n    overlayBars(ctx, boxes);\n  }",
       "  function paintGroup(ctx, boxes) {\n    overlayTabs(ctx, boxes);   // 变异 BAR-19：后置层在盒之前画\n"
       "    overlayBars(ctx, boxes);\n    boxes.forEach(b => drawBox(ctx, b));\n  }")], ...)
```

2. 删掉残留的 `.csiv/_mut.lock`（脚本按 pid 存活判定，崩溃后残留需手工清），重跑全量：

```
RESULT 23/23
restore-check: api=0 red=- | paint=0 skip=0 red=0
```

## 判读与处置

- **重构被变异锚定的代码时，同一改动里要更新变异锚点**（`paintAll` 被 M2-BA 重构 → BAR-19 必须同步改锚）；
  否则全量检验在 BAR-19 处中断、后面四例跑不到。
- 变异脚本的 `assert` 会让 `finally` 还原文件但不会走到末尾的锁清理——异常退出后要清 `.csiv/_mut.lock`。
- 记入规格卡 §6 B2 与台账（minor，当场关）；全量 23/23 与 restore-check 双绿是处置证据。
