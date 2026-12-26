# -*- coding: utf-8 -*-
"""21d 判据修正：第二次点击是**取消勾选**（checked 段清空），on_change 的副作用幂等留下。

原判据 `oc2b.state === oc2a.state` 站错了位置——它假定了「连点两次状态相同」，
但 toggle 的定义就是每次翻转，所以真实行为必然是 checked 段来去。
真正该钉的是：**副作用不漂移**（第二次点击后 submit 仍禁用、disabled 段还在），
这一条能抓住「on_change 只在勾上时跑、取消时把副作用撤销」这类错。
"""
import io

P = r"D:\forMoonbit365\LumenUI\tools\check_api.mjs"
s = io.open(P, encoding="utf-8").read()

old = """  (oc2a.state === 'checked=agree;disabled=submit' && oc2b.state === oc2a.state && oc2en === false)
    ? ok(`21d on_change 幂等：连点两次 state 与 en 稳定（"${oc2a.state}"）`)
    : bad(`21d 连点两次漂移：${JSON.stringify([oc2a.state, oc2b.state, oc2en])}`);"""
new = """  (oc2a.state === 'checked=agree;disabled=submit' && oc2b.state === 'disabled=submit' && oc2en === false)
    ? ok(`21d on_change 幂等：第一次 "${oc2a.state}"，取消勾选后副作用仍在（"${oc2b.state}"，en 仍 false）`)
    : bad(`21d 连点两次漂移：${JSON.stringify([oc2a.state, oc2b.state, oc2en])}`);"""
assert old in s
s = s.replace(old, new, 1)
io.open(P, "w", encoding="utf-8", newline="\n").write(s)
print("ok")
