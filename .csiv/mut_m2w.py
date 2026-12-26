"""M2-W 变异检验：每条都必须 CAUGHT（E70：数红行；E74：每条前重建产物；E88：挂在真跑到那道门的变异）。

跑法：cd .csiv && python mut_m2w.py            （默认只跑 js 侧）
      cd .csiv && python mut_m2w.py --native   （连 native 一起跑，慢）
"""
import json, os, re, shutil, subprocess, sys
from pathlib import Path

ROOT = Path(r'D:\forMoonbit365\LumenUI')
MOON = ROOT / 'probe' / 'lumen-moon'
API = MOON / 'cmd' / 'api' / 'api.mbt'

MUTS = [
    # (名字, 说明, 文件, 原文, 替换, 靶子门禁)
    ('MUT-1', 'mask_of 恒 false（不读声明）',
     ROOT / 'probe' / 'lumen-moon' / 'layout.mbt',
     '  bool_field(node.fields, "mask", false)', '  false', 'check_api 31a / wbtest A114'),
    ('MUT-2', 'mask_of 不判 kind（所有 kind 都吃 mask）',
     ROOT / 'probe' / 'lumen-moon' / 'layout.mbt',
     '  if node.kind != "Dialog" {\n    return false\n  }\n', '', 'wbtest A118'),
    ('MUT-3', '盒 JSON 不输出 mask',
     ROOT / 'probe' / 'lumen-moon' / 'layout.mbt',
     '      ",\\"mask\\":" +\n      (if b.mask { "true" } else { "false" }) +\n', '', 'check_api 22f/31a（形状）'),
    ('MUT-4', 'canvas 就地铺：直接在 Dialog 分支里画遮罩',
     ROOT / 'assets' / 'render' / 'lumen_canvas.js',
     "      case 'Dialog':\n        rr(ctx, x, y, w, h, 16 * S, WHITE, LINE);",
     "      case 'Dialog':\n        if (b.mask) { ctx.fillStyle = MASK_FILL; ctx.fillRect(0, 0, 8e3, 8e3); }\n        rr(ctx, x, y, w, h, 16 * S, WHITE, LINE);",
     'check_api 31g'),
    ('MUT-5', 'canvas 的 under() 只判直接父（depth≥2 漏）',
     ROOT / 'assets' / 'render' / 'lumen_canvas.js',
     '    const under = (b) => {\n      let p = b.parent, guard = 0;\n      while (p && guard++ < 64) {\n        if (ids.has(p)) return true;\n        const a = idx.get(p);\n        if (!a) return false;\n        p = a.parent;\n      }\n      return false;\n    };',
     '    const under = (b) => ids.has(b.parent || "");',
     'check_api 31i'),
    ('MUT-6', 'Pillow mask_split 恒返回 None（不遮罩）',
     ROOT / 'tools' / 'paint_layout.py',
     '    ids = {b["id"] for b in boxes if b.get("mask") is True and b.get("vis") is not False}',
     '    ids = set()',
     'check_paint P48'),
    ('MUT-7', 'Pillow 顺序反：先画 Dialog 子树再铺遮罩',
     ROOT / 'tools' / 'paint_layout.py',
     '    groups = [boxes] if split is None else [split[0], split[1]]',
     '    groups = [boxes] if split is None else [split[1], split[0]]',
     'check_paint P49/P51'),
    ('MUT-8', 'Pillow alpha 改成 0.9（两侧不同值）',
     ROOT / 'tools' / 'paint_layout.py',
     'MASK_ALPHA = 0.45', 'MASK_ALPHA = 0.9', 'check_api 31h'),
    ('MUT-9', 'Pillow 遮罩色改成纯黑（与 canvas 不同值）',
     ROOT / 'tools' / 'paint_layout.py',
     'MASK_INK = (17, 24, 39)', 'MASK_INK = (0, 0, 0)', 'check_api 31h'),
    ('MUT-10', 'canvas 的 maskSplit 只看自己（不判后代）',
     ROOT / 'assets' / 'render' / 'lumen_canvas.js',
     'boxes.forEach(b => { (ids.has(b.id) || under(b) ? inner : outer).push(b); });',
     'boxes.forEach(b => { (ids.has(b.id) ? inner : outer).push(b); });',
     'check_api 31g'),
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
    m = re.search(r'Total tests: (\d+), passed: (\d+), failed: (\d+)', out)
    return r.returncode, out, (m.groups() if m else None)


def gate_paint():
    r = subprocess.run([sys.executable, 'tools/check_paint.py'], cwd=str(ROOT),
                       capture_output=True, text=True, encoding='utf-8', errors='replace')
    out = (r.stdout or '') + (r.stderr or '')
    red = re.findall(r'^\[FAIL\] (.+)$', out, re.M)
    return r.returncode, out, red


def api_red(out):
    return re.findall(r'^FAIL (.+)$', out, re.M)


caught = missed = 0
results = []
only = [a for a in sys.argv[1:] if not a.startswith('--')]
for name, desc, path, old, new, target in MUTS:
    if only and not any(o in name for o in only):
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
            results.append((name, desc, 'BUILD_FAIL', target, err.strip().splitlines()[-1:] and err.strip().splitlines()[-1] or ''))
            print(f'{name} BUILD_FAIL —— 变异体编译不过，不算 CAUGHT')
        else:
            rc_api, out_api = gate_api()
            red_api = api_red(out_api)
            rc_t, out_t, tot = gate_tests()
            fails_t = re.findall(r'failed: (.+)$', out_t, re.M)
            rc_p, out_p, red_p = gate_paint()
            red = red_api + [f'test:{x}' for x in re.findall(r'\] test .+?\("(.+?)"\) failed', out_t)]
            red += [f'paint:{x}' for x in red_p]
            hit = len(red) > 0
            if hit:
                caught += 1
                print(f'{name} CAUGHT —— {desc}（红 {len(red)} 行：{red[0][:60]}）')
            else:
                missed += 1
                print(f'{name} MISS —— {desc}（一条都没红）')
            results.append((name, desc, 'CAUGHT' if hit else 'MISS', target, '; '.join(red[:3])))
    finally:
        path.write_text(src, encoding='utf-8')

# 回滚后重建，确保工作区回到干净可跑状态
okb, err = rebuild_js()
print('\n回滚后重建：', 'OK' if okb else ('FAIL ' + err[-200:]))

print(f'\n=== {caught} CAUGHT / {missed} MISS / {len(MUTS)} 条 ===')
Path(ROOT / '.csiv' / 'mut_m2w_result.json').write_text(
    json.dumps([{'name': n, 'desc': d, 'result': r, 'target': t, 'red': rd} for n, d, r, t, rd in results],
               ensure_ascii=False, indent=1), encoding='utf-8')
