# -*- coding: utf-8 -*-
"""M2-L：给 check_api.mjs 追加第 20 段（20a–20f）。"""
import io

P = r"D:\forMoonbit365\LumenUI\tools\check_api.mjs"
s = io.open(P, encoding="utf-8").read()

BLOCK = r'''
  // 第 20 段 M2-L：`checked` 段、三个开关动词、点击自动翻转、未知段保留
  //     来历：`.csiv/exp_m2l.mjs` 实测——点 Checkbox `handled=false`；`checked=cb` 被吞；
  //     `foo=bar` 静默丢弃且 rejected=0 无诊断；声明 `checked:true` 直接进盒表、state 完全不影响 on。
  //     这一段全部走 dispatch 真链路（render 回的 state 必须递回），不碰字符串计数（E55）。

  // 20a 控制变量（state 侧）：同一份声明，只改 state 里有没有 checked 段，
  //     两盒差异必须**恰好只在 on**——M2-K 的 19a 钉的是声明侧，这里钉运行侧。
  const stBoxes = (state) => JSON.parse(lumen_dispatch([
    'Column { id: "root", spacing: 8, padding: 12 }',
    'Checkbox { id: "cb", parent_id: "root", label: "同一句话" }',
  ].join('\n'), state, -1, -1)).boxes.find((b) => b.id === 'cb');
  const sOn = stBoxes('checked=cb'), sOff = stBoxes('hidden=nope');
  const sDiff = Object.keys(sOn).filter((k) => JSON.stringify(sOn[k]) !== JSON.stringify(sOff[k]));
  (sDiff.length === 1 && sDiff[0] === 'on' && sOn.on === true && sOff.on === false)
    ? ok(`20a state 侧控制变量：差异键恰好 ["on"]（${sOn.on}/${sOff.on}）`)
    : bad(`20a 差异键不是 ["on"]：${JSON.stringify(sDiff)} on=${sOn.on}/${sOff.on}`);

  // 20b state 是唯一真相：声明 checked:true，但 state 里没有 checked 段 → 全部关
  const declSrc = [
    'Column { id: "root", spacing: 8 }',
    'Checkbox { id: "cb", parent_id: "root", label: "记住我", checked: true }',
    'Switch { id: "sw", parent_id: "root", label: "推送", on: true }',
  ].join('\n');
  const declR = JSON.parse(lumen_render(declSrc));
  // render 的首帧 state 必须折进声明，两个都开
  const firstOn = declR.boxes.filter((b) => b.id === 'cb' || b.id === 'sw').map((b) => b.on);
  // 把这份 state 递回去，仍然两个都开
  const keepOn = JSON.parse(lumen_dispatch(declSrc, declR.state, -1, -1)).boxes
    .filter((b) => b.id === 'cb' || b.id === 'sw').map((b) => b.on);
  // 换成一份不含 checked 的 state：声明失效，两个都关
  const killOn = JSON.parse(lumen_dispatch(declSrc, 'hidden=nope', -1, -1)).boxes
    .filter((b) => b.id === 'cb' || b.id === 'sw').map((b) => b.on);
  (declR.state.includes('checked=cb') && declR.state.includes('sw')
    && JSON.stringify(firstOn) === '[true,true]'
    && JSON.stringify(keepOn) === '[true,true]'
    && JSON.stringify(killOn) === '[false,false]')
    ? ok(`20b state 覆盖声明：首帧 state="${declR.state}" 折进声明；递回仍开；不含 checked 则全关`)
    : bad(`20b state 未接管 on：state="${declR.state}" first=${JSON.stringify(firstOn)} keep=${JSON.stringify(keepOn)} kill=${JSON.stringify(killOn)}`);

  // 20c 点击自动翻转（两跳，真链路）：不需要 on_tap；第一跳开、第二跳关
  const tapSrc = [
    'Column { id: "root", spacing: 8, padding: 16 }',
    'Checkbox { id: "cb", parent_id: "root", label: "记住我" }',
  ].join('\n');
  const t0 = JSON.parse(lumen_render(tapSrc));
  const tcb = t0.boxes.find((b) => b.id === 'cb');
  const t1 = JSON.parse(lumen_dispatch(tapSrc, t0.state, tcb.x + 8, tcb.y + 16));
  const t1cb = t1.boxes.find((b) => b.id === 'cb');
  const t2 = JSON.parse(lumen_dispatch(tapSrc, t1.state, t1cb.x + 8, t1cb.y + 16));
  const t2cb = t2.boxes.find((b) => b.id === 'cb');
  (t1.hit === true && t1.kind === 'Checkbox' && t1.handler === '' && t1.handled === true
    && t1.state === 'checked=cb' && t1cb.on === true
    && t2.handled === true && t2.state === '' && t2cb.on === false)
    ? ok(`20c 点击自动翻转两跳："" -> "checked=cb" -> ""（handler 空也算 handled）`)
    : bad(`20c 自动翻转不对：t1=${JSON.stringify([t1.kind, t1.handler, t1.handled, t1.state, t1cb.on])} t2=${JSON.stringify([t2.handled, t2.state, t2cb.on])}`);

  // 20d 三个动词幂等：check 两次只留一个；uncheck 不在集合里仍 handled=true；togglecheck 翻转
  const vbSrc = [
    'Column { id: "root", spacing: 8 }',
    'Checkbox { id: "cb", parent_id: "root", label: "勾" }',
    'Switch { id: "sw", parent_id: "root", label: "开" }',
  ].join('\n');
  const v1 = JSON.parse(lumen_dispatch(vbSrc, 'check:cb', -1, -1));
  const v2 = JSON.parse(lumen_dispatch(vbSrc, v1.state, 'check:cb', -1, -1));
  const v3 = JSON.parse(lumen_dispatch(vbSrc, '', 'uncheck:cb', -1, -1));
  const v4 = JSON.parse(lumen_dispatch(vbSrc, 'checked=cb', 'uncheck:cb', -1, -1));
  const v5 = JSON.parse(lumen_dispatch(vbSrc, 'checked=cb', 'togglecheck:cb', -1, -1));
  const v6 = JSON.parse(lumen_dispatch(vbSrc, 'checked=cb', 'check:sw', -1, -1));
  const v7 = JSON.parse(lumen_dispatch(vbSrc, '', 'togglecheck:t_nope', -1, -1));
  (v1.handled === true && v1.state === 'checked=cb'
    && v2.handled === true && v2.state === 'checked=cb'
    && v3.handled === true && v3.state === ''
    && v4.handled === true && v4.state === ''
    && v5.handled === true && v5.state === ''
    && v6.handled === true && v6.state === 'checked=cb,sw'
    && v7.handled === false && v7.state === '')
    ? ok(`20d 三动词：check 幂等、uncheck 幂等、togglecheck 翻转、追加按动作序、坏 target 走不通`)
    : bad(`20d 动词语义不对：${JSON.stringify([v1.state, v2.state, v3.state, v4.state, v5.state, v6.state, v7.handled, v7.state])}`);

  // 20e 未知段保留：库不替宿主删段
  const uSrc = 'Column { id: "root", spacing: 8 }\nText { id: "t", parent_id: "root", text: "一句话" }';
  const u1 = JSON.parse(lumen_dispatch(uSrc, 'foo=bar', -1, -1));
  const u2 = JSON.parse(lumen_dispatch(uSrc, 'weird=1;hidden=nope', -1, -1));
  (u1.state === 'foo=bar'
    && u2.state.includes('hidden=nope') && u2.state.includes('weird=1')
    && u2.rejected === 0)
    ? ok(`20e 未知段原样保留："foo=bar" 回包不变；与已知段混排都在（${u2.state}）`)
    : bad(`20e 未知段被吞：${JSON.stringify([u1.state, u2.state, u2.rejected])}`);

  // 20f 脏 state 往返归一：encode(parse(x)) 必须幂等，且真语料 on 仍全 false
  const dirty = 'value=a:1;weird=2;checked=cb,cb;hidden=h1;selected=s1;scroll=g:9';
  const once = JSON.parse(lumen_dispatch(uSrc, dirty, -1, -1)).state;
  const twice = JSON.parse(lumen_dispatch(uSrc, once, -1, -1)).state;
  let fBad = 0, fBoxes = 0, fOn = [];
  for (const c of corpus) {
    const r = JSON.parse(lumen_render(c.source));
    fBoxes += r.boxes.length;
    if (r.rejected !== 0) fBad += 1;
    for (const b of r.boxes) if (b.on !== false) fOn.push(`${c.name}:${b.id}`);
  }
  (once === twice && once.includes('checked=cb,sw') === false && once.split('checked=cb').length === 2
    && once.indexOf('hidden=h1') < once.indexOf('selected=s1')
    && once.indexOf('selected=s1') < once.indexOf('checked=cb')
    && fBad === 0 && fBoxes === 96 && fOn.length === 0)
    ? ok(`20f 脏 state 归一幂等 + 真语料 11 屏 0 拒绝 ${fBoxes} 盒 on 全 false（归一="${once}"）`)
    : bad(`20f 归一不稳或误伤真语料：once="${once}" twice="${twice}" rejectedScreens=${fBad} boxes=${fBoxes} on=${JSON.stringify(fOn).slice(0, 160)}`);
'''

# 插在 19f 那段的收尾 `}` 之后：定位最后一个 `console.log(fail === 0`
anchor = "\nconsole.log(fail === 0 ? 'RESULT OK'"
i = s.rindex(anchor)
# 往前找最近的 `}`（第 19 段结束）+ 空行
head = s[:i]
tail = s[i:]
new = head.rstrip("\n") + "\n" + BLOCK + tail
io.open(P, "w", encoding="utf-8", newline="\n").write(new)
print("已插入第 20 段，文件行数", new.count("\n"))
