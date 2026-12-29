# 规格卡 M2-BF：模态焦点圈 + Escape（借 CUI 的 Overlay 焦点作用域）

**目标一句话**：M2-BD/M2-BE 已有焦点状态（`focus=<id>`）、无坐标键盘路由与焦点环，但 `Dialog.mask: true`
的模态打开时 **Tab 仍能跑到背后被遮住的控件**，**Escape 也不是已知键**（按了等于没按，宿主得自己接）。
本段借 CUI「Overlay 按声明顺序与 owner 管理 + 焦点作用域」的最小一条：可见且 `mask=true` 的 Dialog 中
取盒表顺序最后一个为作用域，Tab/Shift+Tab 只在它的祖先链子树里环绕；Escape 读该 Dialog 的 `on_close`
（与 Close 盒同一个 `apply_action`），成功即清掉子树内焦点。**契约 1.39.0 → 1.40.0**
（只改 `lumen_key` 的可观察行为：`keyRules` 8 → **9** 条；盒仍 38 字段 / 语义仍 15 字段 / 导出仍 13 /
`dispatchRules` 仍 49 / 错误码仍 10 / 12 屏语料不变；零像素变化）。

## 1. 起点实测（1.39.0 代码口径）

1.39.0：`focus.mbt` 的 `key()` 只认 `Tab` / `Shift+Tab` / `Enter` / `Space`，`focus_order` 直接取
`sem_from_boxes(nodes, boxes, "")` 里 actions 非空的全部节点——**不看 Dialog、不看 mask**；
`Escape` 落进未知键分支（handled=false、不改焦点）。`05_dialog` 恰好只有 `confirm` 的 cancel/ok/confirm__close
可聚焦（row1/row2 没有 on_tap），所以 12 屏语料看不出问题；一旦模态框后面有可点控件，Tab 就会跑出去。

落地后实测（拒绝前的真实读数）：
- 根包 S53/S54/S55、cmd/api M2BF-1/2/3 全绿（`moon test` 369 → **375**、`cmd/api` 97 → **100**）；
- `check_api` 327 → **333** PASS（§47 a–f 六条；`keyRules` 8 → 9）；
- `check_paint` **154 不变**、`check_skip` 基线 **65 不变**（零像素变化：盒表与绘制都不动）；
- `moon check` 0 errors / 0 warnings（M2-BE 收尾清警告的成果保持）；
- 变异 `mut_bf` 4/4（BF-1..4 均由 `check_api` §47 抓，见 `.csiv/mut_bf_result.json`）。

## 2. 决断

**D1 模态作用域 = 盒表顺序最后一个「可见且 `mask=true` 的 Dialog」。**
`modal_scope(boxes)` 扫盒表，`b.kind == "Dialog" && b.mask && b.vis` 的最末一个 id；没有则空串（不圈）。
为什么取最后一个：盒表顺序 = 绘制顺序 ⇒ 最后画的最上层；多个同时可见时只圈最上面那个（叠层边界见 §4）。
`mask:false` 的 Dialog 不是模态（不圈、Escape 不认），与 M2-W 的「遮罩缺省就没有」同一口径。

**D2 祖先链用盒表 `parent` 声明关系（`ancestor_in`），不用矩形包含。**
`focus_order(nodes, boxes, scope)` = 语义 actions 非空 **且** `ancestor_in(boxes, n.id, scope)`；
`scope == ""` 恒真（与 1.39.0 逐字节相同）。用声明父而不是几何包含：`05_dialog` 的 row2 与按钮区重叠，
靠包含关系会把兄弟错认成祖先（M1-C 命中链踩过的同一个坑）。
- 作用域内没有任何可聚焦节点 → Tab/Shift+Tab handled=false、focus 清空、state 归一（不退回全表）；
- 焦点在作用域外（例如宿主带着 `focus=bg1` 进模态）→ 按无效清掉，Tab 从作用域第一个起；
- Enter/Space 激活后仍按**新盒表**的新作用域重判焦点（关掉模态后旧焦点自然失效）。

**D3 Escape 复用 Close 盒的同一套动作语义，成功必须清焦点。**
存在模态 Dialog 且 `on_close` 非空 → `apply_action(nodes, on_close, st)`（多步原子；与合成 Close 盒的
Enter 走同一个函数），成功则 handled=true、`state` 去掉 focus 段（焦点在 Dialog 子树内一律清空）；
无模态 Dialog / `on_close` 为空 / 动作串走不通（如 `show:ghost`）→ handled=false、不改焦点、state 只做归一
（与 1.39.0 的未知键同口径）。为什么成功必须清焦点：关掉模态就不该还把焦点留在一个已经不可见的子树里，
下次 Tab 重新从作用域第一个起（关闭后作用域回到全表或剩下的上层模态）。

**D4 判据四层。**
- 根包 `S53`（模态作用域：全表序 vs Tab 序、环绕与 Shift+Tab 反向、背景不可达、焦点在作用域外被清、
  隐藏 Dialog 后 Tab 回全表、每步几何不改）、`S54`（Escape 关模态并清焦点、盒表子树消失 fo 全 false、
  再按一次 handled=false、无焦点也能关、on_close 空/动作失败不改焦点）、`S55`（非 mask Dialog 不圈、
  旧样本 Escape 仍是未知键、12 屏仅 05_dialog 有模态且其 Tab 序 cancel→ok→confirm__close→cancel）；
- `cmd/api` `M2BF-1`（跨 JSON：作用域 Tab 序与 fo、背景不可达、作用域外焦点清掉）、
  `M2BF-2`（Escape 的 handled/key/focus/state、dlg 子树盒消失、再按、on_close 空、空作用域）、
  `M2BF-3`（无模态回归：旧样本 Tab 与 Escape 逐字节不变、mask:false Dialog 全表）；
- `check_api` **§47 a–f**（契约 1.40.0 / keyRules 9；作用域序 + 几何不改；焦点归一 + 空作用域；
  Escape 关模态四处核对；Escape 边界与非 mask；12 屏语料只有 05_dialog 有模态）；
- 变异 **`mut_bf` 四刀**：BF-1 不圈作用域（`scope = ""`）→ 47b；BF-2 Escape 不读 `on_close`
  （改读 `on_click`）→ 47d；BF-3 Escape 后不清焦点（子树内 keep 恒真）→ 47d；BF-4 无 mask 也圈
  （`modal_scope` 去掉 `b.mask`）→ 47e。每例先跑 `check_api` 再跑 `moon test`，判红只认预期红行。

**D5 契约 1.39.0 → 1.40.0。**
`apiVersion` 1.40.0；`note` 顶部 1.40.0 段；`keyShape.handled` 补 Escape 口径、`keyShape.boxes`
的字段数说明 37 → 38（顺手修 M2-BE 留下的文档漂移，B1）；`keyRules` 8 → **9** 条（第 3 条加模态作用域、
新增第 6 条 Escape、第 7 条把 Escape 从「未知键」里摘出来、第 9 条补「作用域外也清掉」）；
`api.mbt` `API_VERSION` + 注释；`check_api` 40a/44a/45a/46a 版本字面量 1.40.0、45a `keyRules` 9、
新增 §47 a–f；`gen_agent.py --rebuild` 重建 rules（apiVersion 1.40.0）与 kb（598 → **606**）。

**D6 纯行为变化、零像素与零形状变化。**
盒仍 38 字段（`fo` 不变）、语义节点仍 15 字段、导出仍 13、`dispatchRules` 仍 49、错误码仍 10、
12 屏 102 盒的几何与像素逐字节不变（`check_paint` 154 不变即是证据）；无新错误码、无新语料、无新导出。

## 3. 判据与变异

| # | 层 | 断言 |
| :--- | :--- | :--- |
| S53 | 根包 | 可见 mask Dialog 时 Tab/Shift+Tab 只在 dlg 子树（cancel→ok→dlg__close）环绕；背景 bg1/bg2 不可达；焦点在作用域外按无效清掉（Enter handled=false、state 去 focus）；隐藏 dlg 后 Tab 回全表 bg1/bg2；每步几何不改 |
| S54 | 根包 | Escape 读 on_close（hide:dlg）：handled=true、focus 空、state=hidden=dlg、dlg 子树与 Close 不在盒表且 fo 全 false；再按 Escape handled=false；无焦点也能关；on_close 空不接管；on_close 动作失败（show:ghost）handled=false 不改焦点 |
| S55 | 根包 | mask:false Dialog 不圈（Tab 全表 bg1→inside→dlg__close、Escape 是未知键）；无 Dialog 旧样本 Escape 不变；12 屏只有 05_dialog 有可见 mask Dialog，其 Tab 序 cancel→ok→confirm__close→cancel，Escape 得 hidden=confirm 且 focus 清空 |
| M2BF-1/2/3 | cmd/api | 版本 1.40.0；跨 JSON 作用域序与 fo 唯一、背景不可达、作用域外焦点清空；Escape 的 handled/key/focus/state 与盒表 dl… 子树消失、再按、无 on_close、空作用域；旧样本与非 mask 回归 |
| 47a | check_api | 契约 1.40.0、`keyRules` 9 条（含 Escape 与 mask=true 字样）、13 导出 / 49 规则 / 38 盒字段 |
| 47b | check_api | 作用域序 cancel→ok→dlg__close 环绕、背景不可达、每步剥 fo 几何不改、fo == focus |
| 47c | check_api | focus=bg1（作用域外）清掉、Tab 落 cancel；作用域内无可聚焦 → handled=false、focus 空、无 fo |
| 47d | check_api | Escape：handled=true、focus 空、state=hidden=dlg、dlg 子树（含 Close）消失、fo 全 false、背景仍在；再按 handled=false |
| 47e | check_api | on_close 空 / 动作走不通 → handled=false 不改焦点；非 mask Dialog 不圈（Tab 全表、Escape 仍是未知键） |
| 47f | check_api | 12 屏语料：仅 05_dialog 有可见 mask Dialog；其 Tab 序与 Escape 行为正确；其余 11 屏 Escape 仍是未知键 |
| BF-1..4 | 变异 | 见下表 |

| 变异 | 结果（实测，见 `.csiv/mut_bf_result.json`） |
| :--- | :--- |
| BF-1 不圈模态作用域 | CAUGHT（check_api 47b）：Tab 全表，背景 bg1 抢到焦点 |
| BF-2 Escape 不读 on_close | CAUGHT（check_api 47d）：Escape handled=false，模态关不掉 |
| BF-3 Escape 后不清焦点 | CAUGHT（check_api 47d）：focus 仍 ok / state 带 focus=ok |
| BF-4 无 mask 也圈作用域 | CAUGHT（check_api 47e）：非 mask Dialog 把 Tab 圈住 |

## 4. 不做

- **不做完整焦点陷阱库**：只做「可见 mask Dialog = Tab 边界」这一条最小作用域；不做 inert 标记、
  不做 `aria-hidden` 之类的语义树改动（语义树仍 15 字段不变）。
- **不做叠层焦点恢复**：多个模态同时可见时只圈盒表最后一个（最上层）；Escape 只关最上层并清焦点，
  不自动把焦点还给下层模态。
- **不做方向键 / Home / End / 三阶段传播**（M2-BD 边界不变）；`dispatch`/`input` 的坐标行为不改。
- **不改盒表、像素、语义树**：盒仍 38 字段、零像素变化（`check_paint` 154 不变）；不加错误码/语料/新导出。
- **不让 Escape 关 `mask:false` 的 Dialog**：非模态框的关闭按钮是 Close 盒（Enter 已能按），
  Escape 只管模态（没有模态时仍是未知键，S50/S55/47e/47f 钉住）。

## 5. 读数

| 项 | 前 | 后 |
| :--- | :--- | :--- |
| 契约 | 1.39.0 | **1.40.0**（仅 `lumen_key` 行为：`keyRules` 8 → **9**；盒 38 / 语义 15 / 导出 13 / 49 规则 / 10 错误码 / 12 屏语料不变） |
| `moon test` | 369 | **375**（+S53–S55 与 M2BF-1..3） |
| `moon test -p cmd/api` | 97 | **100**（+M2BF-1..3） |
| `check_api` | 327 | **333**（+§47 a–f） |
| `check_paint` / `check_skip` | 154 / 5（基线 65） | **154 / 5（基线 65，不变：零像素变化）** |
| 变异 `mut_bf` | 无 | **4/4**（BF-1..4 均 CAUGHT，check_api §47） |
| 台账 | 189 全闭 | **190 全闭**（B1 `keyShape.boxes` 37→38 文档漂移，当场关） |
| 设计过程 | 84 条 | **87 条**（本段 3 条） |
| 门禁 | 11 道全绿 | **11 道全绿**（pre=170） |
| kb | 598 块 | **606 块**（+规格卡 7 块 + E131 1 块） |
| 度量 | 由 `度量.py` 以 `.csiv/obs_be.json` 重算 | 由 `度量.py` 以 `.csiv/obs_bf.json` 重算（值以 `.csiv/metrics.json` 为准） |

## 6. 偏差

| # | 偏差 | 实测 | 处置 |
| :--- | :--- | :--- | :--- |
| B1 | M2-BE 抬盒字段到 38 时 `schema/api-contract.json` 的 `keyShape.boxes` 说明仍写「37 字段盒」（文档漂移；无判据读这句话） | M2-BF 改 `keyRules`/`keyShape` 时发现，顺手改为「38 字段盒」 | 记规格卡 §6 B1 与台账（minor 当场关）；`check_api` 45a/47a 与 46a 继续钉 38 字段 |

## 7. 可信基

- **E131 立**：模态 Dialog 是 Tab 的焦点边界（可见 + mask + 最后一个），Escape 只走该 Dialog 的 `on_close`
  且成功后清掉子树内焦点；无模态的屏与 1.39.0 逐字节相同——S53–S55 + M2BF-1..3 + 47a–f + `mut_bf` 4/4 钉住。
- **仍可信的边界**：只圈可见 mask Dialog、按盒表 `parent` 判祖先；叠层只处理最上层；Escape 不做焦点恢复；
  非 mask Dialog 的 Escape 仍是未知键；盒/像素/语义树/导出面/错误码全不变。
- **CUI 借鉴**：CUI 的 Overlay 按声明顺序与 owner 管理 + 焦点作用域的最小一条（模态 = 焦点边界 + Escape 关闭），
  详见 `docs/CUI-借鉴笔记.md`；Capture/Target/Bubble 三阶段与通用焦点陷阱仍未搬。
- **不变的事实**：导出 13 / `dispatchRules` 49 / 错误码 10 / 12 屏语料 / 盒 38 字段 / 语义 15 字段；
  零像素变化（`check_paint` 154 不变）；R1 已由 ADR-009 拍板为宿主绘制。
