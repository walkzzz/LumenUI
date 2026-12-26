"""M2-W 像素实验：mask 到底有没有落到 Pillow 画布上。"""
import json, io, sys
sys.path.insert(0, r'D:\forMoonbit365\LumenUI\tools')
import paint_layout as P

path = r'D:\forMoonbit365\LumenUI\assets\render\layout_05_dialog.json'
doc = json.load(io.open(path, encoding='utf-8'))

on = doc
off = json.loads(json.dumps(doc))
for b in off['boxes']:
    b['mask'] = False

a = P.render(on)
b = P.render(off)
print('尺寸', a.size, b.size)

S = P.SCALE
# 屏幕 360x136；confirm 在 (20,7)-(340,129)
pts = [
    ('遮罩下·背景左下', 100, 132),
    ('遮罩下·Dialog 外左侧', 8, 70),
    ('Dialog 内·白底', 45, 20),
    ('Dialog 内·标题带', 30, 15),
]
for name, x, y in pts:
    pa = a.getpixel((x * S, y * S))
    pb = b.getpixel((x * S, y * S))
    d = max(abs(pa[i] - pb[i]) for i in range(3))
    print(f'{name:22} mask版={pa}  非mask={pb}  最大差={d}')

# 整图差异面积
import itertools
w, h = a.size
diff = 0
tot = 0
for yy in range(0, h, 3):
    for xx in range(0, w, 3):
        tot += 1
        if a.getpixel((xx, yy)) != b.getpixel((xx, yy)):
            diff += 1
print(f'采样 {tot} 点，不同 {diff} 点（{diff/tot:.1%}）')
a.save(r'D:\forMoonbit365\LumenUI\.csiv\pix_m2w_on.png')
b.save(r'D:\forMoonbit365\LumenUI\.csiv\pix_m2w_off.png')
