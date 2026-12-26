# M2-Z：契约升到 1.28.0、boxes 加 tabs/tab（第 30/31）、dispatchRules 44→47。
import io, json, collections

p = 'schema/api-contract.json'
with io.open(p, encoding='utf-8', newline='') as f:
    raw = f.read()
crlf = '\r\n' in raw
txt = raw.replace('\r\n', '\n')
doc = json.loads(txt, object_pairs_hook=collections.OrderedDict)

assert doc['apiVersion'] == '1.27.0', doc['apiVersion']
doc['apiVersion'] = '1.28.0'

# 1. boxes 字段串
old = ',mask,elev}>'
assert old in doc['renderShape']['boxes'], doc['renderShape']['boxes'][-160:]
doc['renderShape']['boxes'] = doc['renderShape']['boxes'].replace(old, ',mask,elev,tabs,tab}>', 1)

# 2. dispatchRules
rules = doc['dispatchRules']
assert len(rules) == 44, len(rules)

r45 = ('`E3`（跨字段约束）是闸门的职责，不是绘制层的兜底（**E96**，1.28.0）。'
       '1.27.0 的闸门逐字段校验（`E1a` 无字段 / `E1b` 值域 / `E1c` 结构），'
       '拦得住 `active: 33`，拦不住 `count: 2, active: 5`——两个值各自都在域内（`active∈[0,32]`、`count∈[1,32]`），'
       '合起来却说「2 个槽位里第 5 个是活动的」。这种声明若放到绘制层，就是让绘制层去钳位一个'
       '「本来就不该存在」的索引，而钳位分支永远得不到合法输入、也就永远不会被用例证明。'
       '所以 `E3` 与 `E1a`/`E1b` 同级（整行拒、不计入 `mounted`）。'
       '本段只在 `Tabs` 上开两条：① 写了 `active` 却没有 `count`（活动索引离开槽位数不成立）；'
       '② `active >= count`（越界）。**判定只在两个字段都通过单字段校验时进行**——值域错报 `E1b`，不叠加 `E3`，'
       '一条坏值只该有一个错。其它组件的跨字段语义（如 `Slider.min/max`）本段不开口子，也不假装已覆盖。')

r46 = ('两端共用的几何公式必须写成**边界式**，不许写成累加式（**E97**，1.28.0）。'
       '`Tabs` 的槽位等分：左边界 `L(i) = x + w*i/n`、右边界 `R(i) = x + w*(i+1)/n`（整数除法向零截断）；'
       '累加式 `L(i+1) = R(i)` 会让每一格的整数截断逐格累积，最后一格的右边界到不了 `x + w`，'
       '格数越多偏得越明显（32 格时累计偏差可达十几像素），指示条与全部竖线一起往左挤。'
       '边界式的判据是硬性等式：`R(n-1) == x + w`（像素域即 `(x+w)*S`），8 个 `count` 全查（`check_api` 34e）。'
       '这条同时是「两端同源」的前提：只要两侧照抄同一条边界式，等分结果**逐项相同**，'
       '跨端判据才敢判等值（对比第 43 条：机理不同的部分仍只判存在/单调/边界）。')

r47 = ('`Tabs.count` / `Tabs.active` 的契约（1.28.0）：`count`（`1..32`）是**第 30 个盒字段** `tabs`、'
       '`active`（`0..32`）是**第 31 个** `tab`。两者缺省都是 `-1`——`count` 的最小合法值是 `1`、'
       '`active: 0` 是合法值（第一格），所以 `0` 不能当哨兵（E89）；`-1` 只表示「这件事没说」。'
       '**缺省在布局核解析**：`count` 没写 → `tabs = tab = -1`（整条只有基线，与 1.27.0 逐像素一致）；'
       '`count` 写了、`active` 没写 → `tab = 0`（有槽位总得有一格亮）。绘制层**不做这个兜底**——'
       '两侧各判一遍「缺省算几」就是给同一个概念两个答案（同 E87 的理由）。只有 `Tabs` 有值，其余 kind 恒 `-1`，'
       '且两者恒同时为 `-1` 或同时为有效值（`check_api` 28f 判成对）。**不改几何**（E86）：'
       '`count: 32` 与不写的盒是同一个 `336×40`。绘制口径：基线（`MUTED`，2*S）恒画；'
       '`tabs >= 1` 时画 `count-1` 条竖向分隔（`MUTED`，宽 `S`，`y+8*S` 到 `y+h-4*S`，'
       '**格宽 < 4*S 时抽掉**——1px 线挤在 2–3px 格里只会糊成一条灰带），并在 `tab` 那格底部画主色指示条'
       '（宽 = 格宽、高 `2*S`，盖在基线上）。三条限制：① 指示条**不参与命中**（命中矩形仍是整个 `Tabs` 盒）；'
       '② **不做**文字标签——`Tabs` 是叶子、没有 `labels` 字段，槽位里画什么是下一段（M2-AA）的事，'
       '本段不假装已经解决；③ `tab` 在绘制层**不钳位**，越界的合法性完全由 `E3` 负责。')

rules.append(r45)
rules.append(r46)
rules.append(r47)

out = json.dumps(doc, ensure_ascii=False, indent=2) + '\n'
if crlf:
    out = out.replace('\n', '\r\n')
with io.open(p, 'w', encoding='utf-8', newline='') as f:
    f.write(out)
print('apiVersion', doc['apiVersion'], '| rules', len(rules), '| boxes 字段数',
      doc['renderShape']['boxes'].split('array<{')[1].split('}>')[0].count(',') + 1)
