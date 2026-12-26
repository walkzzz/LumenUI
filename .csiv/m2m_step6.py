# -*- coding: utf-8 -*-
"""M2-M 实现第五部分：dispatch 里的 on_change 执行（toggle 之后、on_tap 之前）。"""
import io

P = r"D:\forMoonbit365\LumenUI\probe\lumen-moon\event.mbt"
s = io.open(P, encoding="utf-8").read()


def rep(old, new, label):
    global s
    if old not in s:
        print("MISS", label)
        return
    s = s.replace(old, new, 1)
    print("OK  ", label)


# 把「toggle 之后直接 find_handler」改成「toggle → on_change → on_tap」
rep(
    '      let (handler, action) = find_handler(visible, path)\n'
    '      let (handled, next_raw) = if handler == "" {\n'
    '        // 没有 on_tap：翻转本身已经算「处理了」（toggled），否则才是真的什么也没做\n'
    '        (toggled, st_after_toggle)\n'
    '      } else {\n'
    '        // M2-F：传**完整 AST**，不是过滤后的可见树。`show` 要回答两个问题——目标到底存不存在、\n'
    '        // 它的祖先里谁被藏着——这两件事在过滤后的树上问不出来（被藏的恰好都被摘掉了）。\n'
    '        let (aok, araw) = apply_action(nodes, action, st_after_toggle)\n'
    '        (aok || toggled, araw)\n'
    '      }',

    '      // M2-M：`on_change` —— 开关翻转之后，跑它自己声明的那条动作。\n'
    '      //\n'
    '      // 为什么在 toggle 之后：标签就是「change」，它该看到**变化之后**的状态\n'
    '      // （S27h 用自指的 `check:agree` 分辨这个顺序：先 toggle 再 check 幂等 → 终态 on；\n'
    '      //  反过来则 check 成 on 又被 toggle 翻成 off）。\n'
    '      // 为什么在 on_tap 之前：on_tap 是页面自己的业务动作，on_change 是控件的副作用，\n'
    '      // 副作用先落地，业务动作看到的是「副作用已经生效」的世界。\n'
    '      // 失败不回滚翻转（S27f）：翻转是控件语义，on_change 是附加副作用——\n'
    '      // 宿主写错一个 id，不该让用户点了没反应（那样更问不出问题）。\n'
    '      let mut st_after_change = st_after_toggle\n'
    '      if toggled {\n'
    '        let mut ocv = ""\n'
    '        for n in nodes {\n'
    '          if n.id == h.id {\n'
    '            ocv = str_field(n.fields, "on_change")\n'
    '          }\n'
    '        }\n'
    '        if ocv != "" {\n'
    '          let (cok, craw) = apply_action(nodes, ocv, st_after_toggle)\n'
    '          if cok {\n'
    '            st_after_change = craw\n'
    '          }\n'
    '        }\n'
    '      }\n'
    '      let (handler, action) = find_handler(visible, path)\n'
    '      let (handled, next_raw) = if handler == "" {\n'
    '        // 没有 on_tap：翻转本身已经算「处理了」（toggled），否则才是真的什么也没做\n'
    '        (toggled, st_after_change)\n'
    '      } else {\n'
    '        // M2-F：传**完整 AST**，不是过滤后的可见树。`show` 要回答两个问题——目标到底存不存在、\n'
    '        // 它的祖先里谁被藏着——这两件事在过滤后的树上问不出来（被藏的恰好都被摘掉了）。\n'
    '        let (aok, araw) = apply_action(nodes, action, st_after_change)\n'
    '        (aok || toggled, araw)\n'
    '      }',

    "on_change 执行",
)

io.open(P, "w", encoding="utf-8", newline="\n").write(s)

# S27g：r0 也要走真实链路
Q = r"D:\forMoonbit365\LumenUI\probe\lumen-moon\m2m_wbtest.mbt"
t = io.open(Q, encoding="utf-8").read()
old = '  let r0 = m2m_boxes(nodes, "")\n  assert_eq(m2m_find(r0, "agree").en, false)'
new = (
    '  // 空 state 在 M2-M 之后意味着「没人被禁用」，所以这里必须先取初态——\n'
    '  // 断言的是「声明 enabled:false 真被折进了 disabled 段」这条链，不是放水。\n'
    '  let s0 = encode_state(init_state(nodes))\n'
    '  assert_eq(s0, "disabled=agree")\n'
    '  let r0 = m2m_boxes(nodes, s0)\n'
    '  assert_eq(m2m_find(r0, "agree").en, false)'
)
if old in t:
    t = t.replace(old, new, 1)
    print("OK   S27g r0")
else:
    print("MISS S27g r0")
old2 = '  let d = m2m_tap(nodes, "", "agree")\n  assert_eq(d.hit, true)\n  assert_eq(d.blocked, true)'
if old2 in t:
    t = t.replace(old2, '  let d = m2m_tap(nodes, s0, "agree")\n  assert_eq(d.hit, true)\n  assert_eq(d.blocked, true)', 1)
    print("OK   S27g tap")
else:
    print("MISS S27g tap")
old3 = '  // 一个字都不动：没翻、没跑 on_change\n  assert_eq(d.state, "")'
if old3 in t:
    t = t.replace(old3, '  // 一个字都不动：没翻、没跑 on_change，disabled 段原样回来\n  assert_eq(d.state, s0)', 1)
    print("OK   S27g state")
else:
    print("MISS S27g state")
io.open(Q, "w", encoding="utf-8", newline="\n").write(t)
