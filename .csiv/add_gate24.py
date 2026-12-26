# -*- coding: utf-8 -*-
"""M2-P 第 4 步：check_api 加第 24 段（10 条），并更新 22f 的盒尾/版本断言。"""
import io

p = r"D:\forMoonbit365\LumenUI\tools\check_api.mjs"
s = io.open(p, encoding="utf-8").read()

# ---------- 22f：盒尾多了 frac，版本升 1.18.0 ----------
OLD_22F = """// 22f 字段序：`prog` 必须是盒的最后一个字段（紧跟 on），且版本与契约一致。
{
  const doc = lumen_render(pSrc(50, 100));
  const tailOk = /"on":(true|false),"prog":\\d+\\}/.test(doc);
  const vOk = JSON.parse(doc).version === '1.17.0';
  tailOk && vOk
    ? ok(`22f 字段序与版本：prog 在 on 之后且是末字段；version=1.17.0`)
    : bad(`22f 字段序或版本不对：${JSON.stringify([tailOk, vOk])}`);
}"""
NEW_22F = """// 22f 字段序：`prog` 紧跟 `on`（M2-P 起 `frac` 接在 `prog` 之后，见 24f），且版本与契约一致。
{
  const doc = lumen_render(pSrc(50, 100));
  const tailOk = /"on":(true|false),"prog":\\d+,"frac":\\d+\\}/.test(doc);
  const vOk = JSON.parse(doc).version === '1.18.0';
  tailOk && vOk
    ? ok(`22f 字段序与版本：prog 在 on 之后、frac 在 prog 之后收尾；version=1.18.0`)
    : bad(`22f 字段序或版本不对：${JSON.stringify([tailOk, vOk])}`);
}"""
assert OLD_22F in s, "22f 锚点未命中"
s = s.replace(OLD_22F, NEW_22F, 1)

# ---------- 第 24 段 ----------
SEG24 = r"""
// ---------------- 24 M2-P：Slider.value 真参与绘制（frac） ----------------
// `frac` 是 Slider 的**位置**千分比，与 ProgressBar 的 `prog`（进度千分比）并列但不同源：
// prog 归 total，frac 归 min/max。这一段的判据要钉住五件事：
// ① 盒表真随 value 变；② min/max 真参与（不是把 value 当千分比用）；③ 退化区间不崩；
// ④ 缺省与 schema `default` 一致（E75 的第二个载体）；⑤ 与 prog 互不污染（E78）。
const sSrc = (extra) => [
  'Column { id: "root", spacing: 8, padding: 16 }',
  `Slider { id: "t", parent_id: "root"${extra} }`,
].join('\n');
const fracOf = (doc) => {
  const b = boxOf(doc, 't');
  return b ? b.frac : null;
};
// 与 MoonBit `frac_of` 同口径的参考实现：两端先钳死，再 half-up 四舍五入。
// 只用来算「按 schema default 应该得到多少」，不作为实现来源（实现必须是 MoonBit 那支）。
const fOf = (v, lo, hi) => (hi <= lo ? 0 : v <= lo ? 0 : v >= hi ? 1000 : Math.round(((v - lo) * 1000) / (hi - lo)));

// 24a 控制变量：只改 value，差异键集合恰好 ["frac"]——钉「frac 只影响自己，不动布局」。
{
  const a = boxOf(lumen_render(sSrc(', value: 0')), 't');
  const b = boxOf(lumen_render(sSrc(', value: 60')), 't');
  if (!a || !b) {
    bad('24a 目标盒 t 不存在：本段判据失效');
  } else {
    const diff = Object.keys(a).filter((k) => JSON.stringify(a[k]) !== JSON.stringify(b[k]));
    diff.length === 1 && diff[0] === 'frac' && a.frac === 0 && b.frac === 600
      ? ok(`24a 控制变量：只改 value，差异键恰好 ["frac"]（${a.frac} vs ${b.frac}）`)
      : bad(`24a 差异键或值不对：${JSON.stringify([diff, a.frac, b.frac])}`);
  }
}

// 24b 三态 + 缺省：不写 == value:0 == min（左端），不是中点。
//     原来拇指写死在 x + w/2，所以「缺省 500」才是改动前的像素——但那是假的：
//     一个没写 value 的滑块没有位置可言，落在左端才是它的语义。语料零 Slider（24g），
//     所以这个选择不动任何已有屏幕的像素。
{
  const got = [
    fracOf(lumen_render(sSrc(''))),
    fracOf(lumen_render(sSrc(', value: 0'))),
    fracOf(lumen_render(sSrc(', value: 50'))),
    fracOf(lumen_render(sSrc(', value: 100'))),
  ];
  JSON.stringify(got) === JSON.stringify([0, 0, 500, 1000])
    ? ok(`24b 三态与缺省：不写=0、0=0、50=500、100=1000`)
    : bad(`24b 三态不对：${JSON.stringify(got)}`);
}

// 24c min/max 真参与：value 是**刻度值**不是千分比。
//     若实现偷懒把 value 当千分比，`min:0 max:1000 value:500` 仍是 500（看不出），
//     但 `min:20 max:80 value:50` 会算成 50 而不是 500——这一条专门区分这两种实现。
{
  const got = [
    fracOf(lumen_render(sSrc(', min: 0, max: 1000, value: 500'))),
    fracOf(lumen_render(sSrc(', min: 20, max: 80, value: 50'))),
    fracOf(lumen_render(sSrc(', min: 20, max: 80, value: 20'))),
    fracOf(lumen_render(sSrc(', min: 20, max: 80, value: 80'))),
  ];
  JSON.stringify(got) === JSON.stringify([500, 500, 0, 1000])
    ? ok(`24c min/max 真参与：0..1000@500=500、20..80@50=500、@20=0（左端是 min 不是 0）、@80=1000`)
    : bad(`24c min/max 没参与或口径不对：${JSON.stringify(got)}`);
}

// 24d 退化区间不许崩、不许当满格：max==min、max<min 都给 0。
{
  const got = [
    fracOf(lumen_render(sSrc(', min: 100, max: 100, value: 50'))),
    fracOf(lumen_render(sSrc(', min: 200, max: 50, value: 100'))),
    fracOf(lumen_render(sSrc(', min: 100, max: 100, value: 100'))),
  ];
  JSON.stringify(got) === JSON.stringify([0, 0, 0])
    ? ok(`24d 退化区间给 0：max==min / max<min 都不崩不当满格`)
    : bad(`24d 退化区间处理不对：${JSON.stringify(got)}`);
}

// 24e 缺省对齐 schema `default`（E75 的第二个载体）。
//     为什么要这条：`min/max/value` 的缺省在 MoonBit 里是**硬编码**（0/100/0），
//     schema 里也写了一份 `default`。两份一旦漂移，「缺省」就有两个真相。
//     M2-O 的 23e 只覆盖了 `tone`；这里把 Slider 的三条 default 也钉上：
//     期望值**从 schema 读出来算**，不是在本文件里重写 100。
{
  const sc = JSON.parse(readFileSync(join(root, 'schema', 'lumen-schema.json'), 'utf8'));
  const sf = (sc.components.find((c) => c.name === 'Slider') || { fields: [] }).fields;
  const dflt = {};
  for (const f of sf) if (f.default !== undefined) dflt[f.name] = f.default;
  const have = ['min', 'max', 'value'].every((k) => typeof dflt[k] === 'number');
  const exp0 = have ? fOf(dflt.value, dflt.min, dflt.max) : -1;
  const exp50 = have ? fOf(50, dflt.min, dflt.max) : -1;
  const got0 = fracOf(lumen_render(sSrc('')));
  const got50 = fracOf(lumen_render(sSrc(', value: 50')));
  have && got0 === exp0 && got50 === exp50
    ? ok(`24e 缺省与 schema default 一致：min=${dflt.min} max=${dflt.max} value=${dflt.value} → ${got0} / 50→${got50}`)
    : bad(`24e 缺省与 schema default 漂移：schema=${JSON.stringify(dflt)} 期望=[${exp0},${exp50}] 实得=[${got0},${got50}]`);
}

// 24f 字段序与版本：`frac` 紧跟 `prog` 且是盒的最后一个字段；version 与契约一致。
{
  const doc = lumen_render(sSrc(', value: 50'));
  const tailOk = /"on":(true|false),"prog":\d+,"frac":\d+\}/.test(doc);
  const vDoc = JSON.parse(doc).version;
  const vCtr = JSON.parse(readFileSync(join(root, 'schema', 'api-contract.json'), 'utf8')).apiVersion;
  tailOk && vDoc === '1.18.0' && vDoc === vCtr
    ? ok(`24f 字段序与版本：frac 紧随 prog 收尾；version=${vDoc} == 契约`)
    : bad(`24f 字段序或版本不对：${JSON.stringify([tailOk, vDoc, vCtr])}`);
}

// 24g 与 `prog` 互不污染（E78）：同屏 ProgressBar(value:40) + Slider(value:90)，
//     各自的千分比只落在自己字段上；真语料 96 盒 frac 全 0。
{
  const both = [
    'Column { id: "root", spacing: 8, padding: 16 }',
    'ProgressBar { id: "p", parent_id: "root", value: 40 }',
    'Slider { id: "t", parent_id: "root", value: 90 }',
  ].join('\n');
  const r = JSON.parse(lumen_render(both));
  const pb = r.boxes.find((b) => b.id === 'p');
  const sb = r.boxes.find((b) => b.id === 't');
  const pair =
    pb && sb ? [pb.prog, pb.frac, sb.prog, sb.frac] : [];
  let total = 0, dirty = 0;
  for (const c of corpus) {
    for (const b of JSON.parse(lumen_render(c.source)).boxes) {
      total += 1;
      if (b.frac !== 0) dirty += 1;
    }
  }
  JSON.stringify(pair) === JSON.stringify([400, 0, 0, 900]) && total === 96 && dirty === 0
    ? ok(`24g 与 prog 互不污染：p.prog=400/p.frac=0、s.prog=0/s.frac=900；语料 ${total} 盒 frac 全 0`)
    : bad(`24g 字段串味或语料被污染：${JSON.stringify([pair, total, dirty])}`);
}

// 24h 四舍五入 half-up（E79）：max:16 value:1 → 62.5 → 63。
//     银行家舍入（Python round / 四舍六入五取偶）会给 62——这正是 Pillow 侧
//     不能用 round()、必须用整数算术 (w*f+500)//1000 的原因。这条钉 MoonBit 侧的口径。
{
  const got = [
    fracOf(lumen_render(sSrc(', min: 0, max: 16, value: 1'))),
    fracOf(lumen_render(sSrc(', min: 0, max: 16, value: 15'))),
    fracOf(lumen_render(sSrc(', min: 0, max: 3, value: 1'))),
  ];
  JSON.stringify(got) === JSON.stringify([63, 938, 333])
    ? ok(`24h half-up 舍入：1/16=62.5→63、15/16=937.5→938、1/3=333`)
    : bad(`24h 舍入口径不对（银行家舍入会给 62）：${JSON.stringify(got)}`);
}

// 24i state 的 `value` 段能推动 frac（`with_values` 从 TextField 扩到 Slider）。
//     没有这一支，拖动段落地时要再改一次布局；有了它，拖动只需往 value 段写数。
{
  const st = lumen_dispatch(sSrc(', value: 10'), 'value=t:70', -1, -1);
  const sb = JSON.parse(st).boxes.find((b) => b.id === 't');
  const decl = fracOf(lumen_render(sSrc(', value: 10')));
  sb && sb.frac === 700 && decl === 100
    ? ok(`24i state 推动 frac：声明 10→100、注入 value=t:70→700`)
    : bad(`24i state 没推动 frac：${JSON.stringify([sb && sb.frac, decl])}`);
}

// 24j canvas 侧必须真读盒里的 `frac`（源码审计，弱判据）。
//     与 22g/23i 同型：像素级的 canvas 断言还没有（要等两侧渲染一致性那件事），
//     但少了这条，canvas 把拇指写死中点时门禁仍会全绿。
{
  const js = readFileSync(join(root, 'assets', 'render', 'lumen_canvas.js'), 'utf8');
  const i = js.indexOf("case 'Slider'");
  const body = i < 0 ? '' : js.slice(i, js.indexOf('return;', i));
  const readOk = /b\.frac/.test(body);
  const hardOk = !/x\s*\+\s*w\s*\/\s*2/.test(body);
  readOk && hardOk
    ? ok('24j canvas 侧 Slider 读 b.frac，且不再写死 x + w / 2（源码审计）')
    : bad(`24j canvas 侧 Slider 仍写死：read=${readOk} noHardcode=${hardOk}；体=${body.replace(/\s+/g, ' ').slice(0, 140)}`);
}

"""

ANCHOR = "console.log(fail === 0 ? 'RESULT OK' : `RESULT FAIL errors=${fail}`);"
assert ANCHOR in s
s = s.replace(ANCHOR, SEG24.lstrip("\n") + ANCHOR, 1)

io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("check_api：22f 已更新，第 24 段已插入")
