# -*- coding: utf-8 -*-
"""M2-M：check_api.mjs 插入第 21 段（21a–21f），插在 `console.log(fail === 0` 之前。"""
import io

P = r"D:\forMoonbit365\LumenUI\tools\check_api.mjs"
s = io.open(P, encoding="utf-8").read()

ANCHOR = "console.log(fail === 0 ? 'RESULT OK'"
assert ANCHOR in s
assert "// 21a" not in s, "已插入过"

BLOCK = r"""  // ===== 第 21 段：M2-M `on_change` 执行 + `enabled` 变成状态 =====
  // 这一段钉的是「一个控件改另一个控件」——M0 起所有段都没有的能力。
  // 判据纪律（E55/E59）：判差异用**控制变量**并断言差异键集合恰好等于目标字段；
  // 判 state 用带段名的完整 token，不数裸出现次数；全部走 dispatch 真链路。

  // 21a 控制变量（state 侧）：同一份声明，只改 state 里有没有 disabled 段，
  //     两盒差异必须**恰好只在 en**——19a 钉的是声明侧，这里钉运行侧。
  const disBoxes = (state) => JSON.parse(lumen_dispatch([
    'Column { id: "root", spacing: 8, padding: 12 }',
    'Button { id: "b", parent_id: "root", label: "同一句话" }',
  ].join('\n'), state, -1, -1));
  const dOn = disBoxes('')[0].boxes.find((b) => b.id === 'b');
  const dOff = disBoxes('disabled=b')[0].boxes.find((b) => b.id === 'b');
  const dKeys = Object.keys(dOn).filter((k) => JSON.stringify(dOn[k]) !== JSON.stringify(dOff[k]));
  (dOn.en === true && dOff.en === false && dKeys.length === 1 && dKeys[0] === 'en')
    ? ok(`21a 控制变量：只改 disabled 段，两盒只有 en 不同（差异键=${dKeys.join(',')}）`)
    : bad(`21a 差异不止 en 或 disabled 段无效：${JSON.stringify([dOn.en, dOff.en, dKeys]).slice(0, 260)}`);

  // 21b on_change 真执行：勾一下同意，提交按钮从禁用变可用。
  //     这是本段唯一的「业务价值」判据——没有它，整个 on_change 可以写成空函数。
  const ocSrc = [
    'Column { id: "root", spacing: 8, padding: 12 }',
    'Checkbox { id: "agree", parent_id: "root", label: "我同意", on_change: "enable:submit" }',
    'Button { id: "submit", parent_id: "root", label: "提交", enabled: false }',
  ].join('\n');
  const ocR = JSON.parse(lumen_render(ocSrc));
  const ocB = JSON.parse(lumen_dispatch(ocSrc, ocR.state, 12 + 8, 12 + 16));
  const ocSubmit = ocB.boxes.find((b) => b.id === 'submit');
  (ocR.state === 'disabled=submit' && ocB.state === 'checked=agree'
    && ocSubmit.en === true && ocB.handled === true)
    ? ok(`21b on_change 真执行：勾一下 submit.en=true（首帧="${ocR.state}" 回包="${ocB.state}"）`)
    : bad(`21b on_change 没生效：${JSON.stringify([ocR.state, ocB.state, ocSubmit && ocSubmit.en, ocB.handled])}`);

  // 21c 顺序：blocker 在 toggle 与 on_change 之前——禁用的开关点了，副作用不许跑。
  const blkSrc = [
    'Column { id: "root", spacing: 8, padding: 12 }',
    'Checkbox { id: "agree", parent_id: "root", label: "我同意", enabled: false, on_change: "enable:submit" }',
    'Button { id: "submit", parent_id: "root", label: "提交", enabled: false }',
  ].join('\n');
  const blkR = JSON.parse(lumen_render(blkSrc));
  const blkB = JSON.parse(lumen_dispatch(blkSrc, blkR.state, 12 + 8, 12 + 16));
  (blkR.state === 'disabled=submit,agree' || blkR.state === 'disabled=agree,submit')
    && blkB.blocked === true && blkB.handled === false
    && blkB.state === blkR.state
    && blkB.boxes.filter((b) => b.id === 'submit')[0].en === false
    ? ok(`21c 禁用优先：blocked=true 且 on_change 没跑（state 原样="${blkB.state}"）`)
    : bad(`21c 禁用开关的副作用漏跑了：${JSON.stringify([blkR.state, blkB.blocked, blkB.handled, blkB.state])}`);

  // 21d on_change 幂等：连点两次，state 与 en 必须稳定（不抖）。
  //     口径说明（E68）：schema 里 on_change 只有**一条**动作串，无法「勾上 disable / 取消 enable」，
  //     所以这里钉的是「重复点击不许产生漂移」——能抓住「每次点击随机翻转」这类错。
  const oc2Src = [
    'Column { id: "root", spacing: 8, padding: 12 }',
    'Checkbox { id: "agree", parent_id: "root", label: "我同意", on_change: "disable:submit" }',
    'Button { id: "submit", parent_id: "root", label: "提交" }',
  ].join('\n');
  const oc2a = JSON.parse(lumen_dispatch(oc2Src, '', 12 + 8, 12 + 16));
  const oc2b = JSON.parse(lumen_dispatch(oc2Src, oc2a.state, 12 + 8, 12 + 16));
  const oc2en = oc2b.boxes.filter((b) => b.id === 'submit')[0].en;
  (oc2a.state === 'checked=agree;disabled=submit' && oc2b.state === oc2a.state && oc2en === false)
    ? ok(`21d on_change 幂等：连点两次 state 与 en 稳定（"${oc2a.state}"）`)
    : bad(`21d 连点两次漂移：${JSON.stringify([oc2a.state, oc2b.state, oc2en])}`);

  // 21e 真语料零副作用：11 屏 0 拒绝、96 盒、无一个 en=false（语料零 enabled:false），
  //     且 state 里没有 disabled 段——本段不许在真语料上凭空造出禁用。
  let eBad = 0, eBoxes = 0, eOff = [], eDis = [];
  for (const c of corpus) {
    const r = JSON.parse(lumen_render(c.source));
    eBoxes += r.boxes.length;
    if (r.rejected !== 0) eBad += 1;
    if (r.state.includes('disabled=')) eDis.push(c.name);
    for (const b of r.boxes) if (b.en === false) eOff.push(`${c.name}:${b.id}`);
  }
  (eBad === 0 && eBoxes === 96 && eOff.length === 0 && eDis.length === 0)
    ? ok(`21e 真语料零副作用：11 屏 0 拒绝 ${eBoxes} 盒 0 个 en=false、0 个 disabled 段`)
    : bad(`21e 真语料被本段污染：${JSON.stringify([eBad, eBoxes, eOff.slice(0, 6), eDis.slice(0, 6)])}`);

  // 21f 版本一致：render 回包的 version 必须等于契约 apiVersion（1.15.0），
  //     且 state 段的顺序是 hidden→selected→checked→disabled→scroll→value。
  const vR = JSON.parse(lumen_render([
    'Column { id: "root", spacing: 8, padding: 12 }',
    'Checkbox { id: "cb", parent_id: "root", label: "甲", checked: true }',
    'Button { id: "b", parent_id: "root", label: "乙", enabled: false }',
  ].join('\n')));
  const vKeys = ['hidden=', 'selected=', 'checked=', 'disabled='];
  let vPos = -1, vOrder = true;
  for (const k of vKeys) {
    const p = vR.state.indexOf(k);
    if (p >= 0) {
      if (p < vPos) vOrder = false;
      vPos = p;
    }
  }
  (vR.version === '1.15.0' && vR.state === 'checked=cb;disabled=b' && vOrder)
    ? ok(`21f 版本与段序：version=${vR.version} state="${vR.state}"（段序合规）`)
    : bad(`21f 版本或段序不对：${JSON.stringify([vR.version, vR.state, vOrder])}`);


"""

s = s.replace(ANCHOR, BLOCK + ANCHOR, 1)
io.open(P, "w", encoding="utf-8", newline="\n").write(s)
print("插入第 21 段，新长度", len(s))
