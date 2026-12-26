# -*- coding: utf-8 -*-
"""M2-O：check_paint 加 tone 像素断言（17 -> 25 项）。"""
import io

P = r"D:\forMoonbit365\LumenUI\tools\check_paint.py"
s = io.open(P, encoding="utf-8").read()

# 1) 屏里加 tone 用例
OLD = """    'ProgressBar { id: "pg_100", parent_id: "root", value: 100, total: 100 }',
])"""
NEW = """    'ProgressBar { id: "pg_100", parent_id: "root", value: 100, total: 100 }',
    # M2-O：tone 真改了像素——同一比例、三种颜色角色 + 槽必须仍是灰。
    # 槽色是判「tone 有没有越界刷到整条」的唯一杠杆：tone: Neutral 若把槽也刷灰，
    # 这里 40% 的右段会和左段同色，进度就看不出来了。
    'ProgressBar { id: "pg_danger", parent_id: "root", value: 40, total: 100, tone: Danger }',
    'ProgressBar { id: "pg_warn", parent_id: "root", value: 40, total: 100, tone: Warning }',
    'ProgressBar { id: "pg_neutral", parent_id: "root", value: 40, total: 100, tone: Neutral }',
    'Badge { id: "bd_def", parent_id: "root", text: "3" }',
    'Badge { id: "bd_pri", parent_id: "root", text: "3", tone: Primary }',
])"""
assert OLD in s
s = s.replace(OLD, NEW)

# 2) 色值常量
OLD2 = """MUTED = (229, 231, 235)         # 进度条空槽色，与 lumen_canvas.js 的 MUTED 同值"""
NEW2 = """MUTED = (229, 231, 235)         # 进度条空槽色，与 lumen_canvas.js 的 MUTED 同值
# M2-O：tone4 的颜色角色。**必须与 paint_layout.py 的 TONE 和 lumen_canvas.js 的 TONE 同值**；
# check_api 的 23f 会逐值比对两侧，这里只是把同样四个值抄一份给像素断言用。
TONE = {
    "primary": (37, 99, 235),
    "neutral": (107, 114, 128),
    "warning": (245, 158, 11),
    "danger": (239, 68, 68),
}"""
assert OLD2 in s
s = s.replace(OLD2, NEW2)

# 3) 断言
OLD3 = """        ("ProgressBar 100% 右端是主色", near(pxp("pg_100", 0.95), PRIMARY)),
    ]"""
NEW3 = """        ("ProgressBar 100% 右端是主色", near(pxp("pg_100", 0.95), PRIMARY)),
        # M2-O：tone 真上色——同一比例（40%）、三种角色三个颜色。
        ("ProgressBar tone:Danger 填充是红", near(pxp("pg_danger", 0.2), TONE["danger"])),
        ("ProgressBar tone:Warning 填充是琥珀", near(pxp("pg_warn", 0.2), TONE["warning"])),
        ("ProgressBar tone:Neutral 填充是灰蓝", near(pxp("pg_neutral", 0.2), TONE["neutral"])),
        # 槽不随 tone 变：三种角色在 80% 处都还是 MUTED。
        # tone:Neutral 的填充(107,114,128)与槽(229,231,235)差得够远，不会互相冒充。
        ("ProgressBar tone:Danger 槽仍灰", near(pxp("pg_danger", 0.8), MUTED)),
        ("ProgressBar tone:Neutral 槽仍灰", near(pxp("pg_neutral", 0.8), MUTED)),
        ("ProgressBar tone:Neutral 槽不是填充色", not near(pxp("pg_neutral", 0.8), TONE["neutral"], 40)),
        # Badge：缺省必须是改动前那个红（#ef4444），tone:Primary 才变蓝
        ("Badge 缺省是 #ef4444 红", near(px("bd_def", 5, 5), TONE["danger"])),
        ("Badge tone:Primary 是主色", near(px("bd_pri", 5, 5), TONE["primary"])),
    ]"""
assert OLD3 in s
s = s.replace(OLD3, NEW3)

io.open(P, "w", encoding="utf-8", newline="\n").write(s)
print("check_paint 已加 8 项（17 -> 25）")
