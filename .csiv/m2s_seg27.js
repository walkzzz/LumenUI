// ===== 第 27 段：M2-S `Text.weight` / `Text.color`（API 1.21.0）=====
// 这一族的老病是「闸门认、链路不认」：`weight`/`color` 从 M0 起就在 schema 里、
// `lumen_check` 一律放行，但盒表与两侧绘制都当它们不存在。下面十条把
// 「盒里有 → 值对 → 只有 Text 吃 → 两侧都画 → 契约同步」这条链一节节钉住。

const tSrc = (extra) => [
  'Column { id: "root", spacing: 8, padding: 16 }',
  'Text { id: "t", parent_id: "root", text: "文字", size: 16' + extra + ' }',
];
const tObj = (extra) => {
  const d = JSON.parse(lumen_render(tSrc(extra).join('\n')));
  return d.boxes.find((b) => b.id === 't');
};
// 两个声明的盒之间「哪些键的值不同」——控制变量法：差异键集合必须**恰好**等于目标字段。
const tDiff = (a, b) => {
  const A = tObj(a), B = tObj(b);
  return Object.keys(A).filter((k) => JSON.stringify(A[k]) !== JSON.stringify(B[k])).sort();
};

// 27a 控制变量：加 weight + color，差异键恰好 [ink, wt]，其余一概不动。
//     多出一个键就说明「补字段」顺手改了别的东西（M2-R 的 26a 同一条纪律）。
{
  const d = tDiff('', ', weight: 700, color: Rgb(214, 48, 49)');
  d.join(',') === 'ink,wt'
    ? ok(`27a 差异键恰好 [${d.join(',')}]`)
    : bad(`27a 差异键不对：[${d.join(',')}]`);
}

// 27b 值原样进盒：wt 是 700，ink 是 #d63031（不是声明原文，也不是空串）。
{
  const b = tObj(', weight: 700, color: Rgb(214, 48, 49)');
  b && b.wt === 700 && b.ink === '#d63031'
    ? ok(`27b 原样进盒：wt=${b.wt} ink=${b.ink}`)
    : bad(`27b 进盒内容不对：${JSON.stringify(b && [b.wt, b.ink])}`);
}

// 27c named 在库侧解析（E87）：盒里只出现 #rrggbb，声明名一个都不许留。
{
  const a = tObj(', color: Named("error")');
  const b = tObj(', color: Named("on_surface_variant")');
  const okAll = a.ink === '#dc2626' && b.ink === '#6b7280';
  const clean = !JSON.stringify(a).includes('error') && !JSON.stringify(b).includes('Named');
  okAll && clean
    ? ok(`27c named 解析：error→${a.ink} on_surface_variant→${b.ink}，盒里无声明名`)
    : bad(`27c named 解析不对：${a.ink}/${b.ink} clean=${clean}`);
}

// 27d 解不出来就空串（不猜）：未知 named、非 #rrggbb 的引号色值，一律回落缺省墨色。
//     这条防的是「实现里给个兜底颜色」——那会让「写了但写错」看起来像是生效了。
{
  const a = tObj(', color: Named("nope")');
  const b = tObj(', color: "red"');
  a.ink === '' && b.ink === ''
    ? ok('27d 未知色回落空串')
    : bad(`27d 未知色没回落：${JSON.stringify([a.ink, b.ink])}`);
}

// 27e Rgb/Rgba 通道：顺序 r,g,b；单通道要补前导零（48 → "30"）；Rgba 取前三通道。
{
  const a = tObj(', color: Rgb(214, 48, 49)');
  const b = tObj(', color: Rgba(214, 48, 49, 0.5)');
  const c = tObj(', color: Rgb(255, 255, 255)');
  a.ink === '#d63031' && b.ink === '#d63031' && c.ink === '#ffffff'
    ? ok('27e Rgb/Rgba 通道与补零')
    : bad(`27e 通道不对：${JSON.stringify([a.ink, b.ink, c.ink])}`);
}

// 27f 哨兵（E86）：没写就是 0 / 空串，**不是** 400 / 缺省色。
//     若缺省填 400，全部既有盒都会多一个 wt:400，「补字段」就动了 96 盒。
{
  const b = tObj('');
  b.wt === 0 && b.ink === ''
    ? ok('27f 没写就是哨兵 wt=0 ink=""')
    : bad(`27f 哨兵不对：${JSON.stringify([b.wt, b.ink])}`);
}

// 27g 盒 JSON 键序：size → wt → ink（三者都是「这行字长什么样」，相邻）。
{
  const js = lumen_render(tSrc(', weight: 700, color: Rgb(214, 48, 49)').join('\n'));
  js.includes('"size":16,"wt":700,"ink":"#d63031","sel":')
    ? ok('27g 盒 JSON 键序 size→wt→ink')
    : bad(`27g 键序不对：${js.slice(js.indexOf('"size"'), js.indexOf('"size"') + 80)}`);
}

// 27h 契约同步：模板含 wt/ink、版本与 runtime 一致、有对应规则。
//     只查 runtime 是同义反复（它返回的就是那个常量），必须三来源。
{
  const tmpl = contract.renderShape.boxes;
  const hasFields = /size,wt,ink,sel/.test(tmpl);
  const vOk = contract.apiVersion === lumen_version();
  const ruleOk = contract.dispatchRules.some((r) => r.includes('`wt`'));
  hasFields && vOk && ruleOk
    ? ok(`27h 契约同步：模板含 size,wt,ink、apiVersion=${contract.apiVersion}、规则 ${contract.dispatchRules.length} 条`)
    : bad(`27h 契约不同步：fields=${hasFields} ver=${contract.apiVersion}/${lumen_version()} rule=${ruleOk}`);
}

// 27i 两侧绘制都读 wt/ink（E84 第三处），且两侧都不许出现声明名（E87）。
//     先剥注释：本段注释里就写着 `b.wt`/`b.ink`，不剥会被自己的注释骗到（24j 同型）。
{
  const strip = (s) => s.replace(/\/\/[^\n]*/g, '').replace(/#[^\n]*/g, '');
  const js = strip(readFileSync(join(root, 'assets', 'render', 'lumen_canvas.js'), 'utf8'));
  const py = strip(readFileSync(join(root, 'tools', 'paint_layout.py'), 'utf8'));
  const jsOk = /b\.wt/.test(js) && /b\.ink/.test(js);
  const pyOk = /b\.get\("wt"\)/.test(py) && /b\.get\("ink"\)/.test(py);
  const namedFree = !/'on_surface_variant'/.test(js) && !/'on_surface_variant'/.test(py)
    && !/"on_surface_variant"/.test(js) && !/"on_surface_variant"/.test(py);
  jsOk && pyOk && namedFree
    ? ok('27i 两侧都读 wt/ink，且两侧都不持有 named 名（E87）')
    : bad(`27i 不齐：canvas=${jsOk} pillow=${pyOk} namedFree=${namedFree}`);
}

// 27j 颜色与字重都不改几何：只影响绘制（同 26h 的口径）。
{
  const a = tObj(', weight: 700, color: Rgb(1, 2, 3)');
  const b = tObj('');
  const geo = (o) => JSON.stringify([o.x, o.y, o.w, o.h]);
  geo(a) === geo(b) && (a.wt !== b.wt || a.ink !== b.ink)
    ? ok(`27j 色/重不改几何：${geo(a)} 相同`)
    : bad(`27j 改了布局：${geo(a)} vs ${geo(b)}`);
}

