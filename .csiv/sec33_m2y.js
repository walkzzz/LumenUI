// 33) M2-Y：`Card.radius`（复用盒字段）+ `Card.elevation`（第 29 字段 `elev`）
//     判据口径见契约第 43/44 条与 E95：两端机理不同，这里只判「有没有 / 往哪边走 / 边界在哪」。
//     像素侧的存在性/单调性不在这里（这里是 API 与盒表），而在 check_paint 的 P56–P60。
const yScreen = (extra) => 'Column { id: "root", width: 360 }\n' +
  'Card { id: "c", parent_id: "root", title: "卡片"' + extra + '}\n' +
  'Text { id: "t", parent_id: "c", text: "内容" }\n';
const yBox = (extra, id) => {
  const out = JSON.parse(lumen_render(yScreen(extra))).boxes;
  return out.find((b) => b.id === id);
};
const yRej = (src) => JSON.parse(lumen_check(src)).diags;

// 33a 契约里 `elev` 是第 29 个、且 `mask` 在它前面（顺序不是审美：`shapeOk` 按序列判等）
fieldBefore('mask', 'elev') && lastField() === 'elev' && ctrFields.length === 29
  ? ok(`33a elev 是第 29 字段（排在 mask 之后，共 ${ctrFields.length} 个）`)
  : bad(`33a elev 的位置不对：last=${lastField()} n=${ctrFields.length}`);

// 33b `elev` 三态可分：`-1` = 没写、`0` = 显式贴平、`12` = 浮起
{
  const a = yBox('').elev, b = yBox(', elevation: 0').elev, c = yBox(', elevation: 12').elev;
  a === -1 && b === 0 && c === 12
    ? ok(`33b elev 三态可分（${a}/${b}/${c}）`)
    : bad(`33b elev 三态不可分：${a}/${b}/${c}`);
}

// 33c `elev` 不改几何，也不改盒数（E86）：四坐标与不写时逐项相同、盒数不变
{
  const p = (e) => JSON.parse(lumen_render(yScreen(e)));
  const a = p(''), b = p(', elevation: 12');
  const geo = (o) => JSON.stringify(o.boxes.map((x) => [x.id, x.x, x.y, x.w, x.h, x.depth]));
  geo(a) === geo(b) && a.boxes.length === b.boxes.length
    ? ok(`33c elevation 不改几何（${a.boxes.length} 盒四坐标逐项相同）`)
    : bad(`33c elevation 动了几何或盒数：${a.boxes.length} vs ${b.boxes.length}`);
}

// 33d `Card.radius` 复用 `radius`，`0` 是合法直角、不写是 -1
{
  const a = yBox('').radius, b = yBox(', radius: 0').radius, c = yBox(', radius: 24').radius;
  a === -1 && b === 0 && c === 24
    ? ok(`33d Card.radius 复用字段（${a}/${b}/${c}）`)
    : bad(`33d Card.radius 不对：${a}/${b}/${c}`);
}

// 33e 闸门完备：非 Card 写 `elevation` 必须 `E1a`（本段不动闸门，这条防「顺手放宽」）
{
  const d = yRej('Column { id: "root" }\nText { id: "t", parent_id: "root", text: "x", elevation: 4 }\n');
  const hit = d.some((x) => x.code === 'E1a' && String(x.msg).includes('elevation'));
  hit ? ok('33e 非 Card 写 elevation 被拒（E1a）')
      : bad(`33e 闸门放过了非 Card 的 elevation：${JSON.stringify(d).slice(0, 200)}`);
}

// 33f 边界：`elevation` 越界（-1 / 25）必须拒，且错误码是 E1b+E2（先实跑再钉码）
{
  const cases = [', elevation: -1', ', elevation: 25'];
  const got = cases.map((c) => yRej(yScreen(c)).map((x) => x.code).sort().join('+'));
  got.every((s) => s.includes('E1b') && s.includes('E2'))
    ? ok(`33f elevation 越界被拒（${got.join(' / ')}）`)
    : bad(`33f elevation 越界没被拒：${got.join(' / ')}`);
}

// 33g canvas 侧：`elev > 0` 必须真的设三个 shadow 属性，且用完 restore
//     为什么是行为判据：32b 那种「分支与常量在不在」的源码审计看不见「设了又立刻清掉」
//     （MUT-8 就是这么漏的，见 M2-X 复盘）。
{
  const calls = [];
  const fakeWin = {};
  new Function('window', readFileSync(join(root, 'assets/render', 'lumen_canvas.js'), 'utf8'))(fakeWin);
  const ctx = new Proxy({ canvas: { width: 720, height: 640 } }, {
    get(t, k) { return (k in t) ? t[k] : (...a) => { calls.push([String(k), ...a]); }; },
    set(t, k, v) { t[k] = v; calls.push(['set:' + String(k), v]); return true; },
  });
  fakeWin.LumenCanvas.drawBox(ctx, {
    id: 'c', kind: 'Card', parent: 'root', x: 20, y: 20, w: 200, h: 100, depth: 1,
    vis: true, clip: '', sel: false, radius: -1, elev: 12,
  });
  const names = calls.map((c) => c[0]);
  const blur = calls.find((c) => c[0] === 'set:shadowBlur');
  const okAll = names.includes('set:shadowColor') && names.includes('set:shadowOffsetY') &&
    blur && Math.abs(blur[1] - 12 * 0.9 * 2) < 1e-6 &&
    names.includes('save') && names.includes('restore');
  okAll ? ok(`33g elev=12 设 shadow（blur=${blur[1]}）+ save/restore`)
        : bad(`33g elev=12 没设全 shadow：${JSON.stringify(calls).slice(0, 240)}`);
}

// 33h canvas 侧负例（成对控制变量）：`elev` 没写 / `0` 时**一次** shadow 属性都不许设
//     没有这条，33g 会被「无条件设 shadow」蒙过去——那时所有 Card 都有阴影，
//     而「elevation: 0 = 贴平」这个语义就没了。
{
  const bad4 = [];
  for (const e of [-1, 0]) {
    const calls = [];
    const fakeWin = {};
    new Function('window', readFileSync(join(root, 'assets/render', 'lumen_canvas.js'), 'utf8'))(fakeWin);
    const ctx = new Proxy({ canvas: { width: 720, height: 640 } }, {
      get(t, k) { return (k in t) ? t[k] : (...a) => { calls.push([String(k), ...a]); }; },
      set(t, k, v) { t[k] = v; calls.push(['set:' + String(k), v]); return true; },
    });
    fakeWin.LumenCanvas.drawBox(ctx, {
      id: 'c', kind: 'Card', parent: 'root', x: 20, y: 20, w: 200, h: 100, depth: 1,
      vis: true, clip: '', sel: false, radius: -1, elev: e,
    });
    if (calls.some((c) => c[0].startsWith('set:shadow'))) bad4.push(e);
  }
  bad4.length === 0 ? ok('33h elev≤0 不设任何 shadow')
                    : bad(`33h elev=${bad4.join(',')} 仍设了 shadow`);
}

// 33i canvas 侧：`radius` 真的进了绘制——`24` 时 `arcTo` 半径 48、不写时 24（12*S）
//     只判「弧度半径」不判像素：这是几何、两端同值，可以判等（E95 只约束机理不同的那部分）。
{
  const pull = (r) => {
    const calls = [];
    const fakeWin = {};
    new Function('window', readFileSync(join(root, 'assets/render', 'lumen_canvas.js'), 'utf8'))(fakeWin);
    const ctx = new Proxy({ canvas: { width: 720, height: 640 } }, {
      get(t, k) { return (k in t) ? t[k] : (...a) => { calls.push([String(k), ...a]); }; },
      set(t, k, v) { t[k] = v; return true; },
    });
    fakeWin.LumenCanvas.drawBox(ctx, {
      id: 'c', kind: 'Card', parent: 'root', x: 0, y: 0, w: 200, h: 100, depth: 1,
      vis: true, clip: '', sel: false, radius: r, elev: -1,
    });
    const arc = calls.filter((c) => c[0] === 'arcTo');
    return arc.length ? arc[0][arc[0].length - 1] : null;
  };
  const r24 = pull(24), rDef = pull(-1);
  r24 === 48 && rDef === 24
    ? ok(`33i Card.radius 进绘制（24→${r24}、没写→${rDef}）`)
    : bad(`33i Card.radius 没进绘制：24→${r24}、没写→${rDef}`);
}

// 33j 变异的对偶：盒里 `elev` 是却在 0..24 之外的越界值到不了绘制层（闸门挡），
//     但布局核**直喂 Node** 时也不许崩（kind 守卫独立成立，同 A123 的口径）。
{
  const lay = JSON.parse(lumen_render(yScreen(', elevation: 24'))).boxes.find((b) => b.id === 'c');
  let threw = false;
  try {
    const fakeWin = {};
    new Function('window', readFileSync(join(root, 'assets/render', 'lumen_canvas.js'), 'utf8'))(fakeWin);
    const ctx = new Proxy({ canvas: { width: 720, height: 640 } }, {
      get(t, k) { return (k in t) ? t[k] : () => {}; }, set() { return true; },
    });
    const wild = Object.assign({}, lay, { elev: 999 });
    fakeWin.LumenCanvas.drawBox(ctx, wild);
    fakeWin.LumenCanvas.drawBox(ctx, Object.assign({}, lay, { elev: -7, radius: -3 }));
  } catch (e) { threw = true; }
  threw ? bad('33j 越界 elev 让绘制层抛异常')
        : ok('33j 越界 elev 不进绘制层崩塌（999/-7 都画得出）');
}
