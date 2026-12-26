# -*- coding: utf-8 -*-
"""M2-P 第 6 步：check_paint 加 Slider 三态像素断言（25 → 32 项）。"""
import io

p = r"D:\forMoonbit365\LumenUI\tools\check_paint.py"
s = io.open(p, encoding="utf-8").read()

OLD_SRC = """    'Badge { id: "bd_def", parent_id: "root", text: "3" }',
    'Badge { id: "bd_pri", parent_id: "root", text: "3", tone: Primary }',
]"""
NEW_SRC = """    'Badge { id: "bd_def", parent_id: "root", text: "3" }',
    'Badge { id: "bd_pri", parent_id: "root", text: "3", tone: Primary }',
    # M2-P：滑块三态（0 / 50 / 100）——原来拇指写死在 x + w/2，三态画出来一模一样。
    # 判据的关键是「中点灰不灰」：value:0 时中点必须是空槽（MUTED），value:50 才是主色。
    'Slider { id: "sl_0", parent_id: "root", value: 0 }',
    'Slider { id: "sl_50", parent_id: "root", value: 50 }',
    'Slider { id: "sl_100", parent_id: "root", value: 100 }',
]"""
assert OLD_SRC in s
s = s.replace(OLD_SRC, NEW_SRC, 1)

OLD_T = """        ("Badge 缺省是 #ef4444 红", near(px("bd_def", 5, 5), TONE["danger"])),
        ("Badge tone:Primary 是主色", near(px("bd_pri", 5, 5), TONE["primary"])),
    ]"""
NEW_T = """        ("Badge 缺省是 #ef4444 红", near(px("bd_def", 5, 5), TONE["danger"])),
        ("Badge tone:Primary 是主色", near(px("bd_pri", 5, 5), TONE["primary"])),
        # M2-P：滑块位置真被读。三条断言合起来才是「看得出区别」：
        #   ① value:0 的中点必须是空槽——若拇指还写死在中点，这条立刻红；
        #   ② value:0 的左端是拇指（主色圆点）；
        #   ③ value:100 的右端 95% 处已被走过（主色），左段也是主色。
        ("Slider value:0 中点仍是空槽", near(pxp("sl_0", 0.5), MUTED)),
        ("Slider value:0 中点不是主色", not near(pxp("sl_0", 0.5), PRIMARY, 60)),
        ("Slider value:0 拇指在左端", near(px("sl_0", 4, 16), PRIMARY)),
        ("Slider value:50 中点是主色（拇指在这）", near(pxp("sl_50", 0.5), PRIMARY)),
        ("Slider value:50 左段是主色", near(pxp("sl_50", 0.2), PRIMARY)),
        ("Slider value:50 右段仍是空槽", near(pxp("sl_50", 0.8), MUTED)),
        ("Slider value:100 右端 95% 处是主色", near(pxp("sl_100", 0.95), PRIMARY)),
        ("Slider value:100 左段也是主色", near(pxp("sl_100", 0.2), PRIMARY)),
    ]"""
assert OLD_T in s
s = s.replace(OLD_T, NEW_T, 1)

io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("check_paint：Slider 三态 + 8 项断言")
