# -*- coding: utf-8 -*-
"""在设计概要末尾追加 §13P（M2-S）。"""
import io

P = "设计概要.md"
SEC = r'''

## 13P. M2-S 已落地：`Text` 的字重与颜色（API 1.21.0）——「闸门认、链路不认」的第六例，以及一次「假低」的覆盖率

**为什么挑这一段**：M2-R 做完全量审计（`.csiv/audit_m2r.json`：41 VISION / 24 BLIND / 10 SKIP），
24 条 BLIND 里 `Text.weight` 与 `Text.color` 是**最显眼的视觉损失**——语料里有 12 处 `weight`、
6 处 `color` 被整条丢掉（01/02/03/04/06/07/08 屏）。价格不红、标题不粗，用户一眼看得出。

**起点实验把话钉死**（`exp_m2s.mjs`，跑在 API 1.20.0 上）：`weight:400`/`weight:700`/
`color:Rgb(214,48,49)`/`color:Named("error")`/`color:Named("on_surface_variant")` 五种写法
**`rejected=0`、盒表与 base 逐字节相同**，两侧绘制源码剥注释后**零处**读这两个字段。
闸门收、解析器存、布局核不读、绘制不画——一条完整的「收了没人读」链路。
这是本族第六例（前五例：`Tabs.active`、`Button.loading`、`Dialog.closable` 等，见 13M/13N）。

**一个必须先看的事实**：`color` 在 `node.fields` 里存的是**未解引的原文**（`str_field = unquote(raw)`），
所以 `Rgb(214, 48, 49)` 到布局核手里就是一串文本。这决定了口径：**解析必须在库侧**，
不可能指望绘制层去认这三种写法（E87）。

**七条拍板里最贵的是第二条**：`wt=0` 是「没写」的哨兵，不是「字重 0」。
如果缺省填 400，**全部 96 个既有盒会多插一个 `wt:400`**——所有逐字节对照型断言同时失效，
判据从「只看目标字段」退化成「什么都看」，真正的回归就此淹没（**E86**）。
哨兵换来的是「盒里可辨、画面一致」：`wt==0 ? 400 : wt`。
第三条同族：`ink` 存规范化 `#rrggbb`，`Named` 在库侧折成具体值，绘制层源码里不许出现声明名——
否则每个宿主一份色表，漂移只在某个 named 改值那天才现形（**E87**）。
第五条是「不许许空诺」：字重只有两档（`>=600` 算粗），因为两侧都没有可变字重字体
（canvas 只有 `bold` 关键字、Pillow 只有 msyh.ttc 单字重）。写「支持 9 档」是做不到的承诺（同 D27）。

**先红这次是真的**：A68/A69 两条用例在实现前跑出**真断言红**（`assert_true` 假，不是编译错、
不是 `Error`），因为断言写的是「写 `color` 的屏与不写的屏不可能逐字节相同」——
实现没读字段时，这是**必然假的事实**，不是猜。188 tests / 2 红。

**实现踩的两个坑**：
1. **MoonBit 语法**：`raw.trim()` 返 `StringView` 需 `.to_owned()`；`String` 没有 `char_at`
   （改用 `s.has_prefix(p)`）；`split` 返 `Iter[StringView]`。
2. **手拼 JSON 吃引号**：`layout_json` 的插段把上一字段的闭引号吃掉了，产出
   `"ink":"#d63031,"sel":false`（少一个引号），`JSON.parse` 崩在 `position 219`。
   诊断靠 `.csiv/peek_m2s.cjs` 把原始串打印出来（不猜、直接看字节），修法是
   `esc(b.ink) + "\",\"sel\":"`。**教训**：手拼 JSON 时字段值自己闭合引号，别指望上一段末尾那个。

**门禁 27 段是「十项全查」，其中 27i 最值钱**：它不满足于「源码里出现过 `b.wt`」，而是断言
「`case 'Text'` 块体内 `b.wt` **原样作为 `text()` 的末参**」（正则 `/,\s*b\.wt\)/`）。
这个区别是**被变异逼出来的**：见下。

**变异首跑 8/9，MUT-7 MISS 又是「通道」问题**：MUT-7 把 `text(..., null, b.wt)` 改成
`text(..., null, b.wt * 0)`——语义上等于「拿到字重但永远常规」。门禁全绿，两层原因：
① 靶门绑在 `check_paint`，而那道门只渲 **Pillow 替身**，根本不执行 `lumen_canvas.js`
（M2-Q MUT-7 的同型错：变异与门之间没有因果关系）；② 27i 原判据对 `b.wt * 0` 仍然为真（E83 违例）。
修法：27i 加 `wtPass`、MUT-7 靶门改 `check_api` → 全量 **10/10 CAUGHT**。
沉淀出 **E88：变异必须挂在真的执行到被改代码的那道门上**——E83 管「判据能不能区分」，
E88 管「这道门有没有跑到这段代码」，缺一个，MISS 就会给出「判据太松」的假信号。
（同时补了 MUT-10：`hex2` 钳位上下限写反，由 `moon test` 的 A85 抓住。）

**覆盖率第一版 0.806 是「假低」，处理方向两边都要**：13 行未覆盖里，
`named_ink` 的 `primary`/`on_surface`/`outline`/`surface` 四条是**没人用**的映射，
`hex_digit` 与 `hex2` 各钳一次位（前者只被后者调用，是重复）。**不可达的删掉**（8 行）→ 0.8679；
**可达但没测的补测**（A80–A85 六条畸形 `color`：空串 / `Named` 无引号 / 三位色值 / 通道不足 /
非整数 / 越界钳位）→ **0.9623（51/53）**。剩 2 行经 `.csiv/cov_added_miss.py` 定位是
coverage 行号映射噪声（同一 `match` 的两个臂分别被 A72 与 A81 钉住）；
**行计数与断言冲突时以断言为准**——断言若没走到，取到的值就不会对。

**A81 那条 Error 教了一件事**：`color: Named`（无引号）在**闸门**就会被拒，根本造不出这种声明，
所以「畸形输入」要分两级——**声明级非法**用函数级用例（`ink_of_raw("Named") == ""`），
**值级畸形**才用声明级用例。第一次六条全 `Error`，原因是用了 `content:` 这个不存在的键
（`Text` 的键是 `text`）且绕开了统一的 `m2s_src` 构造，属于自己写错。

**11 屏语料的实证收益**（一个字符没动）：`03_detail` 的 `price` 变成 `wt=700 ink=#d63031`
（红粗 `¥ 189`）、`02_product_list` 的 `hdr_title` 是 `wt=600`（「为你推荐」加粗），
其余盒 `wt/ink` 全是哨兵。`assets/render/canvas_live.png` 重截，页脚 `API 1.21.0`、
`屏数 11 · 越界 0 · 盒合计 96`；验收图 `assets/render/text_accept.png` 八格
（对照 / `Named("error")` / `Named("on_surface_variant")` / `Rgb(214,48,49)` / `weight:700` /
`weight:400` / 红+粗 / 真实语料 price）。

**验收图里必须说清的一条边界**：`Named("error")` 的 `#dc2626` 与语料 `Rgb(214, 48, 49)` 的
`#d63031` **是两个不同的值**，画面几乎同色、盒里可辨。语义名**不等于**某个 RGB 字面——
第一版验收页写成「同一个色」，是错的，已改（照抄「看起来一样」就会写出假结论）。

**这一刻的边界**：
- `Named` 只有 `error` 与 `on_surface_variant` 两个名字（按「不可达代码不该存在」删了四条空映射，
  加回来必须同时带用例）；
- 显式 `ink` 覆盖 `tone` 的口径已立但本段没有 `Text.tone` 可覆盖，`Button`/`Badge` 将来沿用；
- **canvas 侧仍无像素级判据**（M2-H 起的长债）：`wt` 的传参只能靠 27i 的**正则**守，不是像素。
  要做真像素需在门禁里跑 headless Chrome 取像素，代价与稳定性都还没量；
- 像素侧三条断言是**实现后补写、未先红**，如实记账；
- 审计出的其余 **22 条 BLIND 全部还在**（`Text.max_lines`、`Image.fit`、`Card.radius`、
  `Divider.inset`、`Icon.color`、`Avatar.shape`、`Badge.max`、`Dialog.closable`、`Tabs.*` …），
  它们就是后面若干段的排队表。
'''

s = io.open(P, encoding="utf-8").read()
if "## 13P." in s:
    print("已有 13P，跳过")
else:
    io.open(P, "w", encoding="utf-8", newline="\n").write(s.rstrip("\n") + "\n" + SEC)
    print("已追加 §13P，总行数", len((s.rstrip("\n") + "\n" + SEC).splitlines()))
