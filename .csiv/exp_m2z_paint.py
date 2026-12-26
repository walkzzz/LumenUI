# M2-Z：Pillow 侧实测——Tabs 的槽位分隔与活动指示条。
# 跑法：cd .csiv && python exp_m2z_paint.py
import json, subprocess, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'tools'))
import paint_layout as P

HERE = os.path.dirname(os.path.abspath(__file__))
API = os.path.join(HERE, '..', 'assets', 'render', 'lumen_api.js')
CJS = os.path.join(HERE, '_m2z_render.cjs')
with open(CJS, 'w', encoding='utf-8') as f:
    f.write('''
const fs = require('fs');
const api = new Function(fs.readFileSync(process.argv[2], 'utf8') +
  '; return { lumen_render };')();
const src = fs.readFileSync(0, 'utf8');
process.stdout.write(api.lumen_render(src));
''')

def render(extra, width=360):
    src = ('Column { id: "root", width: ' + str(width) + ', padding: 0, spacing: 0 }\n'
           'Tabs { id: "bar", parent_id: "root"' + extra + ' }\n')
    out = subprocess.run(['node', CJS, API], input=src, capture_output=True, text=True, encoding='utf-8')
    if out.returncode != 0:
        raise RuntimeError(out.stderr)
    return json.loads(out.stdout)

def tabs_box(doc):
    return [b for b in doc['boxes'] if b['kind'] == 'Tabs'][0]

S = P.SCALE

def probe(extra, width=360, tag=None, name=None):
    doc = render(extra, width)
    b = tabs_box(doc)
    img = P.render(doc)
    px = img.load()
    x0, y0, w, h = b['x'], b['y'], b['w'], b['h']
    # 指示条带：盒底部 2*S 高
    band = [(cx, cy) for cy in range(y0 * S + (h - 2) * S, y0 * S + h * S)
            for cx in range(x0 * S, (x0 + w) * S) if px[cx, cy] == P.PRIMARY]
    # 分隔线：盒中部 2 行扫描（避开基线与上下留白）
    cy0 = y0 * S + 12 * S
    cols = sorted({cx for cy in range(cy0, cy0 + 2)
                   for cx in range(x0 * S, (x0 + w) * S) if px[cx, cy] == P.MUTED})
    # 把连续列并成「线簇」，得到线的条数
    clusters = 0
    prev = -9
    for c in cols:
        if c - prev > 1:
            clusters += 1
        prev = c
    print(f'  {name:22s} box=[{b["x"]},{b["y"]},{b["w"]},{b["h"]}] tabs={b["tabs"]} tab={b["tab"]}')
    if band:
        lox = min(p[0] for p in band); hix = max(p[0] for p in band)
        print(f'  {"":22s} 指示条 {len(band):5d}px x∈[{lox},{hix}]  宽={hix-lox+1}px'
              f'  格子 [{(w*b["tab"])//b["tabs"]*S if b["tabs"]>0 else 0}, '
              f'{((w*(b["tab"]+1))//b["tabs"])*S-1 if b["tabs"]>0 else 0}]')
    else:
        print(f'  {"":22s} 指示条     0px（只有基线）')
    print(f'  {"":22s} 分隔线 {clusters} 条（列 {cols[:6]}{"…" if len(cols) > 6 else ""}）')
    if tag:
        img.save(os.path.join(HERE, f'_m2z_{tag}.png'))
    return b, img, clusters, band

print('=== A. 六种形态 ===')
probe('', tag='none', name='不写')
probe(', count: 4, active: 0', tag='c4a0', name='count:4 active:0')
probe(', count: 4, active: 3', tag='c4a3', name='count:4 active:3')
probe(', count: 1', tag='c1', name='count:1')
probe(', count: 4', name='count:4 不写 active')
probe(', count: 2, active: 1', tag='c2a1', name='count:2 active:1')

print('\n=== B. 抽稀（窄屏，阈值 4*SCALE=8px）===')
for width, n in [(360, 32), (96, 32), (96, 16), (200, 32), (64, 32)]:
    b, img, cl, band = probe(f', count: {n}', width=width, name=f'w={width} count={n}')
    print(f'  {"":22s} 格宽={b["w"]/n:.2f}px → 分隔线 {cl} 条（应有 {n-1} 条）'
          f'{"  ← 抽稀生效" if cl < n - 1 else ""}')
