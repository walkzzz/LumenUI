# M2-BA 偏差取证 B1：M2-BA 判据块放错作用域（UnboundLocalError，check_paint rc=1 / check_skip S1 红）

M2-BA 首版把 P142–P145 的 `checks += [...]` 块插在 M2-AZ 检查块之后（`check_paint.py` 的 `main` 前段），
但 `mov_pix` / `mov_p` / `p142..p145` 是在约 600 行之后（`M2-BA` 计算段）才赋值。Python 局部变量按执行顺序,
第一次跑 `python tools/check_paint.py`：

```
Traceback (most recent call last):
  File "D:\forMoonbit365\LumenUI\tools\check_paint.py", line 2662, in <module>
    sys.exit(main())
  File "...tools/check_paint.py", line 1837, in main
    (f"M2-BA 遮罩下的 Tabs 指示条被蒙灰（canvas：bg {mov_pix.get('bg_ind')} ...
UnboundLocalError: cannot access local variable 'mov_pix' where it is not associated with a value
```

`check_skip.py` 同步红：

```
[FAIL] S1 强制不可测：rc=1、[SKIP]=0、[FAIL]=0、skip=缺
TOTAL 5 项，红 1，skip 0
```

## 原因

判据的「计算段」（`mov_pix`、`mov_p`、`p142`–`p145`）与「汇总段」（`checks += [...]`）在同一函数里顺序执行；
汇总段被插在计算段之前，名字尚未绑定。不是判据逻辑错、不是渲染错、也不是 chrome 采集错（`CK.ok` 仍为 True）。

## 修复

把 `checks += [...]` 块移到 `main` 的末尾（所有计算完成之后、`# M2-AE：三态收尾` 之前）。
重跑：

```
python tools/check_paint.py
[PASS] M2-BA 遮罩下的 Tabs 指示条被蒙灰（canvas：bg [28, 65, 147] vs Dialog 内 [37, 99, 235]，期望 [28, 65, 147] / [37, 99, 235]；背景对照 [134, 138, 147]）
[PASS] M2-BA Pillow 后端遮罩下指示条同判（bg (28, 65, 146) vs Dialog 内 (37, 99, 235)；背景对照 (147, 151, 157)）
[PASS] M2-BA 遮罩下的滚动条被蒙灰（canvas：bg [89, 100, 119] vs Dialog 内 [148, 163, 184]，期望 [89, 100, 119] / [148, 163, 184]）
[PASS] M2-BA Pillow 后端遮罩下滚动条同判（bg (89, 100, 118) vs Dialog 内 (148, 163, 184)）
TOTAL 152 项，红 0，skip 0；…

python tools/check_skip.py
[PASS] S1 强制不可测：rc=3、[SKIP]=63、[FAIL]=0、skip=63
TOTAL 5 项，红 0，skip 0
```

## 判读与处置

- 判据的「计算段」与「汇总段」必须分开：先算完（`mov_pix`/`mov_p`/`p142..p145`），再 `checks +=`；
- 新判据跑一次 `check_paint` 就能发现这类作用域错（`UnboundLocalError` 不是判据红，而是 rc=1 崩溃）；
- 记入规格卡 §6 B1 与台账 minor，当场关闭；`mut_bar --only BAR-20..23` 4/4、全量 23/23 通过。
