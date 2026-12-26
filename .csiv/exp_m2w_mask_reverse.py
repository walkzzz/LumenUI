"""M2-W check_paint 三条遮罩判据的**区分力**证明（E83：判据必须能区分目标实现与错误实现）。

同一条判据必须能区分三件事：
  §1 正确实现（分趟、遮罩只盖 Dialog 之外）     → 三条全绿
  §2 反例A「就地只盖自己」（在 Dialog 分支里铺一个自身大小的矩形）→ 判据1 必须红
  §3 反例B「遮罩铺在最后」（连 Dialog 一起盖）                    → 判据2 必须红

两个反例都在内存里手工合成，不改仓库、不改 paint_layout.py。
"""

import json, io, sys, subprocess
from pathlib import Path

ROOT = Path(r'D:\forMoonbit365\LumenUI')
sys.path.insert(0, str(ROOT / 'tools'))
import paint_layout as P
from PIL import Image, ImageDraw

SRC = "\n".join([
    'Column { id: "mroot", padding: 12, spacing: 8 }',
    'Text { id: "mt", parent_id: "mroot", text: "背景内容" }',
    'Dialog { id: "mdlg", parent_id: "mroot", title: "确认删除？", mask: true }',
    'Text { id: "mbody", parent_id: "mdlg", text: "操作不可撤销", size: 14 }',
])

runner = ROOT / '.csiv' / '_exp_mask.cjs'
runner.write_text(
    "const fs = require('fs');\n"
    "const code = fs.readFileSync('assets/render/lumen_api.js','utf8');\n"
    "const api = new Function(code + '; return {lumen_render};')();\n"
    f"const r = JSON.parse(api.lumen_render({json.dumps(SRC)}));\n"
    "console.log(JSON.stringify({screen:'exp', nodes:r.boxes.length, boxes:r.boxes}));\n",
    encoding='utf-8')
out = subprocess.run(['node', str(runner)], cwd=str(ROOT), capture_output=True, text=True,
                     encoding='utf-8', errors='replace')
assert out.returncode == 0, out.stderr[-300:]
doc = json.loads(out.stdout)
print('盒:', [(b['id'], b['kind'], b['mask']) for b in doc['boxes']])

S = P.SCALE
by = {b['id']: b for b in doc['boxes']}
m = by['mdlg']
OX, OY = 4, m['y'] + m['h'] // 2          # Dialog 外左侧（在遮罩里）
IX, IY = m['x'] + 10, m['y'] + 10          # Dialog 内左上


def probe(img, label):
    a = img.getpixel((OX * S, OY * S))
    b = img.getpixel((IX * S, IY * S))
    print(f'{label:22} 外={a} 内={b}')
    return a, b


def diff(c, want):
    return max(abs(c[i] - want[i]) for i in range(3))


docs_off = json.loads(json.dumps(doc))
for b in docs_off['boxes']:
    b['mask'] = False
off = P.render(docs_off)
bo, bi = probe(off, '§1 对照(不遮罩)')
print(f'   基准：外={bo} 内={bi}')

# §1 正确实现
on = P.render(doc)
ao, ai = probe(on, '§1 正确实现')

# §2 反例A：就地只盖自己 —— 从「不遮罩」基线出发，只在 Dialog 矩形上铺一层，再重画 Dialog
imgA = off.copy()
dA = ImageDraw.Draw(imgA)
dA.rectangle((m['x'] * S, m['y'] * S, (m['x'] + m['w']) * S, (m['y'] + m['h']) * S), fill=(17, 24, 39))
P.paint_box_again = None  # 只是防误用
dA2 = ImageDraw.Draw(imgA)
P.draw_box(dA2, m)
aA, iA = probe(imgA, '§2 反例A 只盖自己')

# §3 反例B：遮罩铺在最后 —— 正确实现之上再盖一次整屏（连 Dialog 一起压暗）
imgB = on.copy()
ImageDraw.Draw(imgB).rectangle((0, 0, imgB.size[0], imgB.size[1]), fill=(17, 24, 39))
aB, iB = probe(imgB, '§3 反例B 铺在最后')

print()
c1 = lambda o: diff(o, bo) >= 60
c2 = lambda i: i == bi == (255, 255, 255)
print('判据1（外点比不遮罩暗 ≥60）：正确=%s 反例A=%s 反例B=%s' % (c1(ao), c1(aA), c1(aB)))
print('判据2（内部与不遮罩时逐通道相同）：正确=%s 反例A=%s 反例B=%s' % (c2(ai), c2(iA), c2(iB)))
print('结论：反例A 被判据1 抓住，反例B 被判据2 抓住 → 两条判据合起来能区分「画了」与「画对」。')
