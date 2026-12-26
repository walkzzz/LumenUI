# -*- coding: utf-8 -*-
"""M2-L：修 check_api 第 20 段的两条判据（20d 参数传错、20e 用了 render 才有的字段）。"""
import io

P = r"D:\forMoonbit365\LumenUI\tools\check_api.mjs"
s = io.open(P, encoding="utf-8").read()

start = s.index("  // 20d 三个动词幂等")
end = s.index("  // 20f 脏 state 往返归一")
NEW = r'''  // 20d 只有 Checkbox / Switch 会自动翻转：点 Switch 生效、点 Button/Text 不塞 checked 段，
  //     且两个开关互不影响（checked 是集合，不是 selected 那种同父互斥）。
  //     注：三个动词（check/uncheck/togglecheck）在跨边界上不可直接传（dispatch 只吃坐标），
  //     它们的幂等与翻转由 moon test 的 S26c 独占覆盖——两层门禁分工，不互相冒充。
  const ndSrc = [
    'Column { id: "root", spacing: 8, padding: 16 }',
    'Checkbox { id: "cb", parent_id: "root", label: "勾" }',
    'Switch { id: "sw", parent_id: "root", label: "开" }',
    'Button { id: "b", parent_id: "root", label: "普通按钮" }',
    'Text { id: "t", parent_id: "root", text: "一句话" }',
  ].join('\n');
  const nd0 = JSON.parse(lumen_render(ndSrc));
  const nb = (id) => nd0.boxes.find((x) => x.id === id);
  const hitAt = (b) => [b.x + b.w / 2, b.y + b.h / 2];
  const [swX, swY] = hitAt(nb('sw'));
  const nd1 = JSON.parse(lumen_dispatch(ndSrc, nd0.state, swX, swY));
  const nd1cb = nd1.boxes.find((x) => x.id === 'cb');
  const nd1sw = nd1.boxes.find((x) => x.id === 'sw');
  const [bX, bY] = hitAt(nb('b'));
  const nd2 = JSON.parse(lumen_dispatch(ndSrc, nd1.state, bX, bY));
  const [tX, tY] = hitAt(nb('t'));
  const nd3 = JSON.parse(lumen_dispatch(ndSrc, nd1.state, tX, tY));
  (nd1.kind === 'Switch' && nd1.handled === true && nd1.state === 'checked=sw'
    && nd1sw.on === true && nd1cb.on === false
    && nd2.handled === false && nd2.state === nd1.state
    && nd3.handled === false && nd3.state === nd1.state
    && nd2.state.includes('checked=sw') && nd3.state.includes('checked=sw') === false)
    ? ok(`20d 只开关翻转：点 Switch -> "${nd1.state}"，cb 不受影响；点 Button/Text 原地不动`)
    : bad(`20d 翻转口径不对：nd1=${JSON.stringify([nd1.kind, nd1.handled, nd1.state, nd1sw.on, nd1cb.on])} nd2=${JSON.stringify([nd2.handled, nd2.state])} nd3=${JSON.stringify([nd3.handled, nd3.state])}`);

  // 20e 未知段保留：库不替宿主删段（dispatch 回包没有 rejected 字段，只看 state 与盒数）
  const uSrc = 'Column { id: "root", spacing: 8 }\nText { id: "t", parent_id: "root", text: "一句话" }';
  const u1 = JSON.parse(lumen_dispatch(uSrc, 'foo=bar', -1, -1));
  const u2 = JSON.parse(lumen_dispatch(uSrc, 'weird=1;hidden=nope', -1, -1));
  (u1.state === 'foo=bar' && u1.boxes.length === 2
    && u2.state.includes('hidden=nope') && u2.state.includes('weird=1')
    && u2.boxes.length === 1)
    ? ok(`20e 未知段原样保留："foo=bar" 回包不变；与已知段混排都在（${u2.state}）`)
    : bad(`20e 未知段被吞：${JSON.stringify([u1.state, u1.boxes.length, u2.state, u2.boxes.length])}`);

'''
s = s[:start] + NEW + s[end:]
io.open(P, "w", encoding="utf-8", newline="\n").write(s)
print("已替换 20d/20e")
