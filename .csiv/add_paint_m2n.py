# -*- coding: utf-8 -*-
"""M2-N：check_paint 加 ProgressBar 5 项（像素级比例断言）+ .gitignore 收 _en_boxes.cjs。"""
import io

P = r"D:\forMoonbit365\LumenUI\tools\check_paint.py"
s = io.open(P, encoding="utf-8").read()

# 1. SRC 加三个进度条
OLD_S = """    'Switch { id: "sw_off", parent_id: "root", label: "关着", on: false }',
])"""
NEW_S = """    'Switch { id: "sw_off", parent_id: "root", label: "关着", on: false }',
    # M2-N：进度条三态（0% / 40% / 100%）——原来这里写死 4 成，三态画出来一模一样
    'ProgressBar { id: "pg_0", parent_id: "root", value: 0, total: 100 }',
    'ProgressBar { id: "pg_40", parent_id: "root", value: 40, total: 100 }',
    'ProgressBar { id: "pg_100", parent_id: "root", value: 100, total: 100 }',
])"""
assert OLD_S in s
s = s.replace(OLD_S, NEW_S, 1)

# 2. MUTED 常量
OLD_C = 'TRACK_OFF = (203, 213, 225)  # 关态轨道色，与 lumen_canvas.js 的 LINE 同值'
NEW_C = OLD_C + '\nMUTED = (229, 231, 235)         # 进度条空槽色，与 lumen_canvas.js 的 MUTED 同值'
assert OLD_C in s
s = s.replace(OLD_C, NEW_C, 1)

# 3. 采样函数（按宽度比例取点，不用固定偏移）
OLD_H = """    checks = ["""
NEW_H = """    def pxp(box_id, frac):
        \"\"\"按槽宽比例取点——进度条的比例断言不能用固定偏移，否则改宽度就失效。\"\"\"
        b = by[box_id]
        return im.getpixel((int((b["x"] + b["w"] * frac) * 2), int((b["y"] + b["h"] / 2) * 2)))

    checks = ["""
assert OLD_H in s
s = s.replace(OLD_H, NEW_H, 1)

# 4. 追加断言
OLD_E = """        ("Switch 关着圆钮在左", near(px("sw_off", 8, 16), WHITE, 20)),
    ]"""
NEW_E = """        ("Switch 关着圆钮在左", near(px("sw_off", 8, 16), WHITE, 20)),
        # M2-N：进度条比例真被读——三态必须画成三种宽度。
        #   采样点按槽宽比例取（0.2 / 0.8 / 0.95），固定偏移会让这条断言随布局失效。
        ("ProgressBar 0% 全灰", near(pxp("pg_0", 0.5), MUTED)),
        ("ProgressBar 40% 左段是主色", near(pxp("pg_40", 0.2), PRIMARY)),
        ("ProgressBar 40% 右段仍是灰", near(pxp("pg_40", 0.8), MUTED)),
        ("ProgressBar 40% 右段不是主色", not near(pxp("pg_40", 0.8), PRIMARY, 60)),
        ("ProgressBar 100% 右端是主色", near(pxp("pg_100", 0.95), PRIMARY)),
    ]"""
assert OLD_E in s
s = s.replace(OLD_E, NEW_E, 1)

io.open(P, "w", encoding="utf-8", newline="\n").write(s)
print("check_paint.py 加 5 项")

G = r"D:\forMoonbit365\LumenUI\.gitignore"
g = io.open(G, encoding="utf-8").read()
add = "\n# check_paint 每次运行的临时盒表脚本（运行时生成，不入库）\n.csiv/_en_boxes.cjs\n"
if "_en_boxes.cjs" not in g:
    if not g.endswith("\n"):
        g += "\n"
    io.open(G, "w", encoding="utf-8", newline="\n").write(g + add)
    print(".gitignore 收 _en_boxes.cjs")
