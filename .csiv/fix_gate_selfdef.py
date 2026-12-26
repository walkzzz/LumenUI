# -*- coding: utf-8 -*-
"""修 check_api.mjs 门禁自崩：18 段与 21 段里「找不到目标盒」必须给 FAIL 行，不许抛异常。

来历（M2-M 变异 MUT-7 实测）：schema 撤掉 Checkbox/Switch 的 enabled 后，
`enabled: false` 被 E1a 整行拒，`boxes.find(...)` 返回 undefined，
`subB.x` 直接抛 TypeError，门禁以「栈」结束、红行数为 0。
那条链上真正红的是 moon test（11 条），但门禁自己的崩溃**不能算判据守住了**——
真实回归发生时，我们只会看到一个栈，不知道哪条判据破了。E67 的补充：
**门禁必须对「输入被上游拒掉」这种情况给出 FAIL 行，而不是解引用崩掉。**
"""
import io

P = r"D:\forMoonbit365\LumenUI\tools\check_api.mjs"
s = io.open(P, encoding="utf-8").read()

# ---- 18a：subB 可能不存在 ----
old18 = """  const subB = dis1.boxes.find((b) => b.id === 'sub');
  const dis1r = JSON.parse(lumen_dispatch(
    ['Column { id: "root", spacing: 0 }',
     'Button { id: "sub", parent_id: "root", label: "提交", enabled: false, on_tap: "hide:tip" }',
     'Text { id: "tip", parent_id: "root", text: "结果" }'].join('\\n'),
    dis1.state, Math.floor(subB.x + subB.w / 2), Math.floor(subB.y + subB.h / 2)));
  (dis1r.hit === true && dis1r.id === 'sub' && dis1r.handled === false &&
   dis1r.blocked === true && dis1r.handler === '' && dis1r.state === dis1.state &&
   dis1r.state.indexOf('hidden=') === -1 && subB.en === false)
    ? ok(`18a 禁用不执行：点 sub → hit=true blocked=true handled=false，state 原样未变`)
    : bad(`18a 禁用没挡住：${JSON.stringify([dis1r.hit, dis1r.id, dis1r.handled, dis1r.blocked, dis1r.handler, dis1r.state, subB.en]).slice(0, 300)}`);"""
new18 = """  const subB = dis1.boxes.find((b) => b.id === 'sub');
  // 门禁自守：目标盒不存在（典型原因：`enabled` 字段被 schema 撤掉，整行被 E1a 拒）
  // 必须报 FAIL 行，不许解引用 undefined 崩掉——崩溃有红行数 0 的假绿风险（MUT-7 实测）。
  if (!subB) {
    bad(`18a 目标盒 sub 根本不存在：声明被整行拒（rejected=${dis1.rejected}），本段判据失效`);
  } else {
    const dis1r = JSON.parse(lumen_dispatch(
      ['Column { id: "root", spacing: 0 }',
       'Button { id: "sub", parent_id: "root", label: "提交", enabled: false, on_tap: "hide:tip" }',
       'Text { id: "tip", parent_id: "root", text: "结果" }'].join('\\n'),
      dis1.state, Math.floor(subB.x + subB.w / 2), Math.floor(subB.y + subB.h / 2)));
    (dis1r.hit === true && dis1r.id === 'sub' && dis1r.handled === false &&
     dis1r.blocked === true && dis1r.handler === '' && dis1r.state === dis1.state &&
     dis1r.state.indexOf('hidden=') === -1 && subB.en === false)
      ? ok(`18a 禁用不执行：点 sub → hit=true blocked=true handled=false，state 原样未变`)
      : bad(`18a 禁用没挡住：${JSON.stringify([dis1r.hit, dis1r.id, dis1r.handled, dis1r.blocked, dis1r.handler, dis1r.state, subB.en]).slice(0, 300)}`);
  }"""
assert old18 in s, "18a 锚点未找到"
s = s.replace(old18, new18, 1)

# ---- 21b / 21c / 21d：find(...) 也可能 undefined ----
old21b = """  const ocSubmit = ocB.boxes.find((b) => b.id === 'submit');
  (ocR.state === 'disabled=submit' && ocB.state === 'checked=agree'
    && ocSubmit.en === true && ocB.handled === true)"""
new21b = """  const ocSubmit = ocB.boxes.find((b) => b.id === 'submit');
  (!ocSubmit
    ? bad(`21b 目标盒 submit 根本不存在：rejected=${ocR.rejected}`)
    : ocR.state === 'disabled=submit' && ocB.state === 'checked=agree'
    && ocSubmit.en === true && ocB.handled === true)"""
assert old21b in s
s = s.replace(old21b, new21b, 1)

old21c = """    && blkB.boxes.filter((b) => b.id === 'submit')[0].en === false"""
new21c = """    && (blkB.boxes.find((b) => b.id === 'submit') || { en: null }).en === false"""
assert old21c in s
s = s.replace(old21c, new21c, 1)

old21d = """  const oc2en = oc2b.boxes.filter((b) => b.id === 'submit')[0].en;"""
new21d = """  const oc2en = (oc2b.boxes.find((b) => b.id === 'submit') || { en: null }).en;"""
assert old21d in s
s = s.replace(old21d, new21d, 1)

io.open(P, "w", encoding="utf-8", newline="\n").write(s)
print("已修 4 处门禁自崩点")
