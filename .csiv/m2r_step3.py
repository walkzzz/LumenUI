# -*- coding: utf-8 -*-
"""M2-R step3：check_api 加第 26 段（26a-26j）。"""
import io, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
p = os.path.join(ROOT, "tools", "check_api.mjs")
s = io.open(p, encoding="utf-8").read()

anchor = "console.log(fail === 0 ? 'RESULT OK' : `RESULT FAIL errors=${fail}`);"
assert s.count(anchor) == 1

block = r"""// ---------------- 26 M2-R：ListTile 两行 + 尾随（sub / tr） ----------------
// 起点是审计（`.csiv/exp_m2r_audit.mjs`）：24 条「声明收了、全链没人读」里包含
// `ListTile.subtitle` / `ListTile.trailing`，语料里 15 处声明全被丢弃（02 屏三个价格、
// 04 屏四个 `>`、05 屏 `¥189`、08 屏 `>`）。本段把「同一行的次级文字」这条链拉通：
// 高度由布局核定（E85）、盒表带 `sub`/`tr`、两侧绘制都必须跟随（E84）。
const lSrc = (extra) => [
  'Column { id: "root", spacing: 8, padding: 16 }',
  `ListTile { id: "t", parent_id: "root"${extra} }`,
];
const lRender = (extra) => lumen_render(lSrc(extra).join('\n'));
const lBox = (extra) => boxOf(lRender(extra), 't');

// 26a 控制变量：只加一行副行，差异键集合恰好 ["h","sub"]（不是「顺带改了宽度/位置」）。
{
  const a = lBox(', title: "主行"');
  const b = lBox(', title: "主行", subtitle: "副行"');
  if (!a || !b) {
    bad('26a 目标盒 t 不存在：本段判据失效');
  } else {
    const diff = Object.keys({ ...a, ...b }).filter(
      (k) => JSON.stringify(a[k]) !== JSON.stringify(b[k]),
    );
    JSON.stringify(diff) === JSON.stringify(['h', 'sub']) && a.h === 48 && b.h === 64
      ? ok(`26a 控制变量：加副行的差异键恰好 ["h","sub"]（48→64）`)
      : bad(`26a 差异键不对：${JSON.stringify(diff)}（h ${a.h}/${b.h}）`);
  }
}

// 26b 两个字段原样进盒：不截断、不改写、空格保留。
{
  const b = lBox(', title: "主行", subtitle: "¥ 189 元", trailing: "库存 12"');
  b && b.sub === '¥ 189 元' && b.tr === '库存 12'
    ? ok(`26b sub/tr 原样进盒："${b.sub}" / "${b.tr}"`)
    : bad(`26b 进盒内容被改写：${JSON.stringify(b && [b.sub, b.tr])}`);
}

// 26c 高度只由「有没有副行」决定：64 / 48；空串等于没有（不写 ≡ 写空串）。
{
  const rows = [
    lBox(', title: "主行", subtitle: "副行"').h,
    lBox(', title: "主行"').h,
    lBox(', title: "主行", subtitle: ""').h,
  ];
  JSON.stringify(rows) === JSON.stringify([64, 48, 48])
    ? ok(`26c 高度 64/48/48（有副行 / 没写 / 空串）`)
    : bad(`26c 高度不对：${JSON.stringify(rows)}`);
}

// 26d 不写 ≡ 写空串：逐字节同盒（盒表是绘制的唯一输入，逐字节同就等于像素同）。
{
  const a = lBox(', title: "主行"');
  const b = lBox(', title: "主行", subtitle: "", trailing: ""');
  a && b && JSON.stringify(a) === JSON.stringify(b)
    ? ok('26d 不写 ≡ 写空串：逐字节同盒')
    : bad(`26d 空串与不写不同盒：${JSON.stringify([a, b])}`);
}

// 26e 盒 JSON 键序 label → sub → tr → src（三者相邻：都是「这个盒要显示的字」）。
{
  const js = lRender(', title: "主", subtitle: "副", trailing: "尾"');
  const want = '"label":"主","sub":"副","tr":"尾","src":';
  js.includes(want)
    ? ok('26e 盒 JSON 键序 label→sub→tr→src')
    : bad(`26e 键序不对：${js.slice(js.indexOf('"label"'), js.indexOf('"label"') + 90)}`);
}

// 26f 契约与实现同步：契约 boxes 模板里必须出现 sub/tr，且 apiVersion 与 runtime 一致。
//     只查 runtime 是同义反复；查模板文本才能抓「加了字段忘了写契约」。
{
  const tmpl = contract.renderShape.boxes;
  const hasFields = /\{id,kind,parent,x,y,w,h,depth,label,sub,tr,src/.test(tmpl);
  const vOk = contract.apiVersion === lumen_version();
  const ruleOk = contract.dispatchRules.some((r) => r.includes('`sub`') || r.includes('`ListTile`'));
  hasFields && vOk && ruleOk
    ? ok(`26f 契约同步：boxes 模板含 sub/tr、apiVersion=${contract.apiVersion} 与 runtime 一致、有对应规则`)
    : bad(`26f 契约不同步：fields=${hasFields} ver=${contract.apiVersion}/${lumen_version()} rule=${ruleOk}`);
}

// 26g 非 ListTile 恒空串：Button 即使写了 subtitle 也拿不到内容（不假装有副行）。
{
  const js = JSON.parse(
    lumen_render(
      [
        'Column { id: "root", spacing: 8, padding: 16 }',
        'Button { id: "b", parent_id: "root", label: "x" }',
      ].join('\n'),
    ),
  );
  const b = boxOf(js, 'b');
  b && b.sub === '' && b.tr === ''
    ? ok('26g 非 ListTile 恒空串')
    : bad(`26g 非 ListTile 带出了内容：${JSON.stringify(b && [b.sub, b.tr])}`);
}

// 26h 尾随不改几何：加不加 trailing，x/y/w/h 全同（尾随只影响绘制）。
{
  const a = lBox(', title: "主行", trailing: "¥ 189"');
  const b = lBox(', title: "主行"');
  const geo = (o) => JSON.stringify([o.x, o.y, o.w, o.h]);
  a && b && geo(a) === geo(b) && a.tr !== b.tr
    ? ok(`26h 尾随不改几何：${geo(a)} 相同，tr 不同`)
    : bad(`26h 尾随改了布局：${geo(a)} vs ${geo(b)}`);
}

// 26i canvas 侧必须真读盒里的 `sub`/`tr`（E84 的第三处：源码审计，弱判据）。
//     两侧各画一遍，少一侧就会「Pillow 有、浏览器没有」，而两边各自的用例都绿。
//     先剥注释：本段的注释里就写着 `b.sub`/`b.tr`，不剥会被自己的注释骗到（24j 同型教训）。
{
  const js = readFileSync(join(root, 'assets', 'render', 'lumen_canvas.js'), 'utf8');
  const i = js.indexOf("case 'ListTile'");
  const raw = i < 0 ? '' : js.slice(i, js.indexOf('return;', i));
  const body = raw.replace(/\/\/[^\n]*/g, '');
  const subOk = /b\.sub/.test(body);
  const trOk = /b\.tr/.test(body);
  const py = readFileSync(join(root, 'tools', 'paint_layout.py'), 'utf8');
  const pyOk = /b\.get\("sub"\)/.test(py) && /b\.get\("tr"\)/.test(py);
  subOk && trOk && pyOk
    ? ok('26i 两侧绘制都读 sub/tr（canvas 源码 + Pillow 源码）')
    : bad(`26i 有一侧没读：canvas.sub=${subOk} canvas.tr=${trOk} pillow=${pyOk}`);
}

// 26j 命中测试用新高度（E85）：同一个点 (20, y+64-6)，有副行时命中该 tile，没副行时落到祖先。
//     只断言 `h == 64` 的话，绘制层自己加压也能过——必须用命中证明「布局核真的改了占位」。
{
  const h1 = JSON.parse(lumen_hittest(lSrc(', title: "主行", subtitle: "副行"').join('\n'), 20, 74));
  const h2 = JSON.parse(lumen_hittest(lSrc(', title: "主行"').join('\n'), 20, 74));
  h1 && h2 && h1.id === 't' && h2.id !== 't'
    ? ok(`26j 命中用新高度：y=74 有副行命中 ${h1.id}、无副行命中 ${h2.id}`)
    : bad(`26j 命中没用新高度：${h1 && h1.id} vs ${h2 && h2.id}`);
}

"""

s = s.replace(anchor, block + anchor)
io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("inserted 26 block")
