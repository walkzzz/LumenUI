# -*- coding: utf-8 -*-
import json
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
doc = json.loads((ROOT / '.csiv' / 'en_tones_boxes.json').read_text(encoding='utf-8'))
by = {b['id']: b for b in doc['boxes']}
for k in ('lt_two', 'lt_one'):
    print(k, by.get(k))
im = Image.open(ROOT / 'assets' / 'render' / 'enabled_pillow.png').convert('RGB')
print('img', im.size)
b = by['lt_two']
x, y, w, h = b['x'], b['y'], b['w'], b['h']
MUTED_INK = (107, 114, 128)


def near(c, want, tol=40):
    return all(abs(c[i] - want[i]) <= tol for i in range(3))


for y0, y1 in ((0, 12), (12, 24), (24, 36), (36, 48), (48, h)):
    n = 0
    for yy in range(int((y + y0) * 2), int((y + min(y1, h)) * 2)):
        for xx in range(x * 2, (x + w) * 2):
            if near(im.getpixel((xx, yy)), MUTED_INK):
                n += 1
    print(f'band {y0}-{y1}: gray={n}')

# 右 60 逻辑 px 内的颜色直方
from collections import Counter
c = Counter()
for yy in range(int(y * 2), int((y + h) * 2)):
    for xx in range(int((x + w - 60) * 2), int((x + w) * 2)):
        c[im.getpixel((xx, yy))] += 1
print('right60 top:', c.most_common(6))
