"""M2-Y 变异检验：每条都必须 CAUGHT（E70 数红行；E74 每条前重建产物；E88 挂在真跑到被改代码的门上；E90 变异体语义必须不同）。

跑法：cd .csiv && python mut_m2y.py [MUT-n ...]
"""
import json, re, shutil, subprocess, sys
from pathlib import Path

ROOT = Path(r'D:\forMoonbit365\LumenUI')
MOON = ROOT / 'probe' / 'lumen-moon'
LAYOUT = MOON / 'layout.mbt'
CANVAS = ROOT / 'assets' / 'render' / 'lumen_canvas.js'
PAINT = ROOT / 'tools' / 'paint_layout.py'

MUTS = [
    ('MUT-1', 'radius_of 不认 Card（radius 恒 -1）',
     LAYOUT,
     '  if node.kind != "Image" && node.kind != "Card" {',
     '  if node.kind != "Image" {',
     'wbtest A142 / check_api 33d'),
    ('MUT-2', 'elev_of 缺省填 0（哨兵塌陷）',
     LAYOUT,
     '  int_field(node.fields, "elevation", -1)',
     '  int_field(node.fields, "elevation", 0)',
     'wbtest A144 / check_api 33b'),
    ('MUT-3', 'elev_of 不判 kind（所有 kind 都吃）',
     LAYOUT,
     '  if node.kind != "Card" {\n    return -1\n  }\n  int_field(node.fields, "elevation", -1)',
     '  int_field(node.fields, "elevation", -1)',
     'wbtest A149 / check_api 28f'),
    ('MUT-4', 'canvas 不设 shadowBlur（阴影没了）',
     CANVAS,
     "          ctx.shadowBlur = e0 * 0.9 * S;\n",
     '',
     'check_api 33g'),
    ('MUT-5', 'canvas 的 shadowBlur 写成常数（不读 elev）',
     CANVAS,
     '          ctx.shadowBlur = e0 * 0.9 * S;',
     '          ctx.shadowBlur = 10 * 0.9 * S;',
     'check_api 33g（成对 elev=12/4）'),
    ('MUT-6', 'Pillow 阴影不偏移（只模糊不往下）',
     PAINT,
     '        (x, y + off, x + w, y + off + h),',
     '        (x, y, x + w, y + h),',
     'check_paint P56（存在性）/ P57（单调性）'),
    ('MUT-7', 'Pillow 阴影画在盒之后（盖在卡上）',
     PAINT,
     '        img = card_shadow(img, b)\n        draw_box(ImageDraw.Draw(img), b)',
     '        draw_box(ImageDraw.Draw(img), b)\n        img = card_shadow(img, b)',
     'check_paint P58（边界性：盒内必须仍是白）'),
    ('MUT-8', 'elev 参与几何（盒 y 往上抬 elev）',
     LAYOUT,
     '    x: fx,\n    y: fy,',
     '    x: fx,\n    y: fy - elev_of(node),',
     'wbtest A146 / wbtest A147 / check_api 33c'),
    ('MUT-9', 'Pillow 的 card_radius 恒 12（不读 radius）',
     PAINT,
     '    r0 = r0 if isinstance(r0, int) and r0 >= 0 else 12\n    return int(r0 * SCALE)',
     '    return int(12 * SCALE)',
     'check_paint P59 / P60'),
    ('MUT-10', 'Pillow 的阴影 alpha 写成常数（不读 elev）',
     PAINT,
     '    a = layer.getchannel("A").point(lambda v: int(v * min(0.30, 0.06 + e * 0.010)))',
     '    a = layer.getchannel("A").point(lambda v: int(v * 0.18))',
     'check_paint P57（单调性）'),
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
    return r.returncode, (r.stdout or '') + (r.stderr or '')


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
            print(f'{name} CAUGHT —— {desc}（红 {len(red)} 行：{red[0][:80]}）')
        else:
            missed += 1
            print(f'{name} MISS —— {desc}（一条都没红）')
        results.append((name, desc, 'CAUGHT' if hit else 'MISS', target, '; '.join(red[:3])))
    finally:
        path.write_text(src, encoding='utf-8')

okb, err = rebuild_js()
print('\n回滚后重建：', 'OK' if okb else ('FAIL ' + err[-200:]))
print(f'\n=== {caught} CAUGHT / {missed} MISS / {len(MUTS)} 条 ===')
outp = ROOT / '.csiv' / 'mut_m2y_result.json'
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
print('写入', outp.name, len(merged), '条')
