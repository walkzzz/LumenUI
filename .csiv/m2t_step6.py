# -*- coding: utf-8 -*-
"""M2-T：check_api 追加第 28 段（28a–28j），插在 RESULT OK 之前。"""
import io

P = "tools/check_api.mjs"
SEG = r'''
// ===== 第 28 段：M2-T `Image.fit` / `Image.radius`（API 1.22.0）=====
// 同一条老病（第七例）：两个字段从 M0 起就在 schema 里、`lumen_check` 一律放行，
// 但盒表与两侧绘制都当它们不存在。下面十条把「盒里有 → 值对 → 哨兵对 → 只有 Image 吃 →
// 两侧都画 → 不改几何 → 契约同步」一节节钉住。
// `radius` 的哨兵是本段唯一的新判据（E89）：`0` 是合法的「直角」，所以哨兵只能用 `-1`。

const s28Src = (extra) => [
  'Column { id: "root", spacing: 8, padding: 12 }',
  'Image { id: "i", parent_id: "root", src: "a.png", width: Px(200), height: Px(120)' + extra + ' }',
];
const s28Obj = (extra) => {
  const d = JSON.parse(lumen_render(s28Src(extra).join('\n')));
  return d.boxes.find((b) => b.id === 'i');
};
const s28Diff = (a, b) => {
  const A = s28Obj(a), B = s28Obj(b);
  return Object.keys(A).filter((k) => JSON.stringify(A[k]) !== JSON.stringify(B[k])).sort();
};

// 28a 控制变量：加 fit + radius，差异键恰好 [fit,radius]。
{
  const d = s28Diff('', ', fit: Contain, radius: 16');
  d.join(',') === 'fit,radius'
    ? ok(`28a 差异键恰好 [${d.join(',')}]`)
    : bad(`28a 差异键不对：[${d.join(',')}]`);
}

// 28b 声明枚举在库侧规范化：Cover/Contain/Fill → 小写；盒里不许出现声明名。
{
  const a = s28Obj(', fit: Cover').fit;
  const b = s28Obj(', fit: Contain').fit;
  const c = s28Obj(', fit: Fill').fit;
  const js = lumen_render(s28Src(', fit: Contain').join('\n'));
  a === 'cover' && b === 'contain' && c === 'fill' && !/Contain|Cover|Fill/.test(js)
    ? ok(`28b 规范化：${a}/${b}/${c}，盒里无声明名`)
    : bad(`28b 规范化不对：${JSON.stringify([a, b, c])}`);
}

// 28c radius 原样进盒（0..128 都保留；钳位是绘制层的事）。
{
  const z = s28Obj(', radius: 0').radius;
  const m = s28Obj(', radius: 16').radius;
  const h = s28Obj(', radius: 128').radius;
  z === 0 && m === 16 && h === 128
    ? ok('28c radius 原样：0/16/128')
    : bad(`28c radius 不对：${JSON.stringify([z, m, h])}`);
}

// 28d 哨兵（E89）：没写 → fit="" / radius=-1；写 0 → 0。三者必须互不相同。
{
  const none = s28Obj('');
  const zero = s28Obj(', radius: 0');
  const cont = s28Obj(', fit: Contain');
  none.fit === '' && none.radius === -1 && zero.radius === 0 && cont.fit === 'contain'
    ? ok(`28d 哨兵：没写=${JSON.stringify([none.fit, none.radius])} 写0=${zero.radius}`)
    : bad(`28d 哨兵不对：${JSON.stringify([none.fit, none.radius, zero.radius])}`);
}

// 28e 「没写」与「写 cover」盒里可区分（缺省表现虽同为铺满，声明事实不同）。
{
  const none = s28Obj('');
  const cover = s28Obj(', fit: Cover');
  none.fit === '' && cover.fit === 'cover'
    ? ok('28e 没写 ≠ 写 cover（都铺满，但盒里可辨）')
    : bad(`28e 不可辨：${JSON.stringify([none.fit, cover.fit])}`);
}

// 28f 非 Image 盒恒哨兵：11 屏语料里所有非 Image 盒的 fit/radius 必须是 ""/-1。
//     这条替代了 wbtest 里的 A93——`ListTile` 上写 fit 在**解析层**就被拒，造不出那种声明；
//     拿真实语料断言反而更宽（每个组件都覆盖到）。
{
  const bads = [];
  let seen = 0;
  for (const c of corpus) {
    for (const b of JSON.parse(lumen_render(c.source)).boxes) {
      seen += 1;
      if (b.kind !== 'Image' && (b.fit !== '' || b.radius !== -1)) bads.push(`${c.name}/${b.id}`);
    }
  }
  bads.length === 0
    ? ok(`28f 非 Image 恒哨兵（${seen} 盒全查）`)
    : bad(`28f 有非 Image 盒带 fit/radius：${bads.slice(0, 4).join(',')}`);
}

// 28g 两个字段都不改几何：只影响绘制（同 27j 的口径）。
{
  const geo = (o) => JSON.stringify([o.x, o.y, o.w, o.h]);
  const base = s28Obj('');
  const all = ['', ', fit: Cover', ', fit: Contain', ', fit: Fill', ', radius: 0',
    ', radius: 128', ', fit: Contain, radius: 16'].every((e) => geo(s28Obj(e)) === geo(base));
  all ? ok(`28g fit/radius 不改几何：${geo(base)} 恒定`)
      : bad('28g 改了布局');
}

// 28h 盒 JSON 键序 src→fit→radius→size（同组件字段相邻，契约模板同序）。
{
  const js = lumen_render(s28Src(', fit: Contain, radius: 16').join('\n'));
  js.includes('"src":"a.png","fit":"contain","radius":16,"size":')
    ? ok('28h 键序 src→fit→radius→size')
    : bad('28h 键序不对：' + js.slice(js.indexOf('"src"'), js.indexOf('"src"') + 80));
}

// 28i 两侧都读，且 canvas 的 fit/radius 真的用上了（E88：这道门确实读源码）。
//     `wtPass` 那条教训的复用：只断言「源码出现过 b.fit」不够，要断言分支真的按它走。
{
  const strip = (s) => s.replace(/\/\/[^\n]*/g, '').replace(/#[^\n]*/g, '');
  const js = strip(readFileSync(join(root, 'assets', 'render', 'lumen_canvas.js'), 'utf8'));
  const py = strip(readFileSync(join(root, 'tools', 'paint_layout.py'), 'utf8'));
  const ii = js.indexOf("case 'Image'");
  const ibody = ii < 0 ? '' : js.slice(ii, js.indexOf('return;', ii));
  const jsOk = /b\.fit/.test(ibody) && /b\.radius/.test(ibody) && /'contain'/.test(ibody);
  const pyOk = /b\.get\("fit"\)/.test(py) && /b\.get\("radius"\)/.test(py) && /"contain"/.test(py);
  const namedFree = !/'Cover'/.test(py) && !/"Cover"/.test(py) && !/'Contain'/.test(py) && !/"Contain"/.test(py)
    && !/'Cover'/.test(js) && !/'Contain'/.test(js);
  jsOk && pyOk && namedFree
    ? ok('28i 两侧都读 fit/radius，且都不持有声明名（E87 同精神）')
    : bad(`28i 不齐：canvas=${jsOk} pillow=${pyOk} namedFree=${namedFree}`);
}

// 28j 契约同步：版本、boxes 模板、dispatchRules 条数与新规则都要在。
{
  const vOk = contract.apiVersion === '1.22.0';
  const tOk = /src,fit,radius,size/.test(contract.renderShape.boxes);
  const rOk = contract.dispatchRules.length === 37
    && contract.dispatchRules.some((r) => r.includes('`fit`') && r.includes('`-1`'));
  vOk && tOk && rOk
    ? ok(`28j 契约同步：${contract.apiVersion} / 模板含 fit,radius / 规则 ${contract.dispatchRules.length} 条`)
    : bad(`28j 契约不同步：v=${vOk} 模板=${tOk} 规则=${rOk}`);
}

'''

s = io.open(P, encoding="utf-8").read()
if "第 28 段" in s:
    print("已有第 28 段，跳过")
else:
    anchor = "console.log(fail === 0 ? 'RESULT OK'"
    assert s.count(anchor) == 1
    s = s.replace(anchor, SEG + anchor)
    io.open(P, "w", encoding="utf-8", newline="\n").write(s)
    print("已插入第 28 段")
