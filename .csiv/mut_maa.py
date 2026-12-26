# M2-AA 变异检验：13 条。每条前重建 js 产物（E74），跑完恢复原样。
# 跑法：cd .csiv && python mut_maa.py [MUT-1 ...]
#
# 为什么这一段要这么多条：改动全在「结构层」——布局核把子节点变成段、闸门把矛盾拒掉。
# 结构层的特点是「错了也画得出图」，不靠判据根本看不出来（起点就是「收下子、不排、不报错、
# 不下盒表」四种症状同时静默）。所以每条变异都对准一个**会被静默**的点。
import io, json, os, shutil, subprocess, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
CSIV = os.path.join(ROOT, '.csiv')
MOON = os.path.join(ROOT, 'probe', 'lumen-moon')


def read(p):
    with io.open(p, encoding='utf-8', newline='') as f:
        raw = f.read()
    return raw.replace('\r\n', '\n'), ('\r\n' in raw)


def write(p, s, crlf):
    if crlf:
        s = s.replace('\n', '\r\n')
    with io.open(p, 'w', encoding='utf-8', newline='') as f:
        f.write(s)


def sh(args, cwd=ROOT, timeout=900):
    return subprocess.run(args, cwd=cwd, capture_output=True, text=True,
                          encoding='utf-8', errors='replace', timeout=timeout,
                          shell=isinstance(args, str))


def rebuild():
    r = sh('moon build --target js --release', cwd=MOON)
    if r.returncode != 0:
        return f'moon build 失败：{(r.stderr or r.stdout)[-400:]}'
    shutil.copyfile(os.path.join(MOON, '_build/js/release/build/cmd/api/api.js'),
                    os.path.join(ROOT, 'assets/render/lumen_api.js'))
    return None


L = os.path.join(MOON, 'layout.mbt')
C = os.path.join(MOON, 'check.mbt')
J = os.path.join(ROOT, 'assets/render/lumen_canvas.js')
P = os.path.join(ROOT, 'tools/paint_layout.py')

MUTS = []

MUTS.append(('MUT-1', L,
  '  let n = kids_of(nodes, node.id).length()\n  if n > 0 {\n    return n\n  }\n  int_field(node.fields, "count", -1)',
  '  int_field(node.fields, "count", -1)',
  True, ['test', 'api'], 'tabs_of 不认子（回到只看 count）：段数没了，指示条按 count 等分'))

MUTS.append(('MUT-2', L,
  '  pkind == "Tabs" && ptab >= 0 && idx == ptab',
  '  pkind == "Tabs" && ptab >= 0 && idx == ptab && false',
  True, ['test', 'api'], 'tab_sel_of 恒 false（首帧一格都不亮，交互用例全绿——D24 同型）'))

MUTS.append(('MUT-3', L,
  '  pkind == "Tabs" && ptab >= 0 && idx == ptab',
  '  pkind == "Tabs" && ptab >= 0',
  True, ['test', 'api'], 'tab_sel_of 不判索引（同组全亮）'))

MUTS.append(('MUT-4', L,
  '        let th = if ch - 4 > 0 { ch - 4 } else { 0 }',
  '        let th = ch',
  True, ['paint'], '段高占满父高（指示条被段底色盖掉——绘制顺序陷阱）'))

MUTS.append(('MUT-5', L,
  '          let rx = cx + (cw * (i + 1)) / n',
  '          let rx = lx + cw / n',
  True, ['test', 'api'], '等分改累加式（E97 反例：除不尽时最后一格到不了右边界）'))

MUTS.append(('MUT-6', L,
  '      if node.kind == "Tabs" {\n        40\n      } else if !is_container(node.kind) {',
  '      if !is_container(node.kind) {',
  True, ['test'], 'sizeof 去掉 Tabs→40 特例（高度交给子，子高又从 40 推——循环依赖）'))

MUTS.append(('MUT-7', C,
  '        if c != kids {\n              diags.push({',
  '        if false {\n              diags.push({',
  True, ['api'], 'E3 不判 count ≠ 子数（自相矛盾的段数被静默接受）'))

MUTS.append(('MUT-8', C,
  '            if a >= kids {',
  '            if false {',
  True, ['api'], 'E3 不判 active ≥ 子数（活动段可能指向不存在的段）'))

MUTS.append(('MUT-9', L,
  '      sel: if touched { hit } else { b.sel },',
  '      sel: hit,',
  True, ['test', 'api'], 'mark_selected 硬覆盖初值（点别处就把标签擦掉）'))

MUTS.append(('MUT-10', J,
  '        const act = kids.filter(k => k.sel)[0];',
  '        const act = kids[0];',
  False, ['api', 'paint'], 'canvas 指示条永远画第一段（不跟 active）'))

MUTS.append(('MUT-11', J,
  '          ctx.fillRect(act.x * S, y + h - 2 * S, act.w * S, 2 * S);',
  '          ctx.fillRect(b.x * S, y + h - 2 * S, b.w * S, 2 * S);',
  False, ['api', 'paint'], 'canvas 指示条铺满父盒（不认段宽）'))

MUTS.append(('MUT-12', P,
  '        for k in kids[1:]:',
  '        for k in kids[1:2]:',
  False, ['paint'], 'Pillow 只画第一条分隔线'))

MUTS.append(('MUT-13', P,
  '        act = next((k for k in kids if k.get("sel")), None)',
  '        act = kids[0]',
  False, ['paint'], 'Pillow 指示条永远画第一段'))


def run_checks(kinds):
    res = {}
    for k in kinds:
        if k == 'test':
            r = sh('moon test --target js', cwd=MOON)
            out = (r.stdout or '') + (r.stderr or '')
            res['test'] = ('failed: 0' not in out, out.strip().splitlines()[-1] if out.strip() else '')
        elif k == 'api':
            r = sh(['node', 'tools/check_api.mjs'])
            res['api'] = (r.returncode != 0, (r.stdout or '').strip().splitlines()[-1])
        elif k == 'paint':
            r = sh([sys.executable, 'tools/check_paint.py'], timeout=1800)
            res['paint'] = (r.returncode != 0, (r.stdout or '').strip().splitlines()[-1])
    return res


only = [a for a in sys.argv[1:] if a.startswith('MUT-')]
results = {}
for mid, path, old, new, need_moon, kinds, desc in MUTS:
    if only and mid not in only:
        continue
    orig, crlf = read(path)
    if old not in orig:
        print(f'{mid} 锚点缺失，跳过：{desc}')
        results[mid] = {'status': 'ANCHOR_MISSING', 'desc': desc}
        continue
    if orig.count(old) > 1:
        print(f'{mid} 锚点不唯一（{orig.count(old)} 次），跳过：{desc}')
        results[mid] = {'status': 'ANCHOR_AMBIGUOUS', 'desc': desc}
        continue
    try:
        write(path, orig.replace(old, new, 1), crlf)
        err = rebuild() if need_moon else None
        if err:
            results[mid] = {'status': 'BUILD_FAIL', 'desc': desc, 'detail': err}
            print(f'{mid} 构建失败（不算 CAUGHT）：{err}')
            continue
        res = run_checks(kinds)
        caught = any(v[0] for v in res.values())
        msg = ' ; '.join(f'{k}:{"红" if v[0] else "绿"}({v[1]})' for k, v in res.items())
        results[mid] = {'status': 'CAUGHT' if caught else 'MISS', 'desc': desc, 'detail': msg}
        print(f'{mid} {"CAUGHT" if caught else "MISS  "} {desc}\n        {msg}')
    finally:
        write(path, orig, crlf)
        if need_moon:
            rebuild()

with open(os.path.join(CSIV, 'mut_maa_result.json'), 'w', encoding='utf-8') as f:
    json.dump(results, f, ensure_ascii=False, indent=1)

n_c = sum(1 for v in results.values() if v['status'] == 'CAUGHT')
n_m = sum(1 for v in results.values() if v['status'] == 'MISS')
print(f'\n合计 {len(results)} 条：CAUGHT {n_c} / MISS {n_m} / 其它 {len(results) - n_c - n_m}')
