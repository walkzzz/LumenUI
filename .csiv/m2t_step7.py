# -*- coding: utf-8 -*-
"""M2-T：check_paint 加 4 个 Image 盒 + 4 条像素断言（43 → 47 项）。

为什么这 4 条能区分：
- `MUTED`(229,231,235) 与 `WHITE`(255,255,255) 只差 26，`NEAR_TOL=26` 会把两者判成同一个，
  所以这里**用精确比较**，`PAGE`(248,250,252) 才不会和 `MUTED` 混。
- `contain` 与「铺满」的差异落在**左侧留白**上：铺满在 x+6 有填充，contain 在 x+6 是页面底色、
  在中央 x+100 才有填充。两个位置都断言，才不是「只看一边」。
- 圆角钳位用 40×40 小框 + `radius: 128`：钳到 20 = 半边长 → 变成圆，四角必须露出页面底色；
  对照 `radius: 0`（直角）在同样的角上必须是填充色。两条一起才排掉「半径参数根本没生效」。
"""
import io

P = "tools/check_paint.py"
s = io.open(P, encoding="utf-8").read()

# 1) SRC 追加 4 个 Image 盒
old_src = """    'Text { id: "tx_bold", parent_id: "root", text: "红字价签", size: 22, weight: 700 }',
])"""
new_src = """    'Text { id: "tx_bold", parent_id: "root", text: "红字价签", size: 22, weight: 700 }',
    # M2-T：`fit` 与 `radius` 的像素侧。四份对照才排得掉三种误判：
    #   im_full（不写 fit = 铺满） vs im_cont（contain 缩进居中）→ 左侧留白的有/无；
    #   im_sq0（radius: 0 直角） vs im_sq128（radius: 128 钳成圆）→ 同一个角上的填充/留白。
    'Image { id: "im_full", parent_id: "root", src: "a.png", width: Px(200), height: Px(120) }',
    'Image { id: "im_cont", parent_id: "root", src: "a.png", width: Px(200), height: Px(120), fit: Contain }',
    'Image { id: "im_sq0", parent_id: "root", src: "a.png", width: Px(40), height: Px(40), radius: 0 }',
    'Image { id: "im_sq128", parent_id: "root", src: "a.png", width: Px(40), height: Px(40), radius: 128 }',
])"""
assert s.count(old_src) == 1, "SRC 锚点命中 %d 次" % s.count(old_src)
s = s.replace(old_src, new_src)

# 2) 常量 PAGE
old_ink = 'INK = (17, 24, 39)'
new_ink = '''INK = (17, 24, 39)
# M2-T：页面底色（Image 的 contain 留白与圆角外侧都露出它），与 paint_layout.py 的 PAGE 同值。
# 注意 MUTED 与 WHITE 只差 26，`NEAR_TOL=26` 会把两者判成同一个——Image 的四条断言必须用精确比较。
PAGE = (248, 250, 252)'''
assert s.count(old_ink) == 1
s = s.replace(old_ink, new_ink)

# 3) 四条断言：插在 tx 三条之后
old_checks = """         ink_band("tx_bold", 4, 34, INK) >= ink_band("tx_plain", 4, 34, INK) * 1.15),"""
new_checks = """         ink_band("tx_bold", 4, 34, INK) >= ink_band("tx_plain", 4, 34, INK) * 1.15),
        # M2-T：`fit` / `radius` 的像素事实（精确比较，理由见文件头的说明）。
        ("Image 铺满：左边缘有填充", px("im_full", 6, 60) == MUTED),
        ("Image contain：左边缘留白、中央有填充",
         px("im_cont", 6, 60) == PAGE and px("im_cont", 100, 60) == MUTED),
        ("Image radius:0 直角：角上是填充", px("im_sq0", 2, 2) == MUTED),
        ("Image radius:128 钳成圆：角上留白", px("im_sq128", 2, 2) == PAGE),"""
assert s.count(old_checks) == 1, "checks 锚点命中 %d 次" % s.count(old_checks)
s = s.replace(old_checks, new_checks)

io.open(P, "w", encoding="utf-8", newline="\n").write(s)
print("check_paint 已加 4 盒 + 4 条断言")
