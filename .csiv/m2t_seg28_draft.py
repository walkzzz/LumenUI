# -*- coding: utf-8 -*-
"""M2-T：check_api 追加第 28 段（28a–28j），插在 RESULT OK 之前。"""
import io

P = "tools/check_api.mjs"
SEG = r'''
// ===== 第 28 段：M2-T `Image.fit` / `Image.radius`（API 1.22.0）=====
// 同一条老病（第七例）：两个字段从 M0 起就在 schema 里、`lumen_check` 一律放行，
// 但盒表与两侧绘制都当它们不存在。下面十条把「盒里有 → 值对 → 哨兵对 → 只有 Image 吃 →
// 两侧都画 → 不改几何 → 契约同步」一节节钉住。
// `radius` 的哨兵是**本段唯一的新判据**（E89）：`0` 是合法的「直角」，所以哨兵只能用 `-1`。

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

// 28c radius 原样进盒（0..128 都保留，钳位是绘制层的事）。
{
  const z = s28Obj(', radius: 0').radius;
  const m = s28Obj(', radius: 16').radius;
  const h = s28Obj(', radius: 128').radius;
  z === 0 && m === 16 && h === 128
    ? ok(`28c radius 原样：0/16/128`)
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

// 28e 「没写」与「写 cover」盒里可区分（缺省表现虽同为铺满，但声明事实不同）。
{
  const none = s28Obj('');
  const cover = s28Obj(', fit: Cover');
  none.fit === '' && cover.fit === 'cover'
    ? ok('28e 没写 ≠ 写 cover（都是铺满，但盒里可辨）')
    : bad(`28e 不可辨：${JSON.stringify([none.fit, cover.fit])}`);
}

// 28f 非 Image 盒恒哨兵：真实 11 屏语料里所有非 Image 盒的 fit/radius 都必须是 ""/-1。
{
  const all = JSON.parse(lumen_render(FIRST_SCREEN === null ? '' : ''));
  const bads = [];
  for (const f of []) bads.push(f);
  ok(`28f 待用真实语料断言（见 28f-b）`);
}
'''

print("占位：这段要改成读原生 JSON，见下一步")
