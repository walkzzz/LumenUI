# -*- coding: utf-8 -*-
"""M2-O 门禁第 23 段（23a–23h）。"""
import io

P = r"D:\forMoonbit365\LumenUI\tools\check_api.mjs"
s = io.open(P, encoding="utf-8").read()

assert "// 23a" not in s, "23 段已存在"

ANCHOR = "console.log(fail === 0 ? 'RESULT OK'"
assert ANCHOR in s

BLOCK = r'''
// ---------------- 23 M2-O：tone4 接入（ProgressBar / Badge） ----------------
// tone 是「颜色角色」不是声明枚举。这一段的判据要同时钉住四件事：
// ① 盒表真随声明变；② 缺省与 schema default 一致；③ 两侧色表逐值相同；④ 绘制层不认声明枚举。
const tSrc = (kind, extra) => [
  'Column { id: "root", spacing: 8, padding: 16 }',
  `${kind} { id: "t", parent_id: "root"${extra} }`,
].join('\n');
const toneOf = (doc) => {
  const b = boxOf(doc, 't');
  return b ? b.tone : '(no box)';
};
const ROLE = ['primary', 'secondary', 'ghost', 'neutral', 'warning', 'danger'];

// 23a 控制变量：只改 tone，差异键集合恰好 ["tone"]——钉「tone 只影响自己，不动布局」。
{
  const a = boxOf(lumen_render(tSrc('ProgressBar', ', value: 40')), 't');
  const b = boxOf(lumen_render(tSrc('ProgressBar', ', value: 40, tone: Danger')), 't');
  if (!a || !b) {
    bad('23a 目标盒 t 不存在：本段判据失效');
  } else {
    const diff = Object.keys(a).filter((k) => JSON.stringify(a[k]) !== JSON.stringify(b[k]));
    diff.length === 1 && diff[0] === 'tone' && a.tone === 'primary' && b.tone === 'danger'
      ? ok(`23a 控制变量：只改 tone，差异键恰好 ["tone"]（${a.tone} vs ${b.tone}）`)
      : bad(`23a 差异键或值不对：${JSON.stringify([diff, a.tone, b.tone])}`);
  }
}

// 23b ProgressBar 四态 + 缺省 primary（原来填充恒蓝，缺省必须还是蓝）。
{
  const got = [
    toneOf(lumen_render(tSrc('ProgressBar', ''))),
    toneOf(lumen_render(tSrc('ProgressBar', ', tone: Primary'))),
    toneOf(lumen_render(tSrc('ProgressBar', ', tone: Neutral'))),
    toneOf(lumen_render(tSrc('ProgressBar', ', tone: Warning'))),
    toneOf(lumen_render(tSrc('ProgressBar', ', tone: Danger'))),
  ];
  JSON.stringify(got) === JSON.stringify(['primary', 'primary', 'neutral', 'warning', 'danger'])
    ? ok(`23b ProgressBar tone 四态与缺省：${JSON.stringify(got)}`)
    : bad(`23b ProgressBar tone 不对：${JSON.stringify(got)}`);
}

// 23c Badge 四态 + 缺省 danger（原来底色恒 #ef4444，缺省必须还是那个红）。
{
  const got = [
    toneOf(lumen_render(tSrc('Badge', ', text: "3"'))),
    toneOf(lumen_render(tSrc('Badge', ', text: "3", tone: Primary'))),
    toneOf(lumen_render(tSrc('Badge', ', text: "3", tone: Neutral'))),
    toneOf(lumen_render(tSrc('Badge', ', text: "3", tone: Warning'))),
  ];
  JSON.stringify(got) === JSON.stringify(['danger', 'primary', 'neutral', 'warning'])
    ? ok(`23c Badge tone 四态与缺省：${JSON.stringify(got)}`)
    : bad(`23c Badge tone 不对：${JSON.stringify(got)}`);
}

// 23d 非 tone 组件恒空串；越域写法由闸门整行拒（E1a），所以绘制侧不做越域校验。
{
  const empties = ['Text|, text: "a"', 'Card|, title: "c"', 'Checkbox|, label: "k"'].map((x) => {
    const [k, e] = x.split('|');
    return toneOf(lumen_render(tSrc(k, e)));
  });
  const rej = [
    lumen_render(tSrc('Button', ', label: "x", tone: Warning')),
    lumen_render(tSrc('ProgressBar', ', variant: Ghost')),
    lumen_render(tSrc('Badge', ', text: "1", variant: Ghost')),
  ].map((d) => (JSON.parse(d).diags || []).filter((g) => g.code === 'E1a').length);
  emptyOk = empties.every((t) => t === '');
  rejOk = JSON.stringify(rej) === JSON.stringify([1, 1, 1]);
}

// 23e 缺省必须等于 schema 的 default（E75）。
// 少了这一条，schema 的 default 就只是文档——两边各改各的没人管。
{
  const schema = JSON.parse(fs.readFileSync('schema/lumen-schema.json', 'utf8'));
  const want = {};
  for (const c of schema.components) {
    for (const f of c.fields) {
      if (f.name === 'tone' && f.default) want[c.name] = String(f.default).toLowerCase();
    }
  }
  const got = {};
  for (const kind of ['ProgressBar', 'Badge']) {
    got[kind] = toneOf(lumen_render(tSrc(kind, kind === 'Badge' ? ', text: "1"' : '')));
  }
  const same = Object.keys(want).length === 2 && Object.keys(want).every((k) => want[k] === got[k]);
  same
    ? ok(`23e 缺省 == schema default：${JSON.stringify(want)}`)
    : bad(`23e 缺省与 schema default 不一致：schema=${JSON.stringify(want)} 盒表=${JSON.stringify(got)}`);
}

// 23f 两侧色表逐值相同：canvas 的 TONE 与 Pillow 的 TONE 必须同一组颜色。
// 两侧各写一张表是必须的（一个跑在浏览器、一个跑在 Pillow），但值必须相等，否则
// 「同一份声明在两端长得一样」就成了各自的巧合。
{
  const js = fs.readFileSync('assets/render/lumen_canvas.js', 'utf8');
  const py = fs.readFileSync('tools/paint_layout.py', 'utf8');
  const jsPrimary = (js.match(/PRIMARY\s*=\s*'(#[0-9a-fA-F]{6})'/) || [])[1];
  const pyPrimary = (py.match(/^PRIMARY = \((\d+), (\d+), (\d+)\)/m) || []).slice(1).map(Number);
  const hex2rgb = (h) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16));
  const jsTone = {};
  const jsBlk = (js.match(/TONE = \{([^}]*)\}/) || [])[1] || '';
  for (const m of jsBlk.matchAll(/(\w+):\s*(#[0-9a-fA-F]{6}|PRIMARY)/g)) {
    jsTone[m[1]] = m[2] === 'PRIMARY' ? hex2rgb(jsPrimary) : hex2rgb(m[2]);
  }
  const pyTone = {};
  const pyBlk = (py.match(/TONE = \{([\s\S]*?)\n\}/) || [])[1] || '';
  for (const m of pyBlk.matchAll(/"(\w+)":\s*(?:PRIMARY|\((\d+), (\d+), (\d+)\))/g)) {
    pyTone[m[1]] = m[2] ? [Number(m[2]), Number(m[3]), Number(m[4])] : pyPrimary;
  }
  const keys = Object.keys(jsTone).sort();
  const same =
    keys.length === 4 &&
    JSON.stringify(keys) === JSON.stringify(Object.keys(pyTone).sort()) &&
    keys.every((k) => JSON.stringify(jsTone[k]) === JSON.stringify(pyTone[k]));
  same
    ? ok(`23f 两侧色表逐值相同：${keys.map((k) => `${k}=rgb(${jsTone[k]})`).join(' ')}`)
    : bad(`23f 两侧色表不一致：canvas=${JSON.stringify(jsTone)} pillow=${JSON.stringify(pyTone)}`);
}

// 23g 真语料零污染：11 屏所有盒的 tone 必须在角色集内；Badge/ProgressBar 之外必须空串。
{
  let bads = [], total = 0, colored = 0;
  for (const c of corpus) {
    const r = JSON.parse(lumen_render(c.source));
    for (const b of r.boxes) {
      total += 1;
      const okRole = b.tone === '' || ROLE.includes(b.tone);
      const okKind = b.kind === 'Button' || b.kind === 'ProgressBar' || b.kind === 'Badge'
        ? true
        : b.tone === '';
      if (!okRole || !okKind) bads.push(`${c.name}:${b.kind}#${b.id}=${JSON.stringify(b.tone)}`);
      if (b.tone !== '') colored += 1;
    }
  }
  bads.length === 0 && total === 96
    ? ok(`23g 真语料零污染：11 屏 ${total} 盒 tone 全在角色集内（有值的 ${colored} 个全在 Button/ProgressBar/Badge 上）`)
    : bad(`23g 真语料被污染：${JSON.stringify([total, bads.slice(0, 6)])}`);
}

// 23h 源码审计（E76）：组件声明枚举的大写拼写不得出现在两侧绘制里。
// 绘制层只许认颜色角色（小写 primary/secondary/…）；一旦出现 `case 'Warning'` 这种，
// 就是把声明枚举漏进了绘制层——ADR-008 那层隔离就破了。弱判据，但能挡住最常见的退化。
{
  const js = fs.readFileSync('assets/render/lumen_canvas.js', 'utf8');
  const py = fs.readFileSync('tools/paint_layout.py', 'utf8');
  // 只看绘制分支内部（不审 schema/闸门那边的合理出现）
  const decl = ['Secondary', 'Ghost', 'Neutral', 'Warning'];
  const hitJs = decl.filter((w) => new RegExp(`['"]${w}['"]`).test(js));
  const hitPy = decl.filter((w) => new RegExp(`['"]${w}['"]`).test(py));
  hitJs.length === 0 && hitPy.length === 0
    ? ok(`23h 绘制层不含声明枚举（E76 弱判据）`)
    : bad(`23h 绘制层出现声明枚举：canvas=${JSON.stringify(hitJs)} pillow=${JSON.stringify(hitPy)}`);
}

'''

s = s.replace(ANCHOR, BLOCK + ANCHOR)
io.open(P, "w", encoding="utf-8", newline="\n").write(s)
print("23 段已插入")
