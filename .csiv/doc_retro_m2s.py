# -*- coding: utf-8 -*-
"""把 M2-S 的人工复盘结论追加进**指纹存档**（滚动 复盘报告.md 留给脚本独占）。"""
import io
import os
import glob

files = sorted(glob.glob(".csiv/复盘报告-M2S-*.md"), key=os.path.getmtime)

SEC = r'''

---

## 人工复盘（M2-S，写在脚本 body 之后）

**状态：完成**。核心结果全部可复算：`moon test` 204/204、`cmd/api` 72/72、`check_api` 149 项
`RESULT OK`、`check_paint` 43 项红 0、`gate.py` 8 道全绿、变异 10/10 CAUGHT、`c=0.9623`、
`H=0.3521 healthy`。台账 85 条 / 78 闭；本段新增 1 条 major（MUT-7 绑错门）**已关闭**。
未关闭的 7 条全是历史 long-term（共享技能本体缺陷与 D32 口径），本段未动，不阻断交付。

### 三条教训

**一、MISS 的第一反应应该是「通道」而不是「判据」**。MUT-7（`b.wt * 0`）第一版挂在
`check_paint` 上，而那道门只渲 Pillow 替身、根本不执行 `lumen_canvas.js`。
M2-Q 已经犯过一次同型错，这次又犯，说明**没有把「先确认通道」写进流程**——
现在写进判据了（**E88**），并且补法写进了变异脚本的注释里（下一段复制脚本时会看见）。
这条比「判据太松」更危险，因为它会把注意力引向错误的方向：去加严判据，而真正断的是通道。

**二、覆盖率的「低」要分三类，处置方向相反**。第一版 0.806（54/67）看着像测试不足，
拆开看是三类混在一起：① **不可达代码**（`named_ink` 的四条空映射、重复钳位的 `hex_digit`）——
删掉；② **可达但没测的分支**（畸形 `color` 的六个回落路径）——补测；③ **coverage 行号映射噪声**
（同一 `match` 两臂都被断言钉住，行计数却是 0）——不动，以断言为准。
处置完 0.9623。如果只做②不做①，就会为了数字去给死代码编用例——那是给覆盖率打工。

**三、「表面一样」不等于「同一个值」**。验收页第一版写「`Named("error")` 与 `Rgb(214, 48, 49)`
得到同一个色」，实测是 `#dc2626` 与 `#d63031`——**两个不同的值**，只是画面上几乎同色。
这类「凭看起来一样就写结论」的错，在验收文档里比在代码里更难发现（没人会去 diff 两个十六进制）。
已改，并写进 E87 的补充说明。

### 决策（不询问，自行拍板）

1. **不修共享技能本体**：现有 7 条 open 全是 skill 侧的结构缺陷（`关闭问题.py` 不写 `closed_at`、
   `度量.py` 在 insufficient-data 时拒写、`mttr.py` 字段名断层等）。继续按既有做法在项目侧用
   `tools/mttr.py`/`repair_ledger.py`/`check_ledger.py` 绕过——理由没变：改别人的工具会让
   这个项目的度量口径与其它项目不可比。
2. **canvas 像素判据的债继续挂**：本段只用 27i 的正则守 `wt` 传参，**不假装**解决了 canvas 侧
   视觉回归。要做真像素得在门禁里跑 headless Chrome，代价与稳定性都还没量，**不在本段塞进来**。
3. **`Named` 只留两个名字**：语料只用 `error` 与 `on_surface_variant`，其余四条空映射按
   「不可达代码不该存在」删掉。加回来必须同时带用例（记在规格卡 §6.7）。
4. **下一段挑 `Text.max_lines` 或 `Image.fit`**：前者是「画不下怎么办」的入口（与 `ListTile`
   长文本截断同族），后者是审计里 VISION 收益最大的一条。倾向 **`Image.fit`**——
   它能把「布局核决定占位、绘制层只填内容」这条口径再验一次（E85 的加强版），
   且 `Image` 现在所有盒都是同一块灰矩形，视觉收益一眼可见。

### 本段没做、但已经知道要做的（排队表，不假装做了）

- `Text.max_lines` / 文本截断与省略号（本段只做「染色与加粗」，不做「挤不下」）；
- 显式 `ink` 覆盖 `tone` 的口径已立，但 `Text` 没有 `tone`，实际覆盖关系要等 `Button`/`Badge`；
- canvas 侧 `wt`/`ink`/`tone`/`prog`/`frac`/`sub`/`tr` 全族的像素判据（长期债）；
- 审计表里其余 22 条 BLIND 一条没清（本段清的是 `Text.weight`/`Text.color` 两条）。
'''

for f in files:
    s = io.open(f, encoding="utf-8").read()
    if "## 人工复盘（M2-S" in s:
        print("已有，跳过", f)
        continue
    io.open(f, "w", encoding="utf-8", newline="\n").write(s.rstrip("\n") + "\n" + SEC)
    print("已追加到", f, "行数", len((s.rstrip("\n") + SEC).splitlines()))
