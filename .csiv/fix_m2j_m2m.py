# -*- coding: utf-8 -*-
"""M2-M：m2j 四条「用空 state 测声明禁用」的用例改为走真实链路。

口径变更（E68 待写）：`Box.en` 从 M2-M 起由 state 的 `disabled` 覆盖，
空 state = 无人禁用 = 全可用。声明 `enabled: false` 只是初值，必须由
`init_disabled` 折进 state 才生效。所以这四条要改成「先取初态，再递回」——
与 M2-L 修 S25b 同构，不是放水：新口径下反而多钉了一条「声明真被折进 state」。
"""
import io

P = r"D:\forMoonbit365\LumenUI\probe\lumen-moon\m2j_wbtest.mbt"
s = io.open(P, encoding="utf-8").read()


def rep(old, new, label):
    global s
    if old not in s:
        print("MISS", label)
        return
    s = s.replace(old, new, 1)
    print("OK  ", label)


# ---- S23b：滚动路径 ----
rep(
    '  let d = dispatch(nodes, "", px, py)\n'
    '  assert_eq(d.handled, true)',
    '  // M2-M：Box.en 由 state 覆盖，声明只是初值 → 必须先取初态再递回\n'
    '  let s0 = encode_state(init_state(nodes))\n'
    '  assert_eq(s0, "disabled=inner_dis")\n'
    '  let d = dispatch(nodes, s0, px, py)\n'
    '  assert_eq(d.handled, true)',
    "S23b",
)

# ---- S24 ----
rep(
    '  let d = dispatch(nodes, "", dx, dy)\n'
    '  assert_eq(d.hit, true)\n'
    '  assert_eq(d.id, "dis")',
    '  // M2-M：先取初态（声明 enabled:false 折进 disabled 段），再递回——口径见规格卡 §7\n'
    '  let s0 = encode_state(init_state(nodes))\n'
    '  assert_eq(s0, "disabled=dis")\n'
    '  let d = dispatch(nodes, s0, dx, dy)\n'
    '  assert_eq(d.hit, true)\n'
    '  assert_eq(d.id, "dis")',
    "S24 递入",
)
rep(
    '  assert_eq(d.action, "")\n'
    '  // 状态一个字都不许变：藏在其中的 `hide:tip` 没执行\n'
    '  assert_eq(d.state, "")',
    '  assert_eq(d.action, "")\n'
    '  // 状态一个字都不许变：藏在其中的 `hide:tip` 没执行，disabled 段原样回来\n'
    '  assert_eq(d.state, s0)',
    "S24 断言",
)

# ---- S24c ----
rep(
    '  let d = dispatch(nodes, "", dx, dy)\n'
    '  assert_eq(d.hit, true)\n'
    '  assert_eq(d.id, "del")',
    '  let s0 = encode_state(init_state(nodes))\n'
    '  assert_eq(s0, "disabled=del")\n'
    '  let d = dispatch(nodes, s0, dx, dy)\n'
    '  assert_eq(d.hit, true)\n'
    '  assert_eq(d.id, "del")',
    "S24c 递入",
)
rep(
    '  assert_eq(d.handler, "")\n'
    '  assert_eq(d.handled, false)\n'
    '  assert_eq(d.state, "")\n'
    '}',
    '  assert_eq(d.handler, "")\n'
    '  assert_eq(d.handled, false)\n'
    '  assert_eq(d.state, s0)\n'
    '}',
    "S24c 断言",
)

io.open(P, "w", encoding="utf-8", newline="\n").write(s)

# ---- API 层 A21 ----
Q = r"D:\forMoonbit365\LumenUI\probe\lumen-moon\cmd\api\m2j_wbtest.mbt"
t = io.open(Q, encoding="utf-8").read()
old = (
    '  let (x, y) = center_of(src, "del")\n'
    '  let d = lumen_dispatch(src, "", x, y)\n'
    '  assert_eq(count_of(d, "\\"blocked\\":true"), 1)'
)
new = (
    '  // M2-M：Box.en 由 state 覆盖 → 必须先看 render 回包里的 state，再原样递回。\n'
    '  // 这也顺手钉了「声明 enabled:false 真被折进 disabled 段」这条链（A29 会专门测）。\n'
    '  assert_eq(count_of(g, "\\"state\\":\\"disabled=del\\""), 1)\n'
    '  let (x, y) = center_of(src, "del")\n'
    '  let d = lumen_dispatch(src, "disabled=del", x, y)\n'
    '  assert_eq(count_of(d, "\\"blocked\\":true"), 1)'
)
if old in t:
    t = t.replace(old, new, 1)
    print("OK   A21")
else:
    print("MISS A21")
old2 = '  assert_eq(count_of(d, "\\"state\\":\\"\\""), 1)'
new2 = '  assert_eq(count_of(d, "\\"state\\":\\"disabled=del\\""), 1)'
if old2 in t:
    t = t.replace(old2, new2, 1)
    print("OK   A21 state 断言")
else:
    print("MISS A21 state")
io.open(Q, "w", encoding="utf-8", newline="\n").write(t)
