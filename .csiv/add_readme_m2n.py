# -*- coding: utf-8 -*-
"""README 追加 M2-N 段。"""
import io

P = r"D:\forMoonbit365\LumenUI\probe\lumen-moon\README.md"
s = io.open(P, encoding="utf-8").read()

BLOCK = """
## M2-N `ProgressBar.value` 真参与绘制（API 1.16.0）

**这一段补的是「收了却没人执行」的第四例**：`ProgressBar` 的 `value`/`total` 从 M0
起就在 schema 里，语法闸门也一直把两者钳在 `[0,100]`（`value: 180` 整行拒，`E1b`），
但两侧绘制都写死 `0.4`——`value: 0` 与 `value: 100` 画出来一模一样，盒表里也没有任何比例字段。

实验三事实（`.csiv/exp_m2n.mjs`）：

```
[A] 盒的字段: id,kind,parent,x,y,w,h,depth,label,src,size,sel,vis,clip,ph,sec,tone,en,on
[A] 盒里有没有任何比例字段: (无)
[B] value=0 == value=40 ?  true
[B] value=0 == value=100?  true
[C] canvas 侧填充比例 0.4 / paint 侧填充比例 0.4
```

要点：

- **`Box.prog` 是千分比（0..1000），追加在盒 JSON 末尾（`on` 之后）。**
  千分不是百分：`value:1, total:3` 要表达成 `333`；只给 `33` 会让绘制层再舍入一次，
  两侧就必然对不齐。
- **`total` 不写按 100。** 最直觉的写法（只写 `value: 60`）必须就是 60%。
  写成按 0 处理的话，最直觉的写法反而画空槽——MUT-2 专钉这条。
- **`total <= 0` 给 0**（除零保护，`total: 0` 表达「没有内容」）；**`value > total` 钳 1000**。
- **非 `ProgressBar` 恒 0，含 `Slider`。** 滑块可交互，值归 state 不归声明；
  现在给它算 prog 等于宣布「声明值就是滑块的真相」。
- **两侧绘制只做 `w * prog / 1000`。** 谁都不许自己再算比例——一算，「盒表与像素同源」就成巧合。
- **`prog` 不进状态串**：它是常量不是状态，进 state 等于让宿主每次点击回填一个不变的值。
- 布局不受影响（22e 钉：三态下 `x/y/w/h` 逐字节相同）。

**这一族还没做**：`Slider` 的拖动（要命中测试支持拖动 + 新动词）· `ProgressBar.tone`
（`tone_of` 至今只对 Button 生效）· canvas 侧的**像素级**判据（现在只有 22g 源码审计，
弱判据；要补得在 headless Chrome 里读 canvas 像素回传，属「两侧渲染一致性」那件事）·
`Button.loading` · `Tabs.active`（要先让 Tabs 有「段」实体）· `visible_when` 数据驱动可见性。

**本段数字**：`moon test` 161/161 · `cmd/api` 64/64 · `check_api` 22 段 RESULT OK ·
`check_paint` 17 项红 0（新增 5 项 ProgressBar 像素断言）· 11 屏 96 盒 0 拒绝 ·
`gate.py` 8 道全绿 · 变异 8/8 CAUGHT · `c=1.0`（9/9）· `H=0.3626 healthy`（`p` 口径本轮纠正为
「通过率」，与历史不可比）。

**两处判据纪律（新增）**：

- **E74**：变异检验每条变异前必须重建产物。非 `.mbt` 的变异不触发重建，跨变异会读到上一条的
  残留产物并制造**假 CAUGHT**——MUT-7 批量跑 CAUGHT、单独跑 MISS 就是这么来的。
  判据形状：同一条变异「批量跑」与「单独跑」结论必须一致。
- **E73**：度量项定义以 `度量.py` 的 `LABELS`/`sign` 为准。`p` 是「通过率」不是「首轮走红率」，
  方向相反，历史上因此把 H 低估了约 0.075。
"""

if "## M2-N `ProgressBar.value`" not in s:
    io.open(P, "w", encoding="utf-8", newline="\n").write(s.rstrip() + "\n" + BLOCK)
    print("README M2-N 段已追加")
else:
    print("已存在")
