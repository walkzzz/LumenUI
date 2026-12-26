import io

P = r'D:\forMoonbit365\LumenUI\probe\lumen-moon\README.md'
s = io.open(P, encoding='utf-8').read()
assert '### M2-W' not in s, 'M2-W 已存在'

SEC = """
### M2-W `Dialog.mask` 整屏遮罩（API 1.25.0）

规格卡：`docs/规格卡-M2-W-mask.md`；判据：`docs/准出判据.md` 的 **E93**。

**一句话**：`Dialog.mask` 以前是「闸门全对、链路一个字都没有」——盒表 27 字段里没有 `mask`，
两侧绘制层一处都没接。本段把它接到像素上，并且第一次把「绘制顺序」写进契约。

#### 起点实测（`exp_m2w.cjs` / `exp_m2w2.cjs`，1.24.0）

| 写法 | `rejected` | Dialog 盒键数 | 盒表 |
|---|---|---|---|
| 不写 | 0 | 27 | 基准 |
| `mask: true` | 0 | 27 | **与基准逐字节相同** |
| `mask: false` | 0 | 27 | 同上 |
| `closable: true` | 0 | 27 | 同上 |
| `Text { mask: true }` | 1 | — | `E1a: Text 无字段 mask` |
| `Dialog { mask: 1 }` | 1 | — | `E1b: mask 需要 true/false` |

**闸门完备，链路全缺**。第九例「闸门认、链路不认」，也是唯一一例修的时候 `check.mbt` 零改动。

#### 口径

- 盒字段 `mask : Bool`，接在 `frac` 之后（第 **28** 字段），只有 `Dialog` 有值、其余恒 `false`。
- `false` 既是「没写」也是正确语义（缺省不该带遮罩）→ **不需要哨兵**（E89 不适用，与 `radius:-1` 不同）。
- **不改几何**（E86）：四坐标与不写时逐盒相同，布局核不读它。
- 遮罩参数：色 `(17,24,39)`、alpha `0.45`，两侧同值。
  0.45 不是审美——白底混完 `(144,148,156)`，差 **104** > `NEAR_TOL=26`，像素判据能精确判。
- **E93**：按 `parent` 链可达性分两趟，不许把「盒表先序」当契约。
  无遮罩时 `maskSplit` 返回 `null`，走原来的单趟（既有 96 盒像素不变）。
- 限制成文：同屏多遮罩只铺一次不叠 alpha；遮罩不参与命中测试。

#### 判据

| 位置 | 条目 |
|---|---|
| `m2w_wbtest.mbt`（lib，**新**） | A114 进盒 / A115 缺省与 false 等价 / A116 不改几何 / A117 非 Dialog 拒 `E1a` / A118 语料非 Dialog 恒 false / A119 语料 `confirm` 带遮罩 |
| `cmd/api/m2w_wbtest.mbt`（**新**） | A120 穿过边界 / A121 `dispatch` 不改遮罩 / A122 闸门边界不动 / **A123 kind 守卫（绕过闸门直接喂 `Node`）** / **A124 非法值折回不遮罩** |
| `check_api` 第 31 段 | 31a 进盒 / 31b 缺省与 false / 31c 不改几何 / 31d 非 Dialog 拒 / 31e 非 bool 拒 / 31f 语料唯一 / 31g E93 源码审计 / 31h 两侧常量同值 / **31i 分趟行为** / 31j 无遮罩返回 null |
| `check_paint` | P48 遮罩盖住 Dialog 外背景（差 ≥60）/ P49 没溢进 Dialog 内部 / P50 对照组底色 / **P51 depth=2 后代浮在遮罩上** |

`check_paint` 的遮罩判据**必须成对**：同一份声明只翻 `mask` 一个布尔，其余一字不改，
「变暗」才只可能来自遮罩（控制变量）。

#### 两次踩坑

**一、加第 28 个字段撞红 5 条老用例（E91 又中）**

```
m2p A42  count_of(g, "\\"frac\\":0}") == 4
m2p A43  count_of(b, "\\"frac\\":900}") == 1
m2l A25  contains("\\"tone\\":\\"\\",\\"en\\":true,\\"on\\":true,\\"prog\\":0,\\"frac\\":0}")
m2k A23  / A24  同上两向
```

五条红的形状一样：把「盒的最后几个字段」拼成字符串去比。靶子是「某个字段的值」，
实际钉的是「盒的尾巴长什么样」。改成 `box_field(out, id, "on")` 与
`m2w_field_count(json, field, value)`（后者认「值后必须是 `,` 或 `}`」，
`"frac":9000` 不会被 `"frac":900` 命中）。

`check_api` 的 22f/24f/29i/30h 同型（`n === 27`、正则要求 `frac` 收尾），改成契约驱动：
`ctrFields` / `shapeOk`（每盒键序列 == 契约 `array<{...}>`）/ `fieldBefore`（只问相对顺序）。
**从此加字段只改契约一处。** E91 反例清单扩到 12 处。

**二、变异首轮 7/10，3 条 MISS，修法不是放宽判据而是补判据**

| 变异 | 首轮 | 真因 | 修法 |
|---|---|---|---|
| MUT-2 删 `mask_of` 的 kind 守卫 | MISS | 语料里没有「非 Dialog 写 mask」的样本（闸门早拒） | A123/A124 直接构造 `Node` 绕过闸门 |
| MUT-5 `under()` 只判直接父 | MISS | 31g 是正则，看不见语义 | 导出 `maskSplit`，31i 用 depth=2 后代断分组 |
| MUT-10 `maskSplit` 只看自己 | MISS | 同上 | 同上 |

修后 **10/10 CAUGHT**。中间还纠了一次自己的错：MUT-5 第一版变异体把
`p = a.parent;` 换成 `ids.has(a.parent)` —— 那实际变成「走两步」，语义没变所以不红。
按 **E90**（变异必须先证明行为变了）改成整段替换为 `ids.has(b.parent || "")` 才红。
**变异体写错比判据写错更容易骗过自己**。

#### 判据区分力（独立实验，不写仓库）

`.csiv/exp_m2w_mask_reverse.py` 手工合成两个反例：

| | Dialog 外 | Dialog 内 | P48 | P49 |
|---|---|---|---|---|
| 不遮罩（基准） | (248,250,252) | (255,255,255) | — | — |
| 正确实现 | (144,148,156) | (255,255,255) | 绿 | 绿 |
| 反例A 就地只盖自己 | (248,250,252) | (255,255,255) | **红** | 绿 |
| 反例B 铺在最后 | (17,24,39) | (17,24,39) | 绿 | **红** |

#### 既有语料第一次「画面真的变了」

`05_dialog` 的 `confirm` 本来就写 `mask: true`（`corpus.mbt:56`）。接通后
`canvas_live.png` 里这一屏**肉眼可见地变暗**——前 27 个字段每次落地都要求
「语料盒子逐字节不变」（E86），这是第一次例外，因为 `mask` 改变的是
「谁压着谁」，不是「把已有的盒画得更准」。

#### 度量

覆盖率 merged **1268/1400 = 0.9057**（M2-V 1262/1395）；变更覆盖率 **c=1.0（5/5）**；
审计 **BLIND 15→14**（`Dialog.mask` 转 VISION）、VISION 50→51；
`moon test` **242** + `cmd/api` **75**；`check_api` **188 项 / 31 段**；
`check_paint` **51 项**；`gate.py` 8 道全绿；变异 **10/10**；**H=0.3434 healthy**；
台账 **94 条 / 89 闭**。
"""

io.open(P, 'w', encoding='utf-8', newline='\n').write(s.rstrip() + '\n' + SEC)
print('ok, lines =', len(io.open(P, encoding='utf-8').read().splitlines()))
