#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""M2-C：check_api.mjs 升到 11 屏 + 逐盒比 ph + 新增第 11 段（受控输入）。"""
from pathlib import Path

p = Path(__file__).resolve().parent.parent / "tools" / "check_api.mjs"
s = p.read_text(encoding="utf-8")


def sub(a, b):
    global s
    assert a in s, a[:80]
    s = s.replace(a, b, 1)


sub("""const { lumen_corpus, lumen_layout, lumen_check, lumen_render, lumen_version, lumen_hittest, lumen_dispatch } = globalThis;
const need = { lumen_corpus, lumen_layout, lumen_check, lumen_render, lumen_version, lumen_hittest, lumen_dispatch };""",
    """const { lumen_corpus, lumen_layout, lumen_check, lumen_render, lumen_version, lumen_hittest, lumen_dispatch, lumen_input } = globalThis;
const need = { lumen_corpus, lumen_layout, lumen_check, lumen_render, lumen_version, lumen_hittest, lumen_dispatch, lumen_input };""")

sub("""corpus.length === 10 ? ok(`corpus 10 屏`) : bad(`corpus 期望 10 屏，实得 ${corpus.length}`);""",
    """corpus.length === 11 ? ok(`corpus 11 屏`) : bad(`corpus 期望 11 屏，实得 ${corpus.length}`);""")

# 逐盒比 ph
sub("""           b.vis === n.vis && b.clip === n.clip;""",
    """           b.vis === n.vis && b.clip === n.clip && b.ph === n.ph;""")

# 逐行统计 88 → 98
sub("""(lines === 88 && passed === 87)
  ? ok(`逐行闸门 87/88（行数 ${lines}）与 P8 一致`)
  : bad(`逐行闸门期望 87/88 共 88 行，实得 ${passed}/${lines}`);""",
    """(lines === 98 && passed === 97)
  ? ok(`逐行闸门 97/98（行数 ${lines}）与 P8 一致`)
  : bad(`逐行闸门期望 97/98 共 98 行，实得 ${passed}/${lines}`);""")

# 新段：受控输入
sub("""console.log(fail === 0 ? 'RESULT OK' : `RESULT FAIL errors=${fail}`);""",
    """// 11) M2-C 受控输入：值进状态 / 不回显不重排 / 回显才重排 / 码点截断 / 失败面
{
  const form = corpus.find((c) => c.name === '11_form');
  const base = JSON.parse(lumen_render(form.source)).boxes;
  const by = (id) => base.find((b) => b.id === id);

  // 11a 声明里的初始 value 直接参与渲染；没有值的显示占位符并标 ph
  (by('mail').label === 'a@lumen.dev' && by('mail').ph === false &&
   by('bio').label === '一句话简介（最多 10 字）' && by('bio').ph === true)
    ? ok(`初始值与占位符：mail="${by('mail').label}"（ph=false）、bio 显示占位符（ph=true）`)
    : bad(`初始值/占位符不对：${JSON.stringify([by('mail'), by('bio')]).slice(0, 240)}`);

  // 11b 输入生效：值进 state、进 label，几何一格不动
  const typed = JSON.parse(lumen_input(form.source, '', 'bio', '写代码的人'));
  const bioAfter = typed.boxes.find((b) => b.id === 'bio');
  const geomSame = ['root', 'mail', 'bio', 'phone'].every((id) => {
    const a = by(id), b = typed.boxes.find((x) => x.id === id);
    return a.x === b.x && a.y === b.y && a.w === b.w && a.h === b.h;
  });
  (typed.handled === true && typed.state === 'value=bio:写代码的人' &&
   bioAfter.label === '写代码的人' && bioAfter.ph === false && geomSame)
    ? ok(`输入生效：state=${typed.state}，label 换成值，几何未变`)
    : bad(`输入没按预期生效：${JSON.stringify(typed).slice(0, 240)}`);

  // 11c 回显：echo 绑的是 mail，改 mail 只有 echo 变宽（Row 里的 Text 才按字数收窄）
  const echoBefore = by('echo');
  const echoed = JSON.parse(lumen_input(form.source, '', 'mail', 'someone@example.com'));
  const echoAfter = echoed.boxes.find((b) => b.id === 'echo');
  const othersSame = echoed.boxes
    .filter((b) => b.id !== 'echo' && b.id !== 'row_echo')
    .every((b) => {
      const a = by(b.id);
      return a.x === b.x && a.y === b.y && a.w === b.w && a.h === b.h;
    });
  (echoAfter.label === 'someone@example.com' && echoAfter.w > echoBefore.w &&
   echoAfter.h === echoBefore.h && othersSame)
    ? ok(`回显重排：echo ${echoBefore.w}→${echoAfter.w}px（高不变 ${echoAfter.h}），其余盒不动`)
    : bad(`回显没重排或重排过头：${JSON.stringify([echoBefore, echoAfter]).slice(0, 240)}`);

  // 11d 上限按码点：12 个 emoji（24 码元）截到 10 个
  const many = '👍'.repeat(12);
  const cut = JSON.parse(lumen_input(form.source, '', 'bio', many));
  const wantTen = '👍'.repeat(10);
  (cut.handled === true && cut.state === 'value=bio:' + wantTen && [...wantTen].length === 10)
    ? ok(`上限按码点：12 个 emoji → 10 个（码元 ${wantTen.length * 2}，不是截到 5 个）`)
    : bad(`emoji 截断按码元做了：state=${JSON.stringify(cut.state)}`);

  // 11e 失败面：目标不是 TextField / 不存在 → handled=false 且 state 逐字节不变
  const seeded = 'value=bio:已有值';
  const notField = JSON.parse(lumen_input(form.source, seeded, 'root', 'zzz'));
  const missing = JSON.parse(lumen_input(form.source, seeded, 'nope', 'zzz'));
  (notField.handled === false && notField.state === seeded &&
   missing.handled === false && missing.state === seeded)
    ? ok('失败面：非 TextField 与不存在的 id 都不动状态（state 逐字节相同）')
    : bad(`失败面被破坏：${JSON.stringify([notField.state, missing.state])}`);

  // 11f on_change 失败 → 整次输入回滚（字不能进去）
  const hook = 'Column { id: "root" }\\nTextField { id: "code", parent_id: "root", placeholder: "验证码", on_change: "scrollto:root=1" }';
  const hr = JSON.parse(lumen_input(hook, '', 'code', '1234'));
  (hr.handled === false && hr.state === '')
    ? ok('on_change 失败：整次输入回滚（handled=false、state 空串）')
    : bad(`钩子失败后值仍写进去了：${JSON.stringify(hr).slice(0, 200)}`);

  // 11g 转义穿状态：值里带分隔符与中文，往返后一字不差
  const tricky = 'a;b,c:d=e~f 中文';
  const tr = JSON.parse(lumen_input(form.source, '', 'bio', tricky));
  const reparse = JSON.parse(lumen_dispatch(form.source, tr.state, -1, -1));
  const backLabel = reparse.boxes.find((b) => b.id === 'bio').label;
  (tr.state.includes('~1') && tr.state.includes('~2') && tr.state.includes('~3') &&
   tr.state.includes('~4') && tr.state.includes('~0') && backLabel === tricky)
    ? ok(`值内转义：state=${tr.state}，回读 label 一字不差`)
    : bad(`转义穿不过状态串：${JSON.stringify(tr.state)} / ${JSON.stringify(backLabel)}`);

  // 11h 值随 dispatch 保留：点一下别处，已输入的值不许丢
  const noteBtn = 'Column { id: "root" }\\nTextField { id: "t", parent_id: "root", placeholder: "甲" }\\nButton { id: "go", parent_id: "root", label: "走" }';
  const t0 = JSON.parse(lumen_input(noteBtn, '', 't', '留着'));
  const gb = t0.boxes.find((b) => b.id === 'go');
  const after = JSON.parse(lumen_dispatch(noteBtn, t0.state, Math.floor(gb.x + gb.w / 2), Math.floor(gb.y + gb.h / 2)));
  (t0.state === 'value=t:留着' && after.state === 'value=t:留着' &&
   after.boxes.find((b) => b.id === 't').label === '留着')
    ? ok('值随状态保留：点按钮后 state 与 label 都还在')
    : bad(`值在 dispatch 里丢了：${JSON.stringify([t0.state, after.state])}`);
}
console.log(fail === 0 ? 'RESULT OK' : `RESULT FAIL errors=${fail}`);""")

p.write_text(s, encoding="utf-8", newline="\n")
print("patched check_api.mjs")
