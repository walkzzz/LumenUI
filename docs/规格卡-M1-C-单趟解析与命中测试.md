# 规格卡 · M1-C 单趟解析与命中测试

日期：2026-12-26 ｜ 前置：`docs\规格卡-M1-B-单次调用与版本.md` ｜ API 版本 `1.2.0`

## 一、为什么动这两处

M1-B 之后，「画得出」已有 8 屏 62 盒作证，但两件事仍是空的：

1. **几何与诊断来自两趟解析**：`check_file` 一遍、`mount_nodes` 一遍，两份重复的 fatal 判定各自维护。改一处漏一处，就会出现「诊断说这行拒了、几何却画上去」。
2. **点不动**：页面只有绘制层，鼠标点下去没有任何东西能回答「点到了谁」。UI 不能接受点击就不是 UI。

## 二、单趟解析

`CheckResult` 增加 `nodes`：这一趟挂上来的节点就是结论的一部分。`mount_nodes` 退化成它的视图：

```moonbit
pub fn mount_nodes(lines : Array[String]) -> Array[Node] {
  check_file(lines).nodes
}
```

原来那段「自己再扫一遍文本、自己再判一次 E0/E1a/E1b/E1c」的重复逻辑被删掉；`lumen_render` 内部改成 `layout_screen(r.nodes)`。

**实测代价对照（`.csiv\perf_m1c.js`，8 屏 × 40 轮）**：

| 路径 | 耗时 |
|---|---|
| 单趟 `lumen_render` | 2.40 ms/轮 |
| 两趟 `check + layout` | 2.42 ms/轮 |
| 省下 | 0.02 ms（0.7%） |

**别把这条当性能优化卖**：解析本身只占很小一块，真正省不下来的是布局。它的价值是**语义**——几何与诊断必然同源，不再有「诊断 A、几何 B」的窗口。谁要说它提速了，拿这行 0.7% 去打。

## 三、命中测试

新增导出 `lumen_hittest(source, x, y)`：

```json
{"hit":true,"id":"ok","kind":"Button","depth":3,"path":["root","confirm","acts","ok"]}
{"hit":false,"id":"","kind":"","depth":-1,"path":[]}
```

规则（写进 `schema\api-contract.json` 的 `hitRules`）：

- 半开区间：含左/上，不含右/下（与 Canvas 铺贴一致）；
- 同深度重叠取后者（后画的在上）；
- 点空就回 `hit:false`，**不返回最近的盒**。

### 踩到的真缺陷：祖先不能靠矩形猜

第一版 `hit_path` 用「父恒包含子」的不变式推祖先：把所有包含点击点的盒按 depth 排序当链。`check_api` 当场把两条打红：

```
FAIL 05_dialog 最深盒 ok 中心(236,83) 命中 path:["root","bg","confirm","row2","acts","ok"]
```

`row2`（ListTile, y=72..120）与按钮区（y=61..105）重叠，它是 `ok` 的**兄弟线**，不是祖先。链里凭空多出一层，事件冒泡会把按钮点击先送给一个不相干的列表项。

修法：`Box` 带**声明的 parent**（`parent : String`，根为空串），`hit_path` 沿 parent 回溯再反转。修后同一点给出 `path:["root","confirm","acts","ok"]`，`row2` 消失。

这条同时改了 `layout_json` 的输出形状（多一个 `parent` 字段），8 屏 native 落盘 `layout_*.json` 已同步重生成。

## 四、判据与实测

| 编号 | 判据 | 阈值 | 实测 |
|---|---|---|---|
| C1 | 单趟同源 | `mount_nodes(l).length() == check_file(l).nodes.length()`，坏行两边一起丢 | A07 通过（2 挂 1 拒） |
| C2 | 最深盒中心必命中 | 每屏最深盒中心 → `hit=true` 且 `depth==maxDepth` | 门禁第 7 段全过 |
| C3 | path 自洽 | `path.length == depth+1` 且末项 == id | 同上 |
| C4 | 点空如实 | `(-5,-5)` 与 `(9999,9999)` → `hit=false`、`depth=-1`、`path=[]` | PASS |
| C5 | 版本 | 产物 `1.2.0` == 契约 `1.2.0` | PASS |
| C6 | 页面真接 | `play.html?hit=236,83#05_dialog` 打出 `命中 ok（Button, depth 3）· 冒泡链 root → confirm → acts → ok` | 截图 `canvas_hittest.png` |

`moon test` 49/49、`cmd/api` 7/7、`check_api.mjs` `RESULT OK`、`check_pages.py` errors=0、`check_tests.py` rc=0。

## 五、页面怎么用

- `play.html`：点画布 → MoonBit 回包写进诊断区；也支持 `?hit=x,y` 由脚本复现一次点击（无头截图留证）。
- `live.html`：点任意一屏的画布 → 统计行追加「命中 id（kind）冒泡链」。
- 页面自己一行几何都不算，全部问 MoonBit。

## 六、还没做的（别当成已有）

- 只有命中，没有**事件分发**：`on_tap` 字段还在语法里，没有执行器；命中链给了，冒泡策略（阻止、穿透）未定义。
- 没有 hover/按下态，没有键盘与无障碍焦点。
- 没有滚动容器命中（现在所有盒都在一屏内，滚动后坐标系要加偏移）。
