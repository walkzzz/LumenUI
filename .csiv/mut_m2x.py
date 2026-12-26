"""M2-X 变异检验：每条都必须 CAUGHT（E70 数红行；E74 每条前重建产物；E88 挂在真跑到被改代码的门上；E90 变异体语义必须不同）。

跑法：cd .csiv && python mut_m2x.py
"""
import json, re, shutil, subprocess, sys
from pathlib import Path

ROOT = Path(r'D:\forMoonbit365\LumenUI')
MOON = ROOT / 'probe' / 'lumen-moon'
LAYOUT = MOON / 'layout.mbt'
EVENT = MOON / 'event.mbt'
CANVAS = ROOT / 'assets' / 'render' / 'lumen_canvas.js'
PAINT = ROOT / 'tools' / 'paint_layout.py'

MUTS = [
    # (名字, 说明, 文件, 原文, 替换, 靶子门禁)
    ('MUT-1', 'hit_test 退回 depth 法（E94 的正反例）',
     LAYOUT,
     '      if inside {\n        best = Some(b)\n      }',
     '      if inside {\n        let mut take = true\n        match best {\n          Some(o) => if b.depth < o.depth { take = false }\n          None => ()\n        }\n        if take {\n          best = Some(b)\n        }\n      }',
     'check_api 32f / wbtest A135'),
    ('MUT-2', '叉的 x 少减一个 pad（落位算错）',
     LAYOUT,
     '        let mut cxp = fx + w - pad - cs',
     '        let mut cxp = fx + w - cs',
     'wbtest A127'),
    ('MUT-3', '叉的 parent 写成空（断 parent 链）',
     LAYOUT,
     '          kind: "Close",\n          parent: node.id,',
     '          kind: "Close",\n          parent: "",',
     'check_api 32e / 32h'),
    ('MUT-4', 'dispatch 不认 Close（叉点了没反应）',
     EVENT,
     'let (handler, action) = if h.kind == "Close" {',
     'let (handler, action) = if h.kind == "CloseX" {',
     'check_api 32e / cmd-api A131'),
    ('MUT-5', 'id 冲突仍合成（同 id 两盒）',
     LAYOUT,
     '      if !taken {',
     '      if true {',
     'check_api 32j / wbtest A129'),
    ('MUT-6', '叉的 radius 给 0（语义域越界）',
     LAYOUT,
     '          radius: -1,\n          size: 16,',
     '          radius: 0,\n          size: 16,',
     'check_api 32l / 28f'),
    ('MUT-7', 'closable 缺省就出叉（只排 false）',
     LAYOUT,
     '    if node.kind == "Dialog" && str_field(node.fields, "closable") == "true" {',
     '    if node.kind == "Dialog" && str_field(node.fields, "closable") != "false" {',
     'check_api 32g / wbtest A126'),
    ('MUT-8', 'canvas 不画叉（分支直接 return）',
     CANVAS,
     "        text(ctx, label || '×', x + w / 2, y + (h - (b.size || 16) * S) / 2,\n          b.size || 16, MUTED_INK, 'center');\n",
     '',
     'check_paint P52（Pillow 侧不受影响，只红这一侧说明判据挂在像素上）'),
    ('MUT-9', 'Pillow 画叉用白（看不见）',
     PAINT,
     'd.text((_cx - d.textlength("×", font=_f) / 2, _cy), "×", font=_f, fill=MUTED_INK)',
     'd.text((_cx - d.textlength("×", font=_f) / 2, _cy), "×", font=_f, fill=WHITE)',
     'check_paint P52'),
    ('MUT-10', '叉的 y 不居中（压到边框上）',
     LAYOUT,
     '        let cyp = if th >= cs {\n          fy + (th - cs) / 2\n        } else {\n          fy + 2\n        }',
     '        let cyp = fy',
     'wbtest A127 / check_paint P55'),
]


def rebuild_js():
    r = subprocess.run(['moon', 'build', '--target', 'js', '--release'], cwd=str(MOON),
                       capture_output=True, text=True, encoding='utf-8', errors='replace')
    if r.returncode != 0:
        return False, (r.stdout or '') + (r.stderr or '')
    shutil.copyfile(MOON / '_build' / 'js' / 'release' / 'build' / 'cmd' / 'api' / 'api.js',
                    ROOT / 'assets' / 'render' / 'lumen_api.js')
    return True, ''


def gate_api():
    r = subprocess.run(['node', 'tools/check_api.mjs'], cwd=str(ROOT),
                       capture_output=True, text=True, encoding='utf-8', errors='replace')
    return r.returncode, r.stdout


def gate_tests():
    r = subprocess.run(['moon', 'test', '--target', 'js'], cwd=str(MOON),
                       capture_output=True, text=True, encoding='utf-8', errors='replace')
    out = (r.stdout or '') + (r.stderr or '')
    return r.returncode, out


def gate_tests_api():
    r = subprocess.run(['moon', 'test', '--target', 'js', '-p', 'walkzzz/lumen-moon/cmd/api'],
                       cwd=str(MOON), capture_output=True, text=True, encoding='utf-8', errors='replace')
    return r.returncode, (r.stdout or '') + (r.stderr or '')


def gate_paint():
    r = subprocess.run([sys.executable, 'tools/check_paint.py'], cwd=str(ROOT),
                       capture_output=True, text=True, encoding='utf-8', errors='replace')
    out = (r.stdout or '') + (r.stderr or '')
    return r.returncode, out, re.findall(r'^\[FAIL\] (.+)$', out, re.M)


caught = missed = 0
results = []
only = [a for a in sys.argv[1:] if not a.startswith('--')]
for name, desc, path, old, new, target in MUTS:
    if only and name not in only:
        continue
    src = path.read_text(encoding='utf-8')
    if old not in src:
        print(f'{name} SKIP（锚点不在：{path.name}）')
        results.append((name, desc, 'SKIP', target, ''))
        continue
    path.write_text(src.replace(old, new, 1), encoding='utf-8')
    try:
        okb, err = rebuild_js()
        if not okb:
            print(f'{name} BUILD_FAIL —— 变异体编译不过，不算 CAUGHT')
            results.append((name, desc, 'BUILD_FAIL', target, (err or '')[-300:]))
            continue
        rc_api, out_api = gate_api()
        red = re.findall(r'^FAIL (.+)$', out_api, re.M)
        rc_t, out_t = gate_tests()
        red += [f'test:{x}' for x in re.findall(r'\] test .+?\("(.+?)"\) failed', out_t)]
        if not re.search(r'failed: 0', out_t):
            red.append('test:有失败行')
        rc_ta, out_ta = gate_tests_api()
        red += [f'api-test:{x}' for x in re.findall(r'\] test .+?\("(.+?)"\) failed', out_ta)]
        if not re.search(r'failed: 0', out_ta):
            red.append('api-test:有失败行')
        rc_p, out_p, red_p = gate_paint()
        red += [f'paint:{x}' for x in red_p]
        hit = len(red) > 0
        if hit:
            caught += 1
            print(f'{name} CAUGHT —— {desc}（红 {len(red)} 行：{red[0][:70]}）')
        else:
            missed += 1
            print(f'{name} MISS —— {desc}（一条都没红）')
        results.append((name, desc, 'CAUGHT' if hit else 'MISS', target, '; '.join(red[:3])))
    finally:
        path.write_text(src, encoding='utf-8')

okb, err = rebuild_js()
print('\n回滚后重建：', 'OK' if okb else ('FAIL ' + err[-200:]))
print(f'\n=== {caught} CAUGHT / {missed} MISS / {len(MUTS)} 条 ===')
outp = ROOT / '.csiv' / 'mut_m2x_result.json'
merged = {}
if outp.exists():
    try:
        for e in json.loads(outp.read_text(encoding='utf-8')):
            merged[e['name']] = e
    except Exception:
        pass
for n, d, r, t, rd in results:
    merged[n] = {'name': n, 'desc': d, 'result': r, 'target': t, 'red': rd}
outp.write_text(json.dumps(list(merged.values()), ensure_ascii=False, indent=1), encoding='utf-8')
