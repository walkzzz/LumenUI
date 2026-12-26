# -*- coding: utf-8 -*-
"""M2-N：check_api 第 22 段（22a-22f）——prog 的门禁。"""
import io

P = r"D:\forMoonbit365\LumenUI\tools\check_api.mjs"
s = io.open(P, encoding="utf-8").read()
ANCHOR = "console.log(fail === 0 ? 'RESULT OK' : `RESULT FAIL errors=${fail}`);"
assert ANCHOR in s

BLOCK = r"""// ── 第 22 段：M2-N `ProgressBar.prog`（盒表里的进度千分比）──────────────
// 这一族要防的具体事故：`prog` 存在、但绘制层自己再算一次比例；
// 或者 `total` 缺省时按 0 处理（最直觉的写法被画成空槽）。
// 每一条都必须在「对象真的存在」的前提下断言（E70：取不到对象要自己报红，
// 不许在这里解引用 undefined 崩掉——崩了红行数是 0，等于变异没被抓到）。

function progOf(json, id) {
  const r = JSON.parse(json);
  const b = r.boxes.find((x) => x.id === id);
  return b ? b.prog : null;
}
function boxOf(json, id) {
  const r = JSON.parse(json);
  return r.boxes.find((x) => x.id === id) || null;
}
const pSrc = (v, t) =>
  [
    'Column { id: "root", spacing: 8, padding: 12 }',
    `ProgressBar { id: "p", parent_id: "root", value: ${v}${t === null ? '' : `, total: ${t}`} }`,
  ].join('\n');

// 22a 控制变量：只改 value，差异键集合恰好 ["prog"]——钉「prog 只影响自己，不动布局」。
{
  const a = boxOf(lumen_render(pSrc(20, 100)), 'p');
  const b = boxOf(lumen_render(pSrc(80, 100)), 'p');
  if (!a || !b) {
    bad('22a 目标盒 p 不存在：本段判据失效');
  } else {
    const diff = Object.keys(a).filter((k) => JSON.stringify(a[k]) !== JSON.stringify(b[k]));
    diff.length === 1 && diff[0] === 'prog' && a.prog === 200 && b.prog === 800
      ? ok(`22a 控制变量：只改 value，差异键恰好 ["prog"]（${a.prog} vs ${b.prog}）`)
      : bad(`22a 差异键或值不对：${JSON.stringify([diff, a.prog, b.prog])}`);
  }
}

// 22b `total` 三态：不写按 100、写 0 给 0、value>total 钳 1000。
{
  const noTotal = progOf(lumen_render(pSrc(60, null)), 'p');
  const zeroTotal = progOf(lumen_render(pSrc(60, 0)), 'p');
  const over = progOf(lumen_render(pSrc(100, 40)), 'p');
  noTotal === 600 && zeroTotal === 0 && over === 1000
    ? ok(`22b total 三态：缺省=600、total:0=0、越界=1000`)
    : bad(`22b total 三态不对：${JSON.stringify([noTotal, zeroTotal, over])}`);
}

// 22c 非 ProgressBar 恒 0（含 Slider：它可交互，值归 state 不归声明）。
{
  const doc = lumen_render(
    [
      'Column { id: "root", spacing: 8, padding: 12 }',
      'Button { id: "b", parent_id: "root", label: "确定" }',
      'Text { id: "t", parent_id: "root", text: "说明" }',
      'Slider { id: "s", parent_id: "root", min: 0, max: 100, value: 50 }',
    ].join('\n'),
  );
  const got = ['root', 'b', 't', 's'].map((id) => progOf(doc, id));
  got.every((v) => v === 0)
    ? ok(`22c 非 ProgressBar 恒 0：${JSON.stringify(got)}（含 Slider）`)
    : bad(`22c 有非 ProgressBar 拿到了非 0：${JSON.stringify(got)}`);
}

// 22d 真语料零污染：11 屏全部盒 prog 都是 0（语料零 ProgressBar）。
{
  let bads = [], total = 0;
  for (const c of corpus) {
    const r = JSON.parse(lumen_render(c.source));
    for (const b of r.boxes) {
      total += 1;
      if (b.prog !== 0) bads.push(`${c.name}:${b.id}=${b.prog}`);
    }
  }
  bads.length === 0 && total === 96
    ? ok(`22d 真语料零污染：11 屏 ${total} 盒 prog 全 0`)
    : bad(`22d 真语料被污染：${JSON.stringify([total, bads.slice(0, 6)])}`);
}

// 22e `prog` 不参与布局：三态下 box 的几何逐字节相同。
{
  const g = (v) => {
    const b = boxOf(lumen_render(pSrc(v, 100)), 'p');
    return b ? [b.x, b.y, b.w, b.h] : null;
  };
  const a = g(0), b = g(50), c = g(100);
  a && b && c && JSON.stringify(a) === JSON.stringify(b) && JSON.stringify(b) === JSON.stringify(c)
    ? ok(`22e 布局不受 prog 影响：几何 ${JSON.stringify(a)} 三态相同`)
    : bad(`22e prog 动了布局：${JSON.stringify([a, b, c])}`);
}

// 22f 字段序：`prog` 必须是盒的最后一个字段（紧跟 on），且版本与契约一致。
{
  const doc = lumen_render(pSrc(50, 100));
  const tailOk = /"on":(true|false),"prog":\d+\}/.test(doc);
  const vOk = JSON.parse(doc).version === '1.16.0';
  tailOk && vOk
    ? ok(`22f 字段序与版本：prog 在 on 之后且是末字段；version=1.16.0`)
    : bad(`22f 字段序或版本不对：${JSON.stringify([tailOk, vOk])}`);
}

"""
s = s.replace(ANCHOR, BLOCK + ANCHOR, 1)
io.open(P, "w", encoding="utf-8", newline="\n").write(s)
print("第 22 段已插入")
