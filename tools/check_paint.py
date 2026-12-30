"""绘制层两侧同表（M2-J 新增，门禁第 7 道）。

为什么需要它：`assets/render/lumen_canvas.js`（真渲染）与 `tools/paint_layout.py`
（Pillow 替身）是两份独立实现、同一张色表。历史上它们靠「看着差不多」对齐，
而本段新增的禁用态是**优先级判断**（`en === false` 早返回，压在 tone 分派之前）——
这种判断只要一侧漏改，就会静默漂移：JS 灰了、Pillow 还红着，而两边各自的
单元用例都是绿的（它们只测自己那一侧）。

所以这里不看代码、看**像素**：同一份盒表，两侧都必须给出同一个颜色。
  1. 用 lumen_render 生成含「可用的 Danger / 禁用的 Danger」的盒表
  2. Pillow 画出来，读像素断言底色
  3. 禁用优先于色调：禁用的 Danger 必须是灰（241,245,249），不许还是红

退出码：0 = 同表；3 = 漂移（并点名是哪一侧的哪个盒）
"""

import json
import math
import subprocess
import sys
from collections import Counter
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
CSIV = ROOT / ".csiv"
BOXJSON = CSIV / "en_tones_boxes.json"
PNG = ROOT / "assets" / "render" / "enabled_pillow.png"

SRC = "\n".join([
    'Column { id: "root", spacing: 10, padding: 16 }',
    'Row { id: "r_dan", parent_id: "root", spacing: 8 }',
    'Button { id: "dan_on", parent_id: "r_dan", label: "删除", variant: Danger }',
    'Button { id: "dan_off", parent_id: "r_dan", label: "删除·禁用", variant: Danger, enabled: false }',
    'Row { id: "r_pri", parent_id: "root", spacing: 8 }',
    'Button { id: "pri_on", parent_id: "r_pri", label: "提交" }',
    'Button { id: "pri_off", parent_id: "r_pri", label: "提交·禁用", enabled: false }',
    # M2-K：开关态四态（Checkbox 勾/空 × Switch 开/关）
    'Checkbox { id: "cb_on", parent_id: "root", label: "勾上", checked: true }',
    'Checkbox { id: "cb_off", parent_id: "root", label: "没勾", checked: false }',
    'Switch { id: "sw_on", parent_id: "root", label: "开着", on: true }',
    'Switch { id: "sw_off", parent_id: "root", label: "关着", on: false }',
    # M2-N：进度条三态（0% / 40% / 100%）——原来这里写死 4 成，三态画出来一模一样
    'ProgressBar { id: "pg_0", parent_id: "root", value: 0, total: 100 }',
    'ProgressBar { id: "pg_40", parent_id: "root", value: 40, total: 100 }',
    'ProgressBar { id: "pg_100", parent_id: "root", value: 100, total: 100 }',
    # M2-O：tone 真改了像素——同一比例、三种颜色角色 + 槽必须仍是灰。
    # 槽色是判「tone 有没有越界刷到整条」的唯一杠杆：tone: Neutral 若把槽也刷灰，
    # 这里 40% 的右段会和左段同色，进度就看不出来了。
    'ProgressBar { id: "pg_danger", parent_id: "root", value: 40, total: 100, tone: Danger }',
    'ProgressBar { id: "pg_warn", parent_id: "root", value: 40, total: 100, tone: Warning }',
    'ProgressBar { id: "pg_neutral", parent_id: "root", value: 40, total: 100, tone: Neutral }',
    'Badge { id: "bd_def", parent_id: "root", text: "3" }',
    'Badge { id: "bd_pri", parent_id: "root", text: "3", tone: Primary }',
    # M2-P：滑块三态（0 / 50 / 100）——原来拇指写死在 x + w/2，三态画出来一模一样。
    # 判据的关键是「中点灰不灰」：value:0 时中点必须是空槽（MUTED），value:50 才是主色。
    'Slider { id: "sl_0", parent_id: "root", value: 0 }',
    'Slider { id: "sl_50", parent_id: "root", value: 50 }',
    'Slider { id: "sl_100", parent_id: "root", value: 100 }',
    # M2-Q：拖动吸附后的最终态。`step: 5` + value 70 是 `drag=…:72x` 吸附的**产物**——
    # 钉它等于钉「库算出来的刻度值真的被画到了正确位置」，而不只是「state 里数字变了」。
    # 70% 处必须是主色（已走过段 + 拇指），85% 处仍是空槽。
    'Slider { id: "sl_snap", parent_id: "root", value: 70, step: 5 }',
    # M2-P（跨语言舍入）：宽度**奇数**的进度条，prog=250 正好卡在 .5。
    #     为什么是 250 不是 500：Pillow 侧的 `w` 已乘 SCALE（41→82），
    #     82*500/1000 = 41 是整数，分歧不出现；82*250/1000 = 20.5 才是分歧点
    #     （JS Math.round → 21，Python round() 银行家舍入 → 20）。这一条专为 E79 造。
    'Column { id: "r_odd", parent_id: "root", width: 41 }',
    'ProgressBar { id: "pg_odd", parent_id: "r_odd", value: 25, total: 100 }',
    # M2-R：两行 ListTile。判据不取单点（字形笔画稀疏，取点等于赌某一笔落在哪），
    # 改为「在副行 y 带里数到足够多的次级灰像素」——写死一行的实现数不到。
    'ListTile { id: "lt_two", parent_id: "root", title: "主行", subtitle: "副行", trailing: "尾" }',
    'ListTile { id: "lt_one", parent_id: "root", title: "主行", trailing: "¥ 189" }',
    # M2-S：同样是「文字」，一份红字、一份常规墨色、一份加粗墨色 —— 三份对照才能同时钉住
    # 「色变了」和「只是色变了」，以及「粗字真的是粗的」（笔画更多）而不是「颜色深了一点」。
    'Text { id: "tx_red", parent_id: "root", text: "红字价签", size: 22, weight: 700, color: Rgb(214, 48, 49) }',
    'Text { id: "tx_plain", parent_id: "root", text: "红字价签", size: 22 }',
    'Text { id: "tx_bold", parent_id: "root", text: "红字价签", size: 22, weight: 700 }',
    # M2-T：`fit` 与 `radius` 的像素侧。四份对照才排得掉三种误判：
    #   im_full（不写 fit = 铺满） vs im_cont（contain 缩进居中）→ 左侧留白的有/无；
    #   im_sq0（radius: 0 直角） vs im_sq128（radius: 128 钳成圆）→ 同一个角上的填充/留白。
    'Image { id: "im_full", parent_id: "root", src: "a.png", width: Px(200), height: Px(120) }',
    'Image { id: "im_cont", parent_id: "root", src: "a.png", width: Px(200), height: Px(120), fit: Contain }',
    'Image { id: "im_sq0", parent_id: "root", src: "a.png", width: Px(40), height: Px(40), radius: 0 }',
    'Image { id: "im_sq128", parent_id: "root", src: "a.png", width: Px(40), height: Px(40), radius: 128 }',
])

DIS_BG = (241, 245, 249)   # 必须与 lumen_canvas.js 的 DIS_BG / paint_layout.py 的 DIS_BG 一致
DANGER = (220, 38, 38)
PRIMARY = (37, 99, 235)
TRACK_OFF = (203, 213, 225)  # 关态轨道色，与 lumen_canvas.js 的 LINE 同值
MUTED = (229, 231, 235)         # 进度条空槽色，与 lumen_canvas.js 的 MUTED 同值
# M2-O：tone4 的颜色角色。**必须与 paint_layout.py 的 TONE 和 lumen_canvas.js 的 TONE 同值**；
# check_api 的 23f 会逐值比对两侧，这里只是把同样四个值抄一份给像素断言用。
TONE = {
    "primary": (37, 99, 235),
    "neutral": (107, 114, 128),
    "warning": (245, 158, 11),
    "danger": (239, 68, 68),
}
WHITE = (255, 255, 255)
# M2-R：次级文本色（ListTile 副行 / 尾随），与 paint_layout.py 的 MUTED_INK 同值。
MUTED_INK = (107, 114, 128)
# M2-S：缺省墨色（Text 不写 color 时），与 paint_layout.py 的 INK 同值。
INK = (17, 24, 39)
# M2-T：页面底色（Image 的 contain 留白与圆角外侧都露出它），与 paint_layout.py 的 PAGE 同值。
# 注意 MUTED 与 WHITE 只差 26，`NEAR_TOL=26` 会把两者判成同一个——Image 的四条断言必须用精确比较。
PAGE = (248, 250, 252)

NEAR_TOL = 26


def near(c, want, tol=NEAR_TOL):
    return all(abs(c[i] - want[i]) <= tol for i in range(3))


def main():
    # ---- P0（M2-AJ）：先证明「接下来要画的那份 JS」就是「check_api 判的那份」----
    # 判据实现在 tools/sync_api.py（唯一拷贝入口 + 只读比对），这里只消费它的结论（规则 13①）。
    # 三态：fresh=PASS；stale=FAIL 且 107 项不再跑（副本旧了，后面每条都在赌运气）；
    #       no-build=SKIP，把「本轮没看」写出来，但 107 项照跑（它们本来就是对着副本判的）。
    _p0 = subprocess.run([sys.executable, "tools/sync_api.py", "--check", "--json"],
                         cwd=str(ROOT), capture_output=True, text=True,
                         encoding="utf-8", errors="replace")
    try:
        _p0j = json.loads((((_p0.stdout or "").strip().splitlines()) or ["{}"])[-1])
    except Exception:
        _p0j = {}
    _p0st = _p0j.get("status") or "unknown"
    _p0d = _p0j.get("detail") or {}

    def _p0sig(x):
        return (x["sha256"][:16] + " " + str(x["bytes"]) + "B") if x else "不存在"

    if _p0st == "fresh":
        print("[PASS] P0 api 副本与构建产物一致（" + _p0sig(_p0d.get("src")) + "，两面同一份代码）")
        p0_note = ""
    elif _p0st == "stale":
        print("[FAIL] P0 api 副本落后于构建产物：src=" + _p0sig(_p0d.get("src"))
              + " / dst=" + _p0sig(_p0d.get("dst")) + "（" + str(_p0d.get("why") or "") + "）"
              + "——修法：python tools/sync_api.py --apply")
        print("TOTAL 125 项 未执行（P0 前置红），红 1，skip 0")
        return 3
    else:
        print("[SKIP] P0 api 副本新鲜度未判定：缺构建产物"
              "（本轮没看，不是通过；先 moon build --target js --release）")
        p0_note = "；P0 未判定（无构建产物）"
    runner = CSIV / "_en_boxes.cjs"
    runner.parent.mkdir(parents=True, exist_ok=True)
    runner.write_text(
        "const fs = require('fs');\n"
        "const code = fs.readFileSync('assets/render/lumen_api.js','utf8');\n"
        "const api = new Function(code + '; return {lumen_render};')();\n"
        f"const r = JSON.parse(api.lumen_render({json.dumps(SRC)}));\n"
        f"fs.writeFileSync({json.dumps(str(BOXJSON).replace(chr(92), '/'))},\n"
        "  JSON.stringify({screen:'M2-J 禁用灰化（Pillow 侧）', nodes:r.boxes.length, boxes:r.boxes}, null, 1));\n",
        encoding="utf-8")

    r = subprocess.run(["node", str(runner.relative_to(ROOT))], cwd=str(ROOT),
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        print(f"[FAIL] 取盒表失败：{(r.stderr or '')[-200:]}")
        return 3

    p = subprocess.run([sys.executable, "tools/paint_layout.py", str(BOXJSON), "-o", str(PNG)],
                       cwd=str(ROOT), capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    if p.returncode != 0:
        print(f"[FAIL] Pillow 画布失败：{(p.stderr or p.stdout)[-300:]}")
        return 3

    im = Image.open(PNG).convert("RGB")
    doc = json.loads(BOXJSON.read_text(encoding="utf-8"))
    by = {b["id"]: b for b in doc["boxes"]}
    for need in ("dan_on", "dan_off", "pri_on", "pri_off"):
        if need not in by:
            print(f"[FAIL] 盒表里没有 {need}")
            return 3

    def px(box_id, dx=6, dy=6):
        b = by[box_id]
        return im.getpixel((int((b["x"] + dx) * 2), int((b["y"] + dy) * 2)))

    def pxp(box_id, frac):
        """按槽宽比例取点——进度条的比例断言不能用固定偏移，否则改宽度就失效。"""
        b = by[box_id]
        return im.getpixel((int((b["x"] + b["w"] * frac) * 2), int((b["y"] + b["h"] / 2) * 2)))

    def ink_band(box_id, y0, y1, want, x0=4, x1=None, tol=6):
        """在盒内 [y0,y1) 的横向带里数「接近 want」的像素数。

        文字判据不能只取单点：字形笔画稀疏，取点等于赌某一笔落在哪（改一个字号就全红）。
        数一整个文字带的墨色像素，才是「这一带确实有次级文字」的稳定证据。

        tol 必须收紧到 6：松到 40 时，**墨色字的抗锯齿边缘**会一路过渡经过次级灰
        （MUT-6 实测 MISS——副行改成墨色，边缘像素仍被数成「次级灰」）。
        字形主体内部是精确填充色，边缘才是混合色；只数主体才是「这是灰字」的证据。
        """
        b = by[box_id]
        right = b["w"] - 4 if x1 is None else x1
        n = 0
        for yy in range(int((b["y"] + y0) * 2), int((b["y"] + y1) * 2)):
            for xx in range(int((b["x"] + x0) * 2), int((b["x"] + right) * 2)):
                if near(im.getpixel((xx, yy)), want, tol):
                    n += 1
        return n

    checks = [
        ("可用 Danger 仍是红底", near(px("dan_on"), DANGER)),
        ("禁用 Danger 是灰底", near(px("dan_off"), DIS_BG)),
        ("禁用 Danger 不再是红", not near(px("dan_off"), DANGER, 60)),
        ("可用 Primary 仍是蓝底", near(px("pri_on"), PRIMARY)),
        ("禁用 Primary 是灰底", near(px("pri_off"), DIS_BG)),
        # M2-K：Checkbox 方框 —— 勾上时主色填充，没勾时白底（不是主色）
        #     取左上角内侧 (3,12)：避开白勾（勾线在相对 y 4.5~11.5、x 3.5~12.5 那一带）
        ("Checkbox 勾上是主色填充", near(px("cb_on", 3, 12), PRIMARY)),
        ("Checkbox 没勾不是主色", not near(px("cb_off", 8, 16), PRIMARY, 60)),
        # M2-K：Switch 轨道 —— 开是主色，关是灰。
        #     关态圆钮在左(x+2..x+22)，所以灰轨道要取右端 x+36；开态反之取左端 x+4。
        ("Switch 开着是主色轨道", near(px("sw_on", 4, 16), PRIMARY)),
        ("Switch 关着是灰轨道", near(px("sw_off", 36, 16), TRACK_OFF)),
        ("Switch 关着不是主色", not near(px("sw_off", 36, 16), PRIMARY, 60)),
        # 圆钮位置反过来（开在右、关在左）——这条是「看得出区别」的最终判据
        ("Switch 开着圆钮在右", near(px("sw_on", 28, 16), WHITE, 20)),
        ("Switch 关着圆钮在左", near(px("sw_off", 8, 16), WHITE, 20)),
        # M2-N：进度条比例真被读——三态必须画成三种宽度。
        #   采样点按槽宽比例取（0.2 / 0.8 / 0.95），固定偏移会让这条断言随布局失效。
        ("ProgressBar 0% 全灰", near(pxp("pg_0", 0.5), MUTED)),
        ("ProgressBar 40% 左段是主色", near(pxp("pg_40", 0.2), PRIMARY)),
        ("ProgressBar 40% 右段仍是灰", near(pxp("pg_40", 0.8), MUTED)),
        ("ProgressBar 40% 右段不是主色", not near(pxp("pg_40", 0.8), PRIMARY, 60)),
        ("ProgressBar 100% 右端是主色", near(pxp("pg_100", 0.95), PRIMARY)),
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
        # M2-Q：吸附后的最终态（step:5 + value:70，即 drag 把 72% 吸到 70% 的产物）。
        #   70% 处是主色、85% 处仍是空槽——两条一起才能区分「画到 70%」与「又画回中点」。
        ("Slider 吸附态 value:70 的 70% 处是主色", near(pxp("sl_snap", 0.70), PRIMARY)),
        ("Slider 吸附态 value:70 的 85% 处仍是空槽", near(pxp("sl_snap", 0.85), MUTED)),
        # M2-P（E79 跨语言舍入）：奇数宽度(41) + prog=250 的分歧点。
        #   Pillow 侧 w 已乘 SCALE=2 → 82 像素，82*250/1000 = 20.5。
        #   整数 half-up → pw=21，填充覆盖像素 32..53；银行家舍入 → pw=20，覆盖 32..52。
        #   采样用户坐标 dx=10.5（= 像素 53）是唯一分歧点。
        ("ProgressBar 奇数宽度 prog=250 半像素点(10.5)是主色（half-up）",
         by.get("pg_odd", {}).get("w") == 41 and near(px("pg_odd", 10.5, 16), PRIMARY)),
        ("ProgressBar 奇数宽度 prog=250 左段(5)是主色",
         by.get("pg_odd", {}).get("w") == 41 and near(px("pg_odd", 5, 16), PRIMARY)),
        # M2-R：两行 ListTile。三条合起来才是「副行与尾随真的画出来了」：
        #   ① 有副行的那张，副行主体带（36..50，避开尾随字的上半）里有足够多的次级灰；
        #   ② 没副行的那张，同一带几乎全白——证明 ① 的灰不是从尾随或别处飘来的；
        #   ③ 尾随在右端有灰（左对齐或干脆不画都过不了这一条）。
        # 带区为什么从 30 挪到 36：MUT-6（副行改墨色）实测 MISS——尾随「尾」字的笔画
        # 落进 30..36，把「灰像素 ≥30」凑够了。判据必须能区分目标实现与兜底实现（E83）。
        ("ListTile 副行主体带里有次级灰", ink_band("lt_two", 36, 50, MUTED_INK) >= 30),
        ("ListTile 没副行的同一带几乎全白", ink_band("lt_one", 36, 50, MUTED_INK) <= 4),
        ("ListTile 尾随在右端（右 60px 内有灰）",
         ink_band("lt_two", 6, 34, MUTED_INK, x0=by["lt_two"]["w"] - 60) >= 4),
        # M2-S：文字色与字重（E84 的像素侧）。
        #  ① 红字那张，带里有足够的 (214,48,49) 主体像素；
        #  ② 同样的字不写 color，同一带里几乎没有红 —— 证明 ① 的红不是从别处飘来的；
        #  ③ 同样的字写 weight:700，墨色像素明显多于常规那张 —— 证明「粗」真的落在像素上，
        #     而不是「盒里有个 700、画出来一样」。阈值用相对比较（≥1.15 倍），
        #     因为绝对像素数会随字形变（换一句文案就全红）。
        ("Text 红字带里有红", ink_band("tx_red", 4, 34, (214, 48, 49)) >= 30),
        ("Text 没写 color 的同一带几乎没有红", ink_band("tx_plain", 4, 34, (214, 48, 49)) <= 2),
        ("Text 加粗比常规笔画更多",
         ink_band("tx_bold", 4, 34, INK) >= ink_band("tx_plain", 4, 34, INK) * 1.15),
        # M2-T：`fit` / `radius` 的像素事实（精确比较，理由见文件头的说明）。
        ("Image 铺满：左边缘有填充", px("im_full", 6, 60) == MUTED),
        ("Image contain：左边缘留白、中央有填充",
         px("im_cont", 6, 60) == PAGE and px("im_cont", 100, 60) == MUTED),
        ("Image radius:0 直角：角上是填充", px("im_sq0", 2, 2) == MUTED),
        ("Image radius:128 钳成圆：角上留白", px("im_sq128", 2, 2) == PAGE),
    ]
    # ===== M2-W：`Dialog.mask` 的整屏遮罩（P48–P50）=====
    # 为什么要单独一张图：遮罩会盖住整屏，塞进上面那张长图会把 47 条已有断言全废。
    # 判据必须**成对**：同一份声明只把 `mask` 翻一个布尔，其余一字不改，
    # 这样「变暗」只可能来自遮罩，不可能来自别的东西（控制变量，E70 的纪律）。
    MASK_SRC = "\n".join([
        'Column { id: "mroot", padding: 12, spacing: 8 }',
        'Text { id: "mt", parent_id: "mroot", text: "背景内容" }',
        'Dialog { id: "mdlg", parent_id: "mroot", title: "确认删除？", mask: true }',
        # 刻意多套一层：`mdlg → msub → mbody` 是 depth=2 的后代。
        # 只判「直接子件在遮罩上」是弱判据——沿 parent 链只走一步就能满足它（E93 的反例）。
        'Column { id: "msub", parent_id: "mdlg" }',
        'Text { id: "mbody", parent_id: "msub", text: "操作不可撤销", size: 14 }',
    ])

    def mask_paint(tag, doc_mut=None):
        bj = CSIV / f"mask_boxes_{tag}.json"
        png = CSIV / f"mask_paint_{tag}.png"
        runner2 = CSIV / f"_mask_boxes_{tag}.cjs"
        runner2.write_text(
            "const fs = require('fs');\n"
            "const code = fs.readFileSync('assets/render/lumen_api.js','utf8');\n"
            "const api = new Function(code + '; return {lumen_render};')();\n"
            f"const r = JSON.parse(api.lumen_render({json.dumps(MASK_SRC)}));\n"
            f"fs.writeFileSync({json.dumps(str(bj).replace(chr(92), '/'))},\n"
            "  JSON.stringify({screen:'M2-W mask', nodes:r.boxes.length, boxes:r.boxes}, null, 1));\n",
            encoding="utf-8")
        rr = subprocess.run(["node", str(runner2.relative_to(ROOT))], cwd=str(ROOT),
                            capture_output=True, text=True, encoding="utf-8", errors="replace")
        if rr.returncode != 0:
            raise RuntimeError(f"取盒表失败({tag})：{(rr.stderr or '')[-200:]}")
        d = json.loads(bj.read_text(encoding="utf-8"))
        if doc_mut:
            doc_mut(d)
            bj.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
        pp = subprocess.run([sys.executable, "tools/paint_layout.py", str(bj), "-o", str(png)],
                            cwd=str(ROOT), capture_output=True, text=True,
                            encoding="utf-8", errors="replace")
        if pp.returncode != 0:
            raise RuntimeError(f"Pillow 画布失败({tag})：{(pp.stderr or pp.stdout)[-300:]}")
        return Image.open(png).convert("RGB"), d

    im_on, doc_on = mask_paint("on")
    im_off, doc_off = mask_paint("off", lambda d: [b.update(mask=False) for b in d["boxes"] if b["id"] == "mdlg"])
    mbox = {b["id"]: b for b in doc_on["boxes"]}["mdlg"]
    # 取样点：Dialog 外左侧、垂直取 Dialog 中部（**在遮罩里、不在对话框里**）
    ox, oy = 4, mbox["y"] + mbox["h"] // 2
    # 取样点：Dialog 内左上角内侧（遮罩不许溢进来）
    ix, iy = mbox["x"] + 10, mbox["y"] + 10

    def diff(c, want):
        return max(abs(c[i] - want[i]) for i in range(3))

    on_out = im_on.getpixel((ox * 2, oy * 2))
    off_out = im_off.getpixel((ox * 2, oy * 2))
    on_in = im_on.getpixel((ix * 2, iy * 2))
    off_in = im_off.getpixel((ix * 2, iy * 2))
    # alpha 0.45 对 PAGE(248,250,252) 的理论值约 (144,148,156)，与 PAGE 差 104；
    # 阈值取 60（远大于 NEAR_TOL=26，又留得住「色/alpha 被改小」的余量）
    # 第 4 条：depth=2 的后代也必须浮在遮罩之上——只走一步 parent 的实现会把它压暗。
    msub = {b["id"]: b for b in doc_on["boxes"]}["msub"]

    def ink_in(img, box, want=INK):
        """数盒内精确等于 want 的像素（字形主体是精确填充色，边缘才是混合色）。"""
        n = 0
        for yy in range(box["y"] * 2, (box["y"] + box["h"]) * 2):
            for xx in range(box["x"] * 2, (box["x"] + box["w"]) * 2):
                if img.getpixel((xx, yy)) == want:
                    n += 1
        return n

    ink_on = ink_in(im_on, msub)
    ink_off = ink_in(im_off, msub)
    checks += [
        (f"M2-W 遮罩真盖住了 Dialog 外的背景（{on_out} vs {off_out}）", diff(on_out, off_out) >= 60),
        (f"M2-W 遮罩没有溢进 Dialog 内部（{on_in} vs {off_in}）", on_in == off_in == (255, 255, 255)),
        (f"M2-W 对照组：不遮罩时该点就是底色", diff(off_out, (248, 250, 252)) <= 2),
        (f"M2-W depth=2 的后代浮在遮罩之上（墨色像素 {ink_on} vs {ink_off}）",
         ink_off >= 30 and ink_on == ink_off),
    ]

    # ===== M2-X：`Dialog.closable` 的合成叉（P52–P55）=====
    # 为什么必须用像素判据而不是只看盒字段：盒里有 `kind:"Close"`、`label:"×"` 只证明
    # 「布局层认了这个盒」，证明不了「后端把叉画出来了」。本段第一次跑 check_api 时
    # 28f 抓到 `radius:0`，说明这类「盒对、画错」的分歧真实存在。
    # 判据依旧成对：同一份声明只翻 `closable` 一个布尔（P52 vs P53），
    # 所以「叉出现了」只可能来自 closable，不可能来自别的东西。
    CLOSE_SRC = "\n".join([
        'Column { id: "croot", padding: 12, spacing: 8, width: 360, height: 320 }',
        'Text { id: "cback", parent_id: "croot", text: "背景内容" }',
        'Dialog { id: "cdlg", parent_id: "croot", title: "确认删除？", closable: true, on_close: "hide:cdlg" }',
        'Text { id: "cbody", parent_id: "cdlg", text: "操作不可撤销" }',
    ])

    def close_paint(tag, mutation=None, dispatch_at=None):
        bj2 = CSIV / f"close_boxes_{tag}.json"
        png2 = CSIV / f"close_paint_{tag}.png"
        runner3 = CSIV / f"_close_boxes_{tag}.cjs"
        call = ("JSON.parse(api.lumen_render(SRC))" if dispatch_at is None
                else f"JSON.parse(api.lumen_dispatch(SRC, '', {dispatch_at[0]}, {dispatch_at[1]}))")
        runner3.write_text(
            "const fs = require('fs');\n"
            "const code = fs.readFileSync('assets/render/lumen_api.js','utf8');\n"
            "const api = new Function(code + '; return {lumen_render, lumen_dispatch};')();\n"
            f"const SRC = {json.dumps(CLOSE_SRC)};\n"
            f"const r = {call};\n"
            f"fs.writeFileSync({json.dumps(str(bj2).replace(chr(92), '/'))},\n"
            "  JSON.stringify({screen:'M2-X close', nodes:r.boxes.length, boxes:r.boxes}, null, 1));\n",
            encoding="utf-8")
        rr3 = subprocess.run(["node", str(runner3.relative_to(ROOT))], cwd=str(ROOT),
                             capture_output=True, text=True, encoding="utf-8", errors="replace")
        if rr3.returncode != 0:
            raise RuntimeError(f"取盒表失败({tag})：{(rr3.stderr or '')[-200:]}")
        d2 = json.loads(bj2.read_text(encoding="utf-8"))
        if mutation:
            mutation(d2)
            bj2.write_text(json.dumps(d2, ensure_ascii=False, indent=1), encoding="utf-8")
        pp2 = subprocess.run([sys.executable, "tools/paint_layout.py", str(bj2), "-o", str(png2)],
                             cwd=str(ROOT), capture_output=True, text=True,
                             encoding="utf-8", errors="replace")
        if pp2.returncode != 0:
            raise RuntimeError(f"Pillow 画布失败({tag})：{(pp2.stderr or pp2.stdout)[-300:]}")
        return Image.open(png2).convert("RGB"), d2

    im_c, doc_c = close_paint("on")
    im_n, doc_n = close_paint("off", lambda d: [b.update(vis=False, mask=False)
                                                 for b in d["boxes"] if b["kind"] == "Close"])
    cbox = {b["id"]: b for b in doc_c["boxes"]}.get("cdlg__close")
    dlg_c = {b["id"]: b for b in doc_c["boxes"]}["cdlg"]

    def dark_ink(n):
        """叉区域里「有墨」的像素数：判据要看锚色 MUTED_INK 本身，而不是「不白就行」。
        为什么不能用「非白」：Dialog 底色白、标题字形也是墨，任何一处压边都会让
        「非白」变真——那是弱判据（它分辨不出「画了叉」与「画了标题」。）"""
        if not cbox:
            return 0
        n2 = 0
        for yy in range(cbox["y"] * 2, (cbox["y"] + cbox["h"]) * 2):
            for xx in range(cbox["x"] * 2, (cbox["x"] + cbox["w"]) * 2):
                if im_c.getpixel((xx, yy)) == MUTED_INK:
                    n2 += 1
        return n2

    ink_c = dark_ink(None)
    # 对照组：叉盒同坐标在「无叉」那张图上是什么（必须是 Dialog 白）
    off_ink = 0
    if cbox:
        for yy in range(cbox["y"] * 2, (cbox["y"] + cbox["h"]) * 2):
            for xx in range(cbox["x"] * 2, (cbox["x"] + cbox["w"]) * 2):
                if im_n.getpixel((xx, yy)) == MUTED_INK:
                    off_ink += 1
    # P55 取样点：叉右侧 2px（仍在 Dialog 内）——叉溢出去会把这里染成墨
    right_x = (cbox["x"] + cbox["w"] + 2) * 2 if cbox else 0
    right_y = (cbox["y"] + cbox["h"] // 2) * 2 if cbox else 0
    px_right = im_c.getpixel((right_x, right_y))
    # P54：点叉后同一坐标必须换人（Dialog 消失 → 露出后面的东西）
    im_gone, doc_gone = close_paint(
        "gone",
        dispatch_at=((cbox["x"] + 12) if cbox else 0, (cbox["y"] + 12) if cbox else 0))
    cx0 = (dlg_c["x"] + 12) * 2
    cy0 = (dlg_c["y"] + dlg_c["h"] // 2) * 2
    after = im_gone.getpixel((cx0, cy0))
    before = im_c.getpixel((cx0, cy0))
    gone_ids = [b["id"] for b in doc_gone["boxes"]]
    checks += [
        (f"M2-X 叉真的画出来了（MUTED 像素 {ink_c}）", bool(cbox) and ink_c >= 20),
        (f"M2-X 对照组：不写 closable 时该区域无墨（{off_ink}）", off_ink == 0),
        (f"M2-X 叉不越出 Dialog 右边界（叉右 2px = {px_right}）", px_right == (255, 255, 255)),
        (f"M2-X 点叉后 Dialog 消失、原位换人（{before} -> {after}，剩 {len(gone_ids)} 盒）",
         "cdlg" not in gone_ids and before != after),
    ]

    # ===== M2-Y：`Card.radius` 与 `Card.elevation`（P56–P60）=====
    # 为什么必须单独一张图：11 屏语料里**一个 Card 都没有**（实测），于是两侧的 `Card` 分支
    # 从 M0 起就没被任何一条像素判据画过；把 Card 硬塞进语料会新增盒并让既有盒下移，
    # 那是「改语料造绿」。这里用自建屏（同 P52 范式），盒数不动。
    #
    # E95 的落地：canvas 用 `shadowBlur`、Pillow 用高斯模糊，**同一 elev 的两端像素必然不同**，
    # 所以这里一条「两端等值」都不写，只写三个方向：
    #   ① 存在性（elev>0 有暗、elev=0 一个都没有）
    #   ② 单调性（elev 大 → 暗度积分大，允许非严格）
    #   ③ 边界性（盒内部像素不随 elev 变、阴影不溢进盒内）
    CARD_SRC = lambda elev, radius: "\n".join([
        'Column { id: "kroot", padding: 24, spacing: 0, width: 420, height: 340 }',
        f'Card {{ id: "kcard", parent_id: "kroot", title: "订单", elevation: {elev}, radius: {radius} }}',
        'Text { id: "kbody", parent_id: "kcard", text: "内容" }',
    ])

    def card_paint(tag, elev, radius):
        bj3 = CSIV / f"card_boxes_{tag}.json"
        png3 = CSIV / f"card_paint_{tag}.png"
        runner4 = CSIV / f"_card_boxes_{tag}.cjs"
        runner4.write_text(
            "const fs = require('fs');\n"
            "const code = fs.readFileSync('assets/render/lumen_api.js','utf8');\n"
            "const api = new Function(code + '; return {lumen_render};')();\n"
            f"const SRC = {json.dumps(CARD_SRC(elev, radius))};\n"
            "const r = JSON.parse(api.lumen_render(SRC));\n"
            f"fs.writeFileSync({json.dumps(str(bj3).replace(chr(92), '/'))},\n"
            "  JSON.stringify({screen:'M2-Y card', nodes:r.boxes.length, boxes:r.boxes}, null, 1));\n",
            encoding="utf-8")
        rr4 = subprocess.run(["node", str(runner4.relative_to(ROOT))], cwd=str(ROOT),
                             capture_output=True, text=True, encoding="utf-8", errors="replace")
        if rr4.returncode != 0:
            raise RuntimeError(f"取盒表失败({tag})：{(rr4.stderr or '')[-200:]}")
        d3 = json.loads(bj3.read_text(encoding="utf-8"))
        pp3 = subprocess.run([sys.executable, "tools/paint_layout.py", str(bj3), "-o", str(png3)],
                             cwd=str(ROOT), capture_output=True, text=True,
                             encoding="utf-8", errors="replace")
        if pp3.returncode != 0:
            raise RuntimeError(f"Pillow 画布失败({tag})：{(pp3.stderr or pp3.stdout)[-300:]}")
        return Image.open(png3).convert("RGB"), d3

    im_k8, doc_k8 = card_paint("e8r12", 8, 12)
    im_k0, doc_k0 = card_paint("e0r12", 0, 12)
    im_k16, doc_k16 = card_paint("e16r12", 16, 12)
    im_k4, doc_k4 = card_paint("e4r12", 4, 12)
    im_k24, doc_k24 = card_paint("e24r12", 24, 12)
    kbox = {b["id"]: b for b in doc_k8["boxes"]}.get("kcard")

    def dark_sum(im, x0, x1, y0, y1):
        """区域内的「暗度积分」：以 PAGE 为基准的灰度差之和。
        为什么用积分而不是单点：高斯模糊的分布形状两端不同，单点取值会被
        「恰好落在零点」骗过去；积分对分布形状不敏感、只对总量敏感——正好是 E95 允许的判法。"""
        base = (248 + 250 + 252) / 3.0
        s = 0.0
        for yy in range(y0, y1):
            for xx in range(x0, x1):
                p = im.getpixel((xx, yy))
                s += max(0.0, base - (p[0] + p[1] + p[2]) / 3.0)
        return s

    # 阴影带：Card 下边缘往下 4..20 个设备像素、横向内缩 8 避开圆角
    if kbox:
        bx0 = (kbox["x"] + 8) * 2
        bx1 = (kbox["x"] + kbox["w"] - 8) * 2
        by0 = (kbox["y"] + kbox["h"]) * 2 + 4
        by1 = (kbox["y"] + kbox["h"]) * 2 + 20
        below8 = dark_sum(im_k8, bx0, bx1, by0, by1)
        below0 = dark_sum(im_k0, bx0, bx1, by0, by1)
        below16 = dark_sum(im_k16, bx0, bx1, by0, by1)
        # 盒内部：避开标题带（前 40）与文字行，取右下角一块空白
        ix0 = (kbox["x"] + kbox["w"] - 30) * 2
        ix1 = (kbox["x"] + kbox["w"] - 6) * 2
        iy0 = (kbox["y"] + kbox["h"] - 30) * 2
        iy1 = (kbox["y"] + kbox["h"] - 6) * 2
        inner8 = im_k8.getpixel(((ix0 + ix1) // 2, (iy0 + iy1) // 2))
        inner0 = im_k0.getpixel(((ix0 + ix1) // 2, (iy0 + iy1) // 2))
        inner16 = im_k16.getpixel(((ix0 + ix1) // 2, (iy0 + iy1) // 2))
    else:
        below8 = below0 = below16 = 0.0
        inner8 = inner0 = inner16 = (0, 0, 0)

    # 圆角：radius 24 vs 0，左上角内 3px 处——24 时在圆外（PAGE），0 时在盒内（白/边线）
    im_kr0, doc_kr0 = card_paint("e0r0", 0, 0)
    im_kr24, doc_kr24 = card_paint("e0r24", 0, 24)
    kr = {b["id"]: b for b in doc_kr24["boxes"]}.get("kcard")
    if kr:
        corner_x = (kr["x"] + 3) * 2
        corner_y = (kr["y"] + 3) * 2
        px_r24 = im_kr24.getpixel((corner_x, corner_y))
        px_r0 = im_kr0.getpixel((corner_x, corner_y))
        # 被圆角「吃掉」的像素数：整块左上 40×40 里等于 PAGE 的数量
        def eaten(im):
            base = (248, 250, 252)
            n2 = 0
            for yy in range(kr["y"] * 2, (kr["y"] + 40) * 2):
                for xx in range(kr["x"] * 2, (kr["x"] + 40) * 2):
                    if im.getpixel((xx, yy)) == base:
                        n2 += 1
            return n2
        eat24, eat0 = eaten(im_kr24), eaten(im_kr0)
    else:
        px_r24 = px_r0 = (0, 0, 0)
        eat24 = eat0 = 0

    # P61 取样：紧贴盒的上下各 6px（**贴着边缘**才看得出 offset，离远了只剩「有没有遮罩」）
    if kbox:
        ux0 = (kbox["x"] + 8) * 2
        ux1 = (kbox["x"] + kbox["w"] - 8) * 2
        uy0 = max(0, (kbox["y"] - 6) * 2)
        uy1 = max(1, kbox["y"] * 2 - 1)
        above8 = dark_sum(im_k8, ux0, ux1, uy0, uy1)
        _by0 = (kbox["y"] + kbox["h"]) * 2 + 1
        _by1 = (kbox["y"] + kbox["h"] + 6) * 2
        below_near = dark_sum(im_k8, ux0, ux1, _by0, _by1)
        # P62 峰值不透明度：只看**盒外**（上下各 40px 的带），否则会取到标题文字的墨
        def peak(im):
            base = (248 + 250 + 252) / 3.0
            best = 0.0
            x_lo = max(0, (kbox["x"] - 40) * 2)
            x_hi = min(im.size[0], (kbox["x"] + kbox["w"] + 40) * 2)
            bands = [
                (max(0, (kbox["y"] - 40) * 2), max(1, kbox["y"] * 2 - 1)),
                (min(im.size[1] - 1, (kbox["y"] + kbox["h"]) * 2 + 1),
                 min(im.size[1], (kbox["y"] + kbox["h"] + 40) * 2)),
            ]
            for y_lo, y_hi in bands:
                for yy in range(y_lo, y_hi, 2):
                    for xx in range(x_lo, x_hi, 2):
                        p = im.getpixel((xx, yy))
                        best = max(best, base - (p[0] + p[1] + p[2]) / 3.0)
            return best
        peak24, peak4 = peak(im_k24), peak(im_k4)
    else:
        above8 = 0.0
        peak24 = peak4 = 0.0

    checks += [
        (f"M2-Y 阴影存在性：elev=8 盒下有暗（{below8:.0f}）/ elev=0 一个都没有（{below0:.0f}）",
         below8 > 200 and below0 == 0),
        (f"M2-Y 阴影单调性：elev=16 比 elev=8 更暗（{below16:.0f} > {below8:.0f}）",
         below16 > below8),
        (f"M2-Y 阴影边界性：盒内像素不随 elev 变（{inner0} == {inner16} == {inner8}）",
         inner0 == inner16 == inner8 == (255, 255, 255)),
        (f"M2-Y 圆角存在性：radius=24 左上角是底色（{px_r24}）/ radius=0 是盒内（{px_r0}）",
         px_r24 == (248, 250, 252) and px_r0 != (248, 250, 252)),
        (f"M2-Y 圆角单调性：radius=24 吃掉的角像素比 0 多（{eat24} > {eat0}）", eat24 > eat0),
        # P61：判「偏移」而不是「有暗」——没有 offsetY 时上下紧贴处对称，这条会红。
        # 取样必须在**贴着边缘**的 6px 内：离远（比如 18px）时只剩「有没有遮罩」，
        # 不偏移的实现也能过（实测 MUT-6 就是这么过一次的）。
        (f"M2-Y 阴影有方向：贴下边比贴上边暗（{below_near:.0f} vs {above8:.0f}，比 {below_near / max(1.0, above8):.2f}）",
         below_near > above8 * 1.5),
        # P62：判「峰值不透明度随 elev 长」——MUT-10 把 alpha 写成常数时，
        # 下方的暗度积分仍随 blur 变大而单调（这就是 P57 抓不到它的原因），但峰值会卡住不动。
        (f"M2-Y 峰值不透明度随 elev 长（e24 {peak24:.0f} > e4 {peak4:.0f} * 1.8）",
         peak24 > peak4 * 1.8),
    ]

    # ===== M2-Z：`Tabs.count` / `Tabs.active`（P63–P67）=====
    # 与 M2-Y 同一个理由：11 屏语料里 **`kind == "Tabs"` 的盒是 0 个**（实测；`09_tabs`
    # 那屏是 Row + 三个 Ghost Button 手搭的，源码里 `Tabs` 出现 0 次）。所以 `Tabs` 的绘制
    # 分支从 M0 起没被任何像素判据画过。把 Tabs 塞进语料会新增盒并让既有盒下移（E86），
    # 这里改用自建屏。
    #
    # 判法与 M2-Y 同口径（E95）：canvas 用 `fillRect`、Pillow 用 `rectangle`/`line`，
    # 两者的抗锯齿与端点包含性不同，所以只判**存在性 / 单调性 / 边界性**，并额外判一条
    # 只有 Pillow 侧能判的「线簇数 == count-1」（那是结构，不是像素值）。
    TABS_SRC = lambda extra, width=360: "\n".join([
        f'Column {{ id: "zroot", padding: 0, spacing: 0, width: {width} }}',
        f'Tabs {{ id: "zbar", parent_id: "zroot"{extra} }}',
    ])

    def tabs_paint(tag, extra, width=360):
        bj4 = CSIV / f"tabs_boxes_{tag}.json"
        png4 = CSIV / f"tabs_paint_{tag}.png"
        run5 = CSIV / f"_tabs_boxes_{tag}.cjs"
        run5.write_text(
            "const fs = require('fs');\n"
            "const code = fs.readFileSync('assets/render/lumen_api.js','utf8');\n"
            "const api = new Function(code + '; return {lumen_render};')();\n"
            f"const SRC = {json.dumps(TABS_SRC(extra, width))};\n"
            "const r = JSON.parse(api.lumen_render(SRC));\n"
            f"fs.writeFileSync({json.dumps(str(bj4).replace(chr(92), '/'))},\n"
            "  JSON.stringify({screen:'M2-Z tabs', nodes:r.boxes.length, boxes:r.boxes}, null, 1));\n",
            encoding="utf-8")
        r5 = subprocess.run(["node", str(run5.relative_to(ROOT))], cwd=str(ROOT),
                            capture_output=True, text=True, encoding="utf-8", errors="replace")
        if r5.returncode != 0:
            raise RuntimeError(f"取盒表失败({tag})：{(r5.stderr or '')[-200:]}")
        d4 = json.loads(bj4.read_text(encoding="utf-8"))
        p5 = subprocess.run([sys.executable, "tools/paint_layout.py", str(bj4), "-o", str(png4)],
                            cwd=str(ROOT), capture_output=True, text=True,
                            encoding="utf-8", errors="replace")
        if p5.returncode != 0:
            raise RuntimeError(f"Pillow 画布失败({tag})：{(p5.stderr or p5.stdout)[-300:]}")
        return Image.open(png4).convert("RGB"), d4

    PRIM = (37, 99, 235)
    MUT = (229, 231, 235)

    def zbox(doc):
        return next((b for b in doc["boxes"] if b["kind"] == "Tabs"), None)

    def bar_pixels(im, bx):
        """指示条带（盒底部 2 逻辑像素）里的主色像素列区间"""
        lo = (bx["y"] + bx["h"] - 2) * 2
        hi = (bx["y"] + bx["h"]) * 2
        cols = [xx for yy in range(lo, hi) for xx in range(bx["x"] * 2, (bx["x"] + bx["w"]) * 2)
                if im.getpixel((xx, yy)) == PRIM]
        return (min(cols), max(cols), len(cols)) if cols else None

    def sep_cols(im, bx):
        """盒中部扫描淡灰竖线，返回每簇线的**最左列**（像素坐标）。
        为什么返回位置而不只返回数量：累加式等分在 `w` 能被 `n` 整除时条数完全正确、
        位置也对，在不能整除时条数对、位置逐格右偏——只数数量的判据抓不到那种偏移。"""
        yy = (bx["y"] + 12) * 2
        cols = sorted({xx for y2 in (yy, yy + 1)
                       for xx in range(bx["x"] * 2, (bx["x"] + bx["w"]) * 2)
                       if im.getpixel((xx, y2)) == MUT})
        uniq = []
        for c in cols:
            if not uniq or c - uniq[-1] > 1:
                uniq.append(c)
        return uniq

    def sep_count(im, bx):
        return len(sep_cols(im, bx))

    im_zn, doc_zn = tabs_paint("none", "")
    im_z40, doc_z40 = tabs_paint("c4a0", ", count: 4, active: 0")
    im_z43, doc_z43 = tabs_paint("c4a3", ", count: 4, active: 3")
    im_z21, doc_z21 = tabs_paint("c2a1", ", count: 2, active: 1")
    im_z20, doc_z20 = tabs_paint("c2a0", ", count: 2, active: 0")
    im_zt, doc_zt = tabs_paint("narrow32", ", count: 32", 96)
    im_zs, doc_zs = tabs_paint("narrow16", ", count: 16", 96)

    zb = zbox(doc_z40)
    if zb:
        bar_none = bar_pixels(im_zn, zbox(doc_zn)) if zbox(doc_zn) else None
        bar40 = bar_pixels(im_z40, zb)
        bar43 = bar_pixels(im_z43, zbox(doc_z43))
        bar20 = bar_pixels(im_z20, zbox(doc_z20))
        bar21 = bar_pixels(im_z21, zbox(doc_z21))
        sep4 = sep_count(im_z40, zb)
        # 位置判（E97 的另一半）：每条线的最左列 == (x + w*i/n) * 2
        sep_pos_ok = True
        cols4 = sep_cols(im_z40, zb)
        if len(cols4) != 3:
            sep_pos_ok = False
        else:
            for i in range(1, 4):
                want = (zb["x"] + (zb["w"] * i) // 4) * 2
                if abs(cols4[i - 1] - want) > 1:
                    sep_pos_ok = False
                    break
        sep32n = sep_count(im_zt, zbox(doc_zt)) if zbox(doc_zt) else -1
        sep16n = sep_count(im_zs, zbox(doc_zs)) if zbox(doc_zs) else -1
        mid = (zb["x"] * 2 + (zb["x"] + zb["w"]) * 2) // 2
        zt = zbox(doc_z40)
        geom_same = all(
            [b["x"], b["y"], b["w"], b["h"]] == [zb["x"], zb["y"], zb["w"], zb["h"]]
            for b in [zbox(d) for d in (doc_zn, doc_z43)] if b)
    else:
        bar_none = bar40 = bar43 = bar20 = bar21 = sep4 = sep32n = sep16n = None
        mid = 0
        geom_same = False

    checks += [
        # P63 存在性（零回归那一半）：不写 count 时一个主色像素都没有——
        # 1.27.0 的 Tabs 就是「白底 + 灰基线」，这条保证「接通链路」没有偷偷改掉既有外观。
        (f"M2-Z 未声明槽位：指示条 {0 if bar_none is None else bar_none[2]} 个主色像素（应为 0）",
         bar_none is None),
        # P64 结构：count:4 → 3 条分隔线（count-1）。判「线簇数」而不是像素数，
        # 因为一条线在 2x 下占 2 列（Pillow 实测列 [180,181] 是同一簇）。
        (f"M2-Z 分隔线数 == count-1（count:4 → {sep4} 条）", sep4 == 3),
        # P65 单调性/存在性：active 0 与 3 的指示条分别落在左半与右半（互为镜像）。
        # 不判等值：两端像素分布不同（E95），但「在哪一半」是结构。
        (f"M2-Z 指示条跟随 active（0→[{(bar40 or (0, 0))[0]},{(bar40 or (0, 0))[1]}] 左半，"
         f"3→[{(bar43 or (0, 0))[0]},{(bar43 or (0, 0))[1]}] 右半；中线 {mid}）",
         bar40 is not None and bar43 is not None
         and bar40[1] < mid < bar43[0]),
        # P66 边界性：count:2 时指示条不越过中线——active 0 的右界 < 中线+2、active 1 的左界 > 中线-2
        (f"M2-Z 指示条不越格（c2a0 右界 {(bar20 or (0, 0))[1]} / c2a1 左界 {(bar21 or (0, 0))[0]}，中线 {mid}）",
         bar20 is not None and bar21 is not None
         and bar20[1] <= mid + 2 and bar21[0] >= mid - 2),
        # P67 抽稀：96 宽下 count:32（格宽 6px < 4*S）一条线都不画；count:16（12px）画满 15 条
        (f"M2-Z 窄格抽稀（96 宽：8 格→{sep16n} 条、32 格→{sep32n} 条）",
         sep16n == 15 and sep32n == 0),
        # P68 不改几何（E86）：count/active 全取值下 Tabs 盒四坐标逐项相同
        ("M2-Z count/active 不改几何（三个变体盒 (x,y,w,h) 相同）", geom_same),
        # P69 分隔线位置 == 边界式（E97 的另一半）：只数数量抓不到「条数对、位置逐格右偏」
        (f"M2-Z 分隔线位置对准（count:4 的三条线 == x+w*i/4）", sep_pos_ok),
    ]

    # ===== M2-AA：`Tabs` 段 = 真子节点（P70–P76）=====
    # 上一段（P63–P69）判的是**无子** Tabs：`count` 等分出来的空槽。
    # 这一段判**有子** Tabs：段是真的盒、段里有真文字、指示条压在段**上面**。
    # 为什么不改上一段：1.29.0 两条路径都在（无子保留旧语义、有子走新路径），
    # 一组判据只能证明其中一条——把旧的改掉，旧路径就再也没人看着了。
    #
    # 语料用真的 `09_tabs`（M2-AA 里从 Row+3 Ghost Button 改写而来），不另外手搓：
    # 手搓屏证明的是「我写的这条路径能跑」，真语料证明的是「界面的这条路能跑」。
    def seg_paint(tag, click=None):
        bj6 = CSIV / f"seg_boxes_{tag}.json"
        png6 = CSIV / f"seg_paint_{tag}.png"
        run6 = CSIV / f"_seg_boxes_{tag}.cjs"
        run6.write_text(
            "const fs = require('fs');\n"
            "const code = fs.readFileSync('assets/render/lumen_api.js','utf8');\n"
            "const api = new Function(code + '; return {lumen_render,lumen_dispatch,lumen_corpus};')();\n"
            "const SRC = JSON.parse(api.lumen_corpus()).find(p=>p.name==='09_tabs').source;\n"
            f"const CLICK = {json.dumps(click)};\n"
            "let boxes;\n"
            "if (CLICK) {\n"
            "  const bs = JSON.parse(api.lumen_render(SRC)).boxes;\n"
            "  const t = bs.find(b=>b.id===CLICK);\n"
            "  boxes = JSON.parse(api.lumen_dispatch(SRC,'{}',t.x+Math.floor(t.w/2),t.y+Math.floor(t.h/2))).boxes;\n"
            "} else { boxes = JSON.parse(api.lumen_render(SRC)).boxes; }\n"
            f"fs.writeFileSync({json.dumps(str(bj6).replace(chr(92), '/'))}, JSON.stringify({{screen:'M2-AA seg {tag}', nodes:boxes.length, boxes:boxes}}, null, 1));\n",
            encoding="utf-8")
        r6 = subprocess.run(["node", str(run6.relative_to(ROOT))], cwd=str(ROOT),
                            capture_output=True, text=True, encoding="utf-8", errors="replace")
        if r6.returncode != 0:
            raise RuntimeError(f"取盒表失败(seg {tag})：{(r6.stderr or '')[-300:]}")
        d6 = json.loads(bj6.read_text(encoding="utf-8"))
        p6 = subprocess.run([sys.executable, "tools/paint_layout.py", str(bj6), "-o", str(png6)],
                            cwd=str(ROOT), capture_output=True, text=True,
                            encoding="utf-8", errors="replace")
        if p6.returncode != 0:
            raise RuntimeError(f"Pillow 画布失败(seg {tag})：{(p6.stderr or p6.stdout)[-300:]}")
        return Image.open(png6).convert("RGB"), d6

    def band_text(img, b, y0, y1):
        """盒内某条横向带里的**蓝色系**像素数——判「这段真有字」。

        为什么不用「墨色」：Ghost 按钮的 `label` 是主色（未选中 `PRIMARY`、选中 `SEL`），
        不是墨色。第一版按暗像素数，三段全数出 0——判据自己错了，不是代码错了
        （`tab_b` 实测 1197 个 PRIMARY 像素）。
        判法用「蓝通道显著大于红通道」（PRIMARY Δ198、SEL Δ150、抗锯齿边缘也有），
        灰线 Δ6 不算，白底 Δ0 不算。
        """
        n = 0
        for yy in range(int((b["y"] + y0) * 2), int((b["y"] + y1) * 2)):
            for xx in range(int((b["x"] + 4) * 2), int((b["x"] + b["w"] - 4) * 2)):
                p = img.getpixel((xx, yy))
                if p[2] - p[0] > 80:
                    n += 1
        return n

    im_s0, doc_s0 = seg_paint("first")
    im_s1, doc_s1 = seg_paint("tabb", "tab_b")
    s0 = {b["id"]: b for b in doc_s0["boxes"]}
    s1 = {b["id"]: b for b in doc_s1["boxes"]}
    SEG = ["tab_a", "tab_b", "tab_c"]
    bar0 = s0.get("tabs")
    bar1 = s1.get("tabs")
    seg_ok = bar0 is not None and all(k in s0 for k in SEG)

    # P70 段盒真的存在且**边界式**等分：三段等宽、x 逐段 +w、与父盒同 y
    p70 = seg_ok and [s0[k]["w"] for k in SEG] == [112, 112, 112] and \
        [s0[k]["x"] for k in SEG] == [bar0["x"], bar0["x"] + 112, bar0["x"] + 224] and \
        all(s0[k]["y"] == bar0["y"] for k in SEG)
    # P71 段高 = 父高 - 4：底部 4px 让给父盒基线（2px）+ 指示条（2px）
    p71 = seg_ok and s0["tab_a"]["h"] == bar0["h"] - 4 == 36
    # P72 分隔线落在**段边界**上（不是 count 等分出来的位置）：2 条，各贴第二/三段左缘
    cols = sep_cols(im_s0, bar0) if seg_ok else []
    p72 = seg_ok and len(cols) == 2 and \
        abs(cols[0] - s0["tab_b"]["x"] * 2) <= 1 and abs(cols[1] - s0["tab_c"]["x"] * 2) <= 1
    # P73 首帧指示条在 `active: 0` 那一段（**不写 `selected`** 也有——E99 单一真源）
    b0 = bar_pixels(im_s0, bar0) if seg_ok else None
    p73 = b0 is not None and b0[0] == s0["tab_a"]["x"] * 2 and \
        abs(b0[1] - (s0["tab_a"]["x"] + s0["tab_a"]["w"]) * 2) <= 2
    # P74 点 `tab_b`：指示条搬到第二段（同一像素口径，不是盒字段口径）
    b1 = bar_pixels(im_s1, bar1) if (bar1 is not None and "tab_b" in s1) else None
    p74 = b1 is not None and b1[0] == s1["tab_b"]["x"] * 2 and \
        abs(b1[1] - (s1["tab_b"]["x"] + s1["tab_b"]["w"]) * 2) <= 2
    # P75 指示条**没被段底色盖掉**：那 2px 带里主色像素要够密（≥ 段宽*2*1.5）
    #     这条盯的是绘制顺序——M2-AA 第一版就是指示条被子盒底色盖掉（父子顺序陷阱）
    p75 = b0 is not None and b0[2] >= int(112 * 2 * 1.5)
    # P76 段里真有字（`label` 到了像素）：三段文字带各有墨点
    p76 = seg_ok and all(band_text(im_s0, s0[k], 6, 30) > 20 for k in SEG)

    checks += [
        (f"M2-AA 段 = 真盒且边界式等分（三段 {[s0[k]['w'] for k in SEG] if seg_ok else '缺盒'}"
         f"、x={[s0[k]['x'] for k in SEG] if seg_ok else '-'}）", p70),
        (f"M2-AA 段高 = 父高-4（{s0['tab_a']['h'] if seg_ok else '-'} = "
         f"{bar0['h'] if seg_ok else '-'}-4）", p71),
        (f"M2-AA 分隔线贴段边界（{cols[:2] if cols else '无'} vs "
         f"{[s0[k]['x'] * 2 for k in SEG[1:]] if seg_ok else '-'}）", p72),
        (f"M2-AA 首帧指示条在第一段、不靠 state（{b0[:2] if b0 else '无'}）", p73),
        (f"M2-AA 点 tab_b 后指示条搬到第二段（{b1[:2] if b1 else '无'}）", p74),
        (f"M2-AA 指示条没被段底色盖掉（主色 {b0[2] if b0 else 0} ≥ 336）", p75),
        ("M2-AA 三段文字都到像素（每段墨点 > 20）", p76),
    ]

    # ===== M2-AC：窄段降级（P77–P83）=====
    # 起点实测（`.csiv/exp_mac.py`）：蓝像素跨度**恒为段宽的 2 倍**，八档无一例外——
    # 因为 label 居中且不裁，两端各溢出一半字宽。所以「糊片」的病因是 label 溢出，
    # 不是分隔线抽稀（D86 的归因更正）。判据因此不能数「蓝像素总量」（描边也是蓝），
    # 必须把**文字带的中部**与**左右描边列**分开：
    #   · 字居中 → 中部 40% 列里必有笔画
    #   · 只剩描边 → 中部一列都没有
    def narrow_src(n, width, label="段"):
        rows = [f'Column {{ id: "nroot", padding: 0, spacing: 0, width: {width} }}',
                'Tabs { id: "nbar", parent_id: "nroot", active: 0 }']
        for i in range(n):
            rows.append(f'Button {{ id: "n{i}", parent_id: "nbar", label: "{label}{i + 1}", '
                        'variant: Ghost }')
        return "\n".join(rows)

    def narrow_paint(tag, n, width):
        bj = CSIV / f"narrow_boxes_{tag}.json"
        png = CSIV / f"narrow_paint_{tag}.png"
        run = CSIV / f"_narrow_{tag}.cjs"
        run.write_text(
            "const fs = require('fs');\n"
            "const code = fs.readFileSync('assets/render/lumen_api.js','utf8');\n"
            "const api = new Function(code + '; return {lumen_render};')();\n"
            f"const SRC = {json.dumps(narrow_src(n, width))};\n"
            "const r = JSON.parse(api.lumen_render(SRC));\n"
            f"fs.writeFileSync({json.dumps(str(bj).replace(chr(92), '/'))},\n"
            "  JSON.stringify({screen:'M2-AC narrow', nodes:r.boxes.length, boxes:r.boxes}, null, 1));\n",
            encoding="utf-8")
        rr6 = subprocess.run(["node", str(run.relative_to(ROOT))], cwd=str(ROOT),
                             capture_output=True, text=True, encoding="utf-8", errors="replace")
        if rr6.returncode != 0:
            raise RuntimeError(f"取盒表失败(narrow {tag})：{(rr6.stderr or '')[-300:]}")
        d6 = json.loads(bj.read_text(encoding="utf-8"))
        pp6 = subprocess.run([sys.executable, "tools/paint_layout.py", str(bj), "-o", str(png)],
                             cwd=str(ROOT), capture_output=True, text=True,
                             encoding="utf-8", errors="replace")
        if pp6.returncode != 0:
            raise RuntimeError(f"Pillow 画布失败(narrow {tag})：{(pp6.stderr or pp6.stdout)[-300:]}")
        return Image.open(png).convert("RGB"), d6

    def segs_of(doc):
        bar = next((b for b in doc["boxes"] if b["kind"] == "Tabs"), None)
        if bar is None:
            return None, []
        return bar, [b for b in doc["boxes"] if b.get("parent") == bar["id"]]

    def glyph_box(img, b, inset=3):
        """文字带里的蓝像素（排除左右 inset 列与上下 8px），返回 (n, 跨度逻辑px)。"""
        x0 = int((b["x"] + inset) * 2)
        x1 = int((b["x"] + b["w"] - inset) * 2)
        y0 = int((b["y"] + 8) * 2)
        y1 = int((b["y"] + b["h"] - 8) * 2)
        xs = []
        for yy in range(y0, y1):
            for xx in range(x0, x1):
                p = img.getpixel((xx, yy))
                if p[2] - p[0] > 80:
                    xs.append(xx)
        return (len(xs), (max(xs) - min(xs) + 1) / 2.0) if xs else (0, 0.0)

    def mid_blue(img, b):
        """中部 40% 列（字居中必落这里）的蓝像素数。"""
        x0 = int((b["x"] + b["w"] * 0.3) * 2)
        x1 = int((b["x"] + b["w"] * 0.7) * 2)
        y0, y1 = int((b["y"] + 4) * 2), int((b["y"] + b["h"] - 4) * 2)
        n = 0
        for yy in range(y0, y1):
            for xx in range(x0, x1):
                p = img.getpixel((xx, yy))
                if p[2] - p[0] > 80:
                    n += 1
        return n

    def primary_in(img, b):
        n = 0
        for yy in range(int(b["y"] * 2), int((b["y"] + b["h"]) * 2)):
            for xx in range(int(b["x"] * 2), int((b["x"] + b["w"]) * 2)):
                if img.getpixel((xx, yy)) == PRIM:
                    n += 1
        return n

    def nonwhite_ratio(img, b):
        tot = nw = 0
        for yy in range(int(b["y"] * 2), int((b["y"] + b["h"]) * 2)):
            for xx in range(int(b["x"] * 2), int((b["x"] + b["w"]) * 2)):
                tot += 1
                if img.getpixel((xx, yy)) != (255, 255, 255):
                    nw += 1
        return nw / max(1, tot)

    im_n3, doc_n3 = narrow_paint("w360n3", 3, 360)
    im_n8, doc_n8 = narrow_paint("w96n8", 8, 96)
    im_n16, doc_n16 = narrow_paint("w96n16", 16, 96)
    im_n32, doc_n32 = narrow_paint("w96n32", 32, 96)
    im_n8w, doc_n8w = narrow_paint("w360n8", 8, 360)

    bar_n3, seg_n3 = segs_of(doc_n3)
    bar_n8, seg_n8 = segs_of(doc_n8)
    bar_n16, seg_n16 = segs_of(doc_n16)
    bar_n32, seg_n32 = segs_of(doc_n32)
    bar_n8w, seg_n8w = segs_of(doc_n8w)

    def unsel(segs):
        return [b for b in segs if not b.get("sel")]

    # P77 存在性：360 宽 3 段（120px）仍画字 —— 降级不许把宽段也一起关掉
    p77 = bool(seg_n3) and all(glyph_box(im_n3, b)[0] > 20 for b in seg_n3)
    # P78 降级：96 宽 16 段（6px）→ 未选中段中部一个蓝像素都没有
    p78 = bool(seg_n16) and all(mid_blue(im_n16, b) == 0 for b in unsel(seg_n16))
    # P79 不溢出：360/3 的字横向跨度 ≤ 段宽-6（字落在段内，不侵入邻段）
    p79 = bool(seg_n3) and all(glyph_box(im_n3, b)[1] <= b["w"] - 6 for b in seg_n3)
    # P80 转折：同一条规则两种结果（96/8 的 12px 装不下 → 0；360/8 的 45px 装得下 → 有字）
    p80 = (bool(seg_n8) and all(mid_blue(im_n8, b) == 0 for b in unsel(seg_n8))) and \
          (bool(seg_n8w) and all(mid_blue(im_n8w, b) > 20 for b in unsel(seg_n8w)))
    # P81 描边降级：96/32（3px）未选中段无主色描边、非白占比 < 0.5（起点实测 0.65~0.99）；
    #     选中段（3px < TAB_SEL_MIN=12）也不许有 SEL 环——3px 环 × 2 已经超过段宽
    def sel_in(img, b):
        n = 0
        for yy in range(int(b["y"] * 2), int((b["y"] + b["h"]) * 2)):
            for xx in range(int(b["x"] * 2), int((b["x"] + b["w"]) * 2)):
                if img.getpixel((xx, yy)) == (79, 70, 229):
                    n += 1
        return n

    p81 = bool(seg_n32) and all(primary_in(im_n32, b) == 0 and nonwhite_ratio(im_n32, b) < 0.5
                                for b in unsel(seg_n32)) and \
        all(sel_in(im_n32, b) == 0 for b in seg_n32 if b.get("sel")) and \
        bool(seg_n16) and all(primary_in(im_n16, b) == 0 for b in unsel(seg_n16))
    # P82 判定表跨端一致 + 字宽估算一致（D88）。两件事都要比：
    #   · `tabsFit(w, textW)` 是判定函数（阈值）
    #   · `tabsTextW(label)` 是**输入**——两侧各自用字体度量时输入就不一样，
    #     于是同一个 32px 段一侧画字另一侧不画，而只比判定函数的判据看不见（D88 实证）
    FIT_CASES = [(120, 28), (112, 42), (45, 28), (36, 28), (32, 28), (28, 28), (32, 14),
                 (20, 14), (23, 28), (22, 14), (12, 28), (12, 14), (12, 6), (6, 28), (3, 14)]
    TW_CASES = ["段1", "段", "已支付", "已取消", "全部", "Tab", "A", "订单 #20261225"]
    fit_py = None
    try:
        import importlib.util as _ilu
        _spec = _ilu.spec_from_file_location("_pl", ROOT / "tools" / "paint_layout.py")
        _mod = _ilu.module_from_spec(_spec)
        _spec.loader.exec_module(_mod)
        fit_py = getattr(_mod, "tabs_fit", None)
    except Exception:
        fit_py = None
    run82 = CSIV / "_fit82.cjs"
    run82.write_text(
        "const fs = require('fs');\n"
        "const code = fs.readFileSync('assets/render/lumen_canvas.js','utf8');\n"
        "global.window = {};\n"
        "new Function('window','document', code)(global.window, {createElement(){return {};}});\n"
        "const L = global.window.LumenCanvas || {};\n"
        "const f = L.tabsFit, tw = L.tabsTextW;\n"
        f"const CS = {json.dumps(FIT_CASES)};\n"
        f"const TLS = {json.dumps(TW_CASES, ensure_ascii=False)};\n"
        "if (!f || !tw) { console.log('MISSING'); }\n"
        "else { console.log(JSON.stringify({fit: CS.map(([w,t]) => !!f(w,t)), tw: TLS.map(s => tw(s,14))})); }\n",
        encoding="utf-8")
    r82 = subprocess.run(["node", str(run82.relative_to(ROOT))], cwd=str(ROOT),
                         capture_output=True, text=True, encoding="utf-8", errors="replace")
    out82 = (r82.stdout or "").strip()
    js_fit = js_tw = None
    if out82 and out82 != "MISSING":
        try:
            obj = json.loads(out82)
            js_fit, js_tw = obj["fit"], obj["tw"]
        except Exception:
            js_fit = js_tw = None
    tw_py = getattr(_mod, "tabs_text_w", None) if fit_py is not None else None
    if fit_py is None or js_fit is None:
        p82 = False
        fit_note = ("Pillow 无 tabs_fit" if fit_py is None else "") + \
                   ("canvas 无 tabsFit/tabsTextW" if js_fit is None else "")
    else:
        py_fit = [bool(fit_py(w, t)) for (w, t) in FIT_CASES]
        py_tw = [tw_py(s, 14) for s in TW_CASES] if tw_py else None
        ok_fit = py_fit == js_fit
        ok_tw = py_tw is not None and py_tw == js_tw
        p82 = ok_fit and ok_tw
        fit_note = (f"判定 {sum(1 for a, b2 in zip(py_fit, js_fit) if a == b2)}/{len(FIT_CASES)}"
                    f" · 字宽 {(sum(1 for a, b2 in zip(py_tw or [], js_tw or []) if a == b2))}/"
                    f"{len(TW_CASES)}")

    # P83 负向守卫：真语料 09_tabs（112px 段）零回归 —— 仍画字、跨度不越段
    p83 = seg_ok and all(mid_blue(im_s0, s0[k]) > 20 and glyph_box(im_s0, s0[k], 4)[1] <= s0[k]["w"]
                         for k in SEG)

    checks += [
        (f"M2-AC 宽段仍画字（360/3 每段字带蓝像素 > 20；字形跨度 "
         f"{[round(glyph_box(im_n3, b)[1], 1) for b in seg_n3[:2]]}）", p77),
        (f"M2-AC 窄段不画字（96/16 每段中部蓝={[mid_blue(im_n16, b) for b in unsel(seg_n16)[:4]]}，"
         "应全 0）", p78),
        (f"M2-AC 字不越段（360/3 跨度 ≤ 段宽-6 = {[b['w'] - 6 for b in seg_n3[:2]]}）", p79),
        (f"M2-AC 转折同规则（96/8 中部 "
         f"{sum(mid_blue(im_n8, b) for b in unsel(seg_n8))} = 0；360/8 中部 "
         f"{sum(mid_blue(im_n8w, b) for b in unsel(seg_n8w))} > 0）", p80),
        (f"M2-AC 极窄段无描边（96/32 主色 "
         f"{[primary_in(im_n32, b) for b in unsel(seg_n32)[:4]]}、非白 "
         f"{[round(nonwhite_ratio(im_n32, b), 2) for b in unsel(seg_n32)[:3]]} < 0.5）", p81),
        (f"M2-AC 判定表跨端一致（{fit_note if fit_note else '缺一侧'}）", p82),
        ("M2-AC 真语料零回归（09_tabs 三段仍画字、跨度不越段）", p83),
    ]

    # ===== M2-AD：canvas 侧的真像素判据（P84–P89）=====
    # 为什么要有这一节：M2-AC 的变异 MAC-8（canvas `edge` 恒 true，3px 段照样画描边）**SURVIVED**——
    # 判定表没变、页面也不报错，画面已经错了。函数级一致抓不到「判定对了没照画」（D87）。
    # 口径与 Pillow 侧**同构**（glyph_box / mid_blue / primary / sel / nonwhite），不是「看着差不多」。
    # chrome 缺失时这六条记「不可测」并退 3——不记成通过，也不记成失败（判据 12③）。
    CPX = {"ok": False, "why": "未加载"}
    _cpxp = ROOT / "tools" / "canvas_px.py"
    if not _cpxp.exists():
        CPX["why"] = "tools/canvas_px.py 不存在"
    else:
        try:
            import importlib.util as _ilu2
            _spec2 = _ilu2.spec_from_file_location("canvas_px", _cpxp)
            _mod2 = _ilu2.module_from_spec(_spec2)
            _spec2.loader.exec_module(_mod2)
            CPX = _mod2.collect()
        except Exception as e:
            CPX = {"ok": False, "why": ("canvas_px 抛错：" + repr(e))[:160]}

    cps = CPX.get("screens") or {}

    def cseg(tag):
        return (cps.get(tag) or {}).get("per") or []

    def c_has_text(tag):
        return [(s["id"], s["midBlue"] >= 10) for s in cseg(tag)]

    def c_has_mark(tag):
        return [(s["id"], (s["selN"] >= 30) if s.get("sel") else (s["primN"] >= 20)) for s in cseg(tag)]

    # Pillow 侧补三档（w96n3 / w360n16 / w360n32）—— P88 要 8 档逐档对齐，缺一档就只能比 5 档，
    # 而 96/3（32px，装得下字）与 360/32（11px，不画字但画描边）恰好是转折最密的两档。
    im_n3p, doc_n3p = narrow_paint("w96n3", 3, 96)
    im_n16w, doc_n16w = narrow_paint("w360n16", 16, 360)
    im_n32w, doc_n32w = narrow_paint("w360n32", 32, 360)
    seg_n3p = segs_of(doc_n3p)[1]
    seg_n16w = segs_of(doc_n16w)[1]
    seg_n32w = segs_of(doc_n32w)[1]

    def p_has_text(img, segs):
        return [(b["id"], mid_blue(img, b) > 20) for b in segs]

    def p_has_mark(img, segs):
        return [(b["id"], (sel_in(img, b) > 30) if b.get("sel") else (primary_in(img, b) > 20))
                for b in segs]

    EIGHT = [("w360n3", im_n3, seg_n3), ("w360n8", im_n8w, seg_n8w),
             ("w360n16", im_n16w, seg_n16w), ("w360n32", im_n32w, seg_n32w),
             ("w96n3", im_n3p, seg_n3p), ("w96n8", im_n8, seg_n8),
             ("w96n16", im_n16, seg_n16), ("w96n32", im_n32, seg_n32)]
    # 只比前两段（s0 选中 / s1 未选中）：8 档 × 2 段 × 2 量 = 32 个布尔，够密且读数读得懂
    p88_detail = []
    p88 = bool(CPX.get("ok"))
    for tag, img, segs in EIGHT:
        if not p88:
            break
        # 只比布尔序列，不比段名（Pillow 侧 n0/n1，canvas 侧 s0/s1，名不同不该算不一致）
        pt = [v for _, v in p_has_text(img, segs)[:2]]
        pm = [v for _, v in p_has_mark(img, segs)[:2]]
        ct = [v for _, v in c_has_text(tag)[:2]]
        cm = [v for _, v in c_has_mark(tag)[:2]]
        if not (len(pt) == 2 and len(pm) == 2 and len(ct) == 2 and len(cm) == 2) \
                or pt != ct or pm != cm:
            p88 = False
            p88_detail.append(f"{tag}: 字 P{pt}/C{ct} 标 P{pm}/C{cm}")
        else:
            p88_detail.append(f"{tag}✓")

    t09 = cps.get("t09") or {}
    t09per = t09.get("per") or []
    p84 = bool(CPX.get("ok")) and all(v for _, v in c_has_text("w360n3"))
    p85 = bool(CPX.get("ok")) and all(s["glyphN"] == 0 for s in cseg("w96n16"))
    p86 = bool(CPX.get("ok")) and \
        all(s["primN"] < 20 and s["nonwhite"] < 0.5 for s in cseg("w96n32")) and \
        any((s["primN"] >= 20) for s in cseg("w96n8") if not s.get("sel"))
    p87 = bool(CPX.get("ok")) and \
        all(s["selN"] < 30 for s in cseg("w96n32") if s.get("sel")) and \
        all(s["selN"] < 30 for s in cseg("w96n16") if s.get("sel")) and \
        any(s["selN"] >= 30 for s in cseg("w96n8") if s.get("sel"))
    p89 = bool(CPX.get("ok")) and len(t09per) == 3 and \
        all(s["midBlue"] > 20 for s in t09per) and \
        any(s["selN"] >= 30 for s in t09per if s.get("sel"))

    # ===== M2-AZ：canvas 侧 Tabs 后置层（overlayTabs）的真像素判据（收 D79）=====
    # D79：35k/35l/35m 只是**调用记账**（假 ctx 记 fillRect）；「记下来的坐标对不对、
    # 最后画出来有没有被后画的盒盖住」只有真像素能证明。读两屏：
    #   t09  = 真语料 09_tabs（active=0，sel=tab_a，第一段）
    #   t09b = 同一屏真 dispatch 点 tab_b 后（sel=tab_b，第二段）—— 没有它，
    #          「指示条永远画第一段」在这屏上不可分辨（起点实测）。
    # 指示条读底部 2 逻辑像素带（y .. y+h-2..h）里的 PRIMARY 像素：数量 == 选中段宽×高、
    # 全部落在 sel 段的 x 范围内、段外主色为 0、坐标 == 选中段盒边界；分隔线读段边界
    # 1 逻辑像素竖带（y+8 .. h-4）里的 MUTED 覆盖率，且盒顶 0..8 带里没有漏出去的线。
    ov0 = t09.get("overlay") or {}
    ov1 = ((cps.get("t09b") or {}).get("overlay") or {})

    def az_ind_ok(ov, sel_id):
        return (ov.get("selId") == sel_id and (ov.get("expect") or 0) > 0
                and ov.get("indN") == ov.get("expect")
                and ov.get("underSel") == ov.get("indN") and ov.get("underOther") == 0
                and ov.get("x0") == ov.get("selX")
                and ov.get("x1") == (ov.get("selX") or 0) + (ov.get("selW") or 0)
                and ov.get("y0") == (ov.get("barY") or 0) + (ov.get("barH") or 0) - 2
                and ov.get("y1") == (ov.get("barY") or 0) + (ov.get("barH") or 0)
                and (ov.get("bandMuted") or 0) > 0)

    p140 = bool(CPX.get("ok")) and az_ind_ok(ov0, "tab_a") and az_ind_ok(ov1, "tab_b") \
        and ov0.get("x0") != ov1.get("x0")
    az_divs = ov0.get("divs") or []
    p141 = (bool(CPX.get("ok")) and len(az_divs) == 2
            and [d.get("x") for d in az_divs] == [124, 236]
            and all(d.get("skipped") is False and d.get("frac") == 1.0
                    and d.get("above") == 0 and d.get("n") == d.get("tot")
                    for d in az_divs))

    # ===== M2-AG：canvas 侧逐 kind 真像素判据（P90–P97）=====
    # D90：P84–P89 只覆盖 Tabs 一个 kind。真语料（`audit_kind.py`：11 屏 97 盒 13 个 kind）里，
    # Image 5 / ListTile 18 / Divider 5 / Dialog+mask 1 在 Pillow 侧都有像素判据，canvas 侧一条都没有。
    # 「Pillow 画对了」不等于「canvas 画对了」——这正是 D87 的形状，只是换了个 kind。
    #
    # 采样前置（本段实测出来的）：每个盒带 `cov` = 有效采样面积 / 盒面积，
    # `cov < 0.9` 的样本**一律不判**。clip 之外没有像素，硬按盒矩形取样会读到邻居：
    # f5（半出视口，cov=0.583）的 row2 读出 0.029、f6（全出视口，cov=0）读出 None+假 row2。
    # 这是 D16「命中矩形要按 clip 求交」的同一件事，这次落在观测侧。
    # M2-AL：图表屏的 spec。它**不进 12 屏语料**——语料是 Lumen 源，图表是数据 spec（规格卡 D1）。
    # 8 个点里故意放一个 0（7 月）：`h=0 / inkH=0` 是判据要能分辨的「零」形态，
    # 与「这一根没画」在盒层面不同、在像素层面相同——两者必须同时可判，所以样本里要有它。
    CHART_SPEC = (
        "chart {\n"
        "  kind: Bar,\n"
        '  title: "近 8 个月月活（万）",\n'
        '  x: "1月,2月,3月,4月,5月,6月,7月,8月",\n'
        '  y: "12,31,28,45,52,38,0,20",\n'
        "}"
    )
    # M2-AM：第二屏样本，专为**抽稀**（R6）取像素证据。
    # 12 点、每点 3 字 → `slot = 304/12 = 25`、`lw = 3×10 = 30` → `step = ceil(30/25) = 2`，
    # 于是屏幕上应当只剩 6 个标签，且第 k 个必须对着第 `k·2` 根柱。
    # 为什么不换掉第一屏：P110–P114 的每个读数（柱高表、网格间距、vmax）都是第一屏取的，
    # 换样本等于让 5 条刚固化的判据重新取证据（规格卡 M2-AM §2 D1）。
    CHART_SPEC2 = (
        "chart {\n"
        "  kind: Bar,\n"
        '  title: "12 个月（抽稀样本）",\n'
        '  x: "一月,二月,三月,四月,五月,六月,七月,八月,九月,十月,十一月,十二月",\n'
        '  y: "12,31,28,45,52,38,17,25,33,48,41,29",\n'
        "}"
    )
    # M2-AP：三条滚动样本共用**同一趟 chrome**（同一缩放、同一会话）。
    # 分两次采会让「位移 68」被两次测量的缩放差吃掉——这是 M2-AG 的 `sc` 教训。
    # 三条的分工：FEED0 = 无偏移参照（并报 12..60 带的墨）、
    #            SCROLL = 偏移 68（并报 0..12 带的墨）、SCROLL999 = 钳位后的同态。
    SCROLL_SPECS = [
        {"name": "10_feed", "state": "", "tag": "FEED0", "region": {"y0": 12, "y1": 60}},
        {"name": "10_feed", "state": "scroll=feed:68", "tag": "SCROLL", "region": {"y0": 0, "y1": 12}},
        {"name": "10_feed", "state": "scroll=feed:999", "tag": "SCROLL999"},
    ]
    # M2-AQ：嵌套滚动的四条样本。源文本**内联**（不进语料）——加第 13 屏会让 127 项 paint
    # 与 284 项 api 基线全漂，而这一段要的只是「两层视口同时有偏移」这一个形状。
    # 屏形：outer h=220（内容 = inner 80 + o1..o6 6×48 = 368，max 148），
    #       inner h=80（内容 = t1..t3 3×48 = 144，max 64）。
    # `scroll=outer:60,inner:48` 时 t3 落在 108-60-48 = 0..48：与 inner 视口（-48..32）相交
    # （vis=true），但盒顶那 0..12 在外层视口（12..232）**之上** —— 那 12px 就是本段的全部战场。
    # 为什么刚好是 48 而不是 60：ListTile 的墨在自己盒顶 +4..+20（`_diag_q` 逐 4px 行实测：
    # 16..32 有墨、0..12 与 32+ 空）。盒顶 0 时墨 4..20 正好跨在外层视口上沿 12 上——
    # 选 60 会把整个墨段推到 0..8，全被裁掉，「12..32 该画的部分」就无从证明（本段第一次选 60 的读数）。
    NEST_SRC = "\n".join([
        'Column { id: "root", spacing: 0, padding: 12 }',
        'ScrollView { id: "outer", parent_id: "root", height: 220, padding: 0, direction: Vertical, scrollbar: Auto }',
        'ScrollView { id: "inner", parent_id: "outer", height: 80, padding: 0, direction: Vertical, scrollbar: Auto }',
        'ListTile { id: "t1", parent_id: "inner", title: "内层 1", trailing: ">" }',
        'ListTile { id: "t2", parent_id: "inner", title: "内层 2", trailing: ">" }',
        'ListTile { id: "t3", parent_id: "inner", title: "内层 3", trailing: ">" }',
        'ListTile { id: "o1", parent_id: "outer", title: "外层 1", trailing: ">" }',
        'ListTile { id: "o2", parent_id: "outer", title: "外层 2", trailing: ">" }',
        'ListTile { id: "o3", parent_id: "outer", title: "外层 3", trailing: ">" }',
        'ListTile { id: "o4", parent_id: "outer", title: "外层 4", trailing: ">" }',
        'ListTile { id: "o5", parent_id: "outer", title: "外层 5", trailing: ">" }',
        'ListTile { id: "o6", parent_id: "outer", title: "外层 6", trailing: ">" }',
    ])
    # M2-AU：内层视口下沿那一刀（E116 LIM-3 的前半）。M2-AQ 的 B3 试过 inner:22/24/28/32 四档、
    # 92..96 恒 0 —— 因为那几个样本**内层内容不够长**（6 个 tile 只到 156，内层下沿以下本来就没
    # 东西），读 0 是「本来就没有」而不是「裁掉了」（E115 通则 3 的同一类假绿）。
    # 这里只改一处：内层视口 60、内容 20×19 = 380 → 下沿（72）以下该画的那一截真的存在，
    # 「裁住 = 0 / 不裁 = 有墨」这才成为可判的命题（探针实测 P134 侧 0 对 0.0238）。
    AU_LONG_SRC = "\n".join([
        'Column { id: "root", spacing: 0, padding: 12 }',
        'ScrollView { id: "outer", parent_id: "root", height: 120, padding: 0, direction: Vertical }',
        'ScrollView { id: "inner", parent_id: "outer", height: 60, padding: 0, direction: Vertical }',
    ] + ['Text { id: "n%d", parent_id: "inner", text: "行 %d", size: 14 }' % (i, i)
         for i in range(1, 21)])
    # M2-AV：外层视口下沿（收 LIM-9）。NEST_LONG 的 outer 下只有 inner，且内层视口外的 n* 全是
    # vis=false，把 clip 全清也画不到 136..148 —— 那一带恒 0 不是画布底造成的。这里把 20 行 Text
    # 直接挂在 outer 下：n7（126..145）与 outer 视口（12..132）部分相交、vis=true，正是该被
    # outer 下沿裁掉一截的盒；盒表底随 n20 到 392，136..148 离画布底 244 像素。
    AV_DIRECT_SRC = "\n".join([
        'Column { id: "root", spacing: 0, padding: 12 }',
        'ScrollView { id: "outer", parent_id: "root", height: 120, padding: 0, direction: Vertical }',
    ] + ['Text { id: "n%d", parent_id: "outer", text: "行 %d", size: 14 }' % (i, i)
         for i in range(1, 21)])
    NEST_SPECS = [
        {"tag": "NEST", "source": NEST_SRC, "state": "scroll=outer:60,inner:48",
         "regions": [{"y0": 0, "y1": 12}, {"y0": 12, "y1": 32}],
         "rawProbes": [{"id": "t3", "y0": 0, "y1": 12}, {"id": "t3", "y0": 12, "y1": 24}]},
        {"tag": "NEST_OUTER", "source": NEST_SRC, "state": "scroll=outer:60",
         "regions": [{"y0": 0, "y1": 12}]},
        {"tag": "NEST_OFF", "source": NEST_SRC, "state": "",
         "regions": [{"y0": 12, "y1": 60}],
         # 反向证据要取**可见**的 tile：无偏移时 t3（108..156）滚出 inner 视口（12..92）、根本不画，
         # 拿它当对照会读到 0。t2 在 60..108 可见，墨段（盒顶 +4..+16）= 64..76，正是同相对位置。
         "rawProbes": [{"id": "t2", "y0": 64, "y1": 76}]},
        {"tag": "NEST_INNER", "source": NEST_SRC, "state": "scroll=inner:28",
         "regions": [{"y0": 0, "y1": 12}, {"y0": 12, "y1": 60}]},
        # 这一屏原本还想咬**内层视口下沿**（92）那一刀，实测做不到：ListTile 的墨带只有
        # 盒顶 +4..+8（4px 高，「内层 3」三个字），而 92 以下的 o1（92..140）墨从 96 起、
        # x 范围与 t3 完全重叠 —— 逐 2px 试了 inner:22/24/28/32 四档，92..96 恒 0。
        # 恒 0 的判据就是假判据（E115 通则 3），所以撤掉，记为可信基 LIM-3（规格卡 §6）。
        # 内层那一刀仍被 P126b 咬住：0..12 同时在内外两层视口之外，少任一层都会出现墨。
        # M2-AU：内层下沿（LIM-3）——只把内层内容拉长，其余与 NEST 同构。
        {"tag": "NEST_LONG", "source": AU_LONG_SRC, "state": "",
         "rawProbes": [{"id": "inner", "y0": 16, "y1": 28},      # 内层内部：该画
                       {"id": "inner", "y0": 76, "y1": 88},      # 内层下沿（72）以下：该裁
                       {"id": "outer", "y0": 136, "y1": 148}]},   # 外层下沿（132）以下（不作判据，见读数段）
        # M2-AV：外层视口下沿（收 LIM-9）——直接挂在 outer 下的 20 行 Text；n7（126..145）
        # 与视口（12..132）部分相交且 vis=true，下沿以下 136..148 在无裁剪时才有墨。
        {"tag": "AV_DIRECT", "source": AV_DIRECT_SRC, "state": "",
         "rawProbes": [{"id": "outer", "y0": 16, "y1": 28},      # 外层内部：该画
                       {"id": "outer", "y0": 136, "y1": 148}]},   # 外层下沿（132）以下：该裁
    ]
    # M2-AR：滚动条四个样本（同一列 12 行 Text，视口 h=120、内容 228、max=108 → thumbH=63）。
    # 为什么用 Text 而不是 ListTile：ListTile 铺白底 + 尾随 `>`，右侧带不干净；Text 只有左侧字，
    # 右侧 12px 是页底色，条色判据不会被别的东西串味。
    # 为什么走 `nest_spec` 通道：它要的语义恰好是「内联源 + 状态串 + 一套额外读数」，
    # 新造一条通道就是新代码、新回归面，而这条通道已经跑过两段（M2-AP/M2-AQ）。
    BAR_SRC = "\n".join([
        'Column { id: "root", spacing: 0, padding: 12 }',
        'ScrollView { id: "bar", parent_id: "root", height: 120, padding: 0, direction: Vertical, scrollbar: Auto }',
    ] + ['Text { id: "b%d", parent_id: "bar", text: "行 %d", size: 14 }' % (i, i) for i in range(1, 13)])
    BAR_SHORT = "\n".join([
        'Column { id: "root", spacing: 0, padding: 12 }',
        'ScrollView { id: "bar", parent_id: "root", height: 120, padding: 0, direction: Vertical, scrollbar: Auto }',
        'Text { id: "s1", parent_id: "bar", text: "一行", size: 14 }',
    ])
    BAR_HID = BAR_SRC.replace("scrollbar: Auto", "scrollbar: Hidden")
    BAR_MIN_SRC = "\n".join([
        'Column { id: "root", spacing: 0, padding: 12 }',
        'ScrollView { id: "bar", parent_id: "root", height: 20, padding: 0, direction: Vertical, scrollbar: Auto }',
    ] + ['Text { id: "m%d", parent_id: "bar", text: "行 %d", size: 14 }' % (i, i) for i in range(1, 21)])
    # M2-AX：LIM-7 的溢出量样本。vh=8 时正常钳位 barH=8（无溢出）；去掉钳位（BAR-7）后 barH=24
    # → 溢出 16 > 旧 spill 的 12px 窗口（spill 只能读到 0.3333，与「恰好盖满 12px」同值），overPx 读 16。
    BAR_TINY_SRC = "\n".join([
        'Column { id: "root", spacing: 0, padding: 12 }',
        'ScrollView { id: "bar", parent_id: "root", height: 8, padding: 0, direction: Vertical, scrollbar: Auto }',
    ] + ['Text { id: "t%d", parent_id: "bar", text: "行 %d", size: 14 }' % (i, i) for i in range(1, 21)])
    BAR_TILE_SRC = "\n".join([
        'Column { id: "root", spacing: 0, padding: 12 }',
        'ScrollView { id: "bar", parent_id: "root", height: 160, padding: 0, direction: Vertical, scrollbar: Auto }',
    ] + ['ListTile { id: "l%d", parent_id: "bar", title: "第 %d 项", subtitle: "说明 %d" }' % (i, i, i)
         for i in range(1, 9)])
    # M2-AY：LIM-8 的浅色第三色样本。disabled Button 的底 #f1f5f9 = (241,245,249) 在旧 isNear(≥240)
    # 下被判成底色（1188 像素漏读）；按已知色距离（距纯白 ≤3 才判底）应算第三色。
    LIGHT_SRC = "\n".join([
        'Column { id: "root", spacing: 0, padding: 12 }',
        'ScrollView { id: "bar", parent_id: "root", height: 120, padding: 0, direction: Vertical, scrollbar: Auto }',
        'Button { id: "b1", parent_id: "bar", label: "禁用按钮", enabled: false, width: 336 }',
    ] + ['Text { id: "u%d", parent_id: "bar", text: "行 %d", size: 14 }' % (i, i) for i in range(2, 8)])
    BAR_STYLE_SRC = "\n".join([
        'Column { id: "root", spacing: 8, padding: 12 }',
        'ScrollView { id: "a", parent_id: "root", height: 120, padding: 0, direction: Vertical, scrollbar: Thin }',
        'ScrollView { id: "b", parent_id: "root", height: 120, padding: 0, direction: Vertical, scrollbar: Rounded }',
    ] + sum([['Text { id: "a%d", parent_id: "a", text: "甲 %d", size: 14 }' % (i, i),
              'Text { id: "b%d", parent_id: "b", text: "乙 %d", size: 14 }' % (i, i)]
             for i in range(1, 13)], []))
    BAR_THIN = BAR_SRC.replace("scrollbar: Auto", "scrollbar: Thin")
    BAR_SPECS = [
        {"tag": "BAR0", "source": BAR_SRC, "state": ""},
        {"tag": "BARMAX", "source": BAR_SRC, "state": "scroll=bar:999"},
        {"tag": "BARSHORT", "source": BAR_SHORT, "state": ""},
        {"tag": "BARHID", "source": BAR_HID, "state": ""},
        {"tag": "BARTHIN", "source": BAR_THIN, "state": ""},
        # M2-AS：两条可信基的样本（LIM-4 的 24 下限与视口上限、LIM-5 的两种样式同屏）。
        # BARMIN：视口 h=20、内容 20×19=380、max=360 → thumb 算 2 → 抬 24 → **必须钳回 20**。
        # 一支不执行都能读到：不抬 → 条高 2；不钳 → 条 24 高、溢出视口 4 像素（`spill` 读数）。
        {"tag": "BARMIN", "source": BAR_MIN_SRC, "state": ""},
        # M2-AX：LIM-7 溢出量样本（vh=8，正常钳位 barH=8；BAR-7 下 barH=24 → overPx 16 > 12px 窗口）。
        {"tag": "BARTINY", "source": BAR_TINY_SRC, "state": ""},
        # BARSTYLE：同屏 a=Thin、b=Rounded（纵向堆叠，x/w 相同：12 / 336）。
        # 实测 `Row` 并排拿不到两条宽度（第一个吃满 336、第二个宽 0，`_probe_as2.mjs`），
        # 纵向堆叠反而更干净：右缘相同，左缘差就是宽度的差。
        {"tag": "BARSTYLE", "source": BAR_STYLE_SRC, "state": ""},
        # M2-AT：带内「第三色」的样本（LIM-6）。8 个带分隔线的 ListTile 撑到内容高于视口：
        # 条 12..62 在上、分隔线 75..140 在下，`rowsBoth` = 0（与 10_feed 的 3 构成分辨力证据）。
        {"tag": "BARTILE", "source": BAR_TILE_SRC, "state": ""},
        # M2-AY：LIM-8 浅色第三色样本（disabled Button 底 241/245/249，state 必须带 disabled=b1）。
        {"tag": "LIGHT", "source": LIGHT_SRC, "state": "disabled=b1"},
    ]
    # M2-BA（借 CUI 的浮层层序）：遮罩下的后置层必须被蒙灰、遮罩上的保持原色。
    # 同一份声明里同时有：遮罩下（Dialog 外、整屏遮罩内）的背景 Tabs 指示条与 ScrollView 滚动条，
    # 以及 Dialog 内（遮罩之上）的 Tabs 指示条与滚动条。root 宽 520 > Dialog max_width 320，
    # 于是背景左右各有一块可见区（不在 Dialog 矩形里、但在遮罩里）。像素点按逻辑坐标取。
    MASKOV_SRC = "\n".join([
        'Stack { id: "root", padding: 0, width: Px(520) }',
        'Column { id: "bg", parent_id: "root", spacing: 0, padding: 12 }',
        'Tabs { id: "tabs_bg", parent_id: "bg", active: 0 }',
        'Button { id: "ta", parent_id: "tabs_bg", label: "全部", variant: Ghost }',
        'Button { id: "tb", parent_id: "tabs_bg", label: "已付", variant: Ghost }',
        'ScrollView { id: "feed", parent_id: "bg", height: 120, padding: 0, direction: Vertical, scrollbar: Auto }',
    ] + ['Text { id: "r%d", parent_id: "feed", text: "行 %d", size: 14 }' % (i, i) for i in range(1, 9)] + [
        'Dialog { id: "dlg", parent_id: "root", title: "确认", mask: true }',
        'Column { id: "dbody", parent_id: "dlg" }',
        'Tabs { id: "tabs_in", parent_id: "dbody", active: 0 }',
        'Button { id: "ia", parent_id: "tabs_in", label: "甲", variant: Ghost }',
        'Button { id: "ib", parent_id: "tabs_in", label: "乙", variant: Ghost }',
        'ScrollView { id: "dscroll", parent_id: "dbody", height: 60, padding: 0, direction: Vertical, scrollbar: Auto }',
    ] + ['Text { id: "q%d", parent_id: "dscroll", text: "内 %d", size: 14 }' % (i, i) for i in range(1, 9)])
    MASKOV_SPECS = [
        {"tag": "MASKOV", "source": MASKOV_SRC, "state": "",
         "pixProbes": [
             {"name": "bg_ind", "x": 50, "y": 51},
             {"name": "bg_base", "x": 450, "y": 51},
             {"name": "bg_bar", "x": 502, "y": 80},
             {"name": "fg_ind", "x": 200, "y": 96},
             {"name": "fg_bar", "x": 390, "y": 105},
         ]},
    ]
    # M2-BE：焦点环（第 38 字段 fo + 两侧 2px INK 内描边）。两个 Ghost Button 纵向：
    # go(12,12,120,44) 带 focus=go → 环带 2 逻辑像素 INK；other(12,64,120,44) 无环。
    # 探针：环顶/环左 = INK；内侧 (100,20) 非 INK；未聚焦 other 顶边 (72,65) 非 INK。
    FOCUS_SRC = "\n".join([
        'Column { id: "root", spacing: 8, padding: 12 }',
        'Button { id: "go", parent_id: "root", label: "焦点", variant: Ghost, width: Px(120), height: Px(44), on_tap: "hide:tip" }',
        'Button { id: "other", parent_id: "root", label: "别的", variant: Ghost, width: Px(120), height: Px(44) }',
        'Text { id: "tip", parent_id: "root", text: "提示", size: 12 }',
    ])
    FOCUS_SPECS = [
        {"tag": "FOCUS", "source": FOCUS_SRC, "state": "focus=go",
         "pixProbes": [
             {"name": "ring_top", "x": 72, "y": 13},
             {"name": "ring_left", "x": 13, "y": 34},
             {"name": "inner", "x": 100, "y": 20},
             {"name": "other_top", "x": 72, "y": 65},
         ]},
    ]
    # M2-BI：悬停环（第 39 字段 hv + 两侧 1px #94a3b8 内描边）。与 FOCUS 同形：两个 Ghost Button 纵向，
    # go(12,12,120,44) 带 hover=go → 环带 1 逻辑像素 #94a3b8；other(12,64,120,44) 无环。
    # 探针：环顶/环左 = HOVER；内侧 (100,20) 非 HOVER；未悬停 other 顶边 (72,64) 非 HOVER。
    HOVER_SRC = "\n".join([
        'Column { id: "root", spacing: 8, padding: 12 }',
        'Button { id: "go", parent_id: "root", label: "悬停", variant: Ghost, width: Px(120), height: Px(44), on_tap: "hide:tip" }',
        'Button { id: "other", parent_id: "root", label: "别的", variant: Ghost, width: Px(120), height: Px(44), on_tap: "hide:tip" }',
        'Text { id: "tip", parent_id: "root", text: "提示", size: 12 }',
    ])
    HOVER_SPECS = [
        {"tag": "HOVER", "source": HOVER_SRC, "state": "hover=go",
         "pixProbes": [
             {"name": "ring_top", "x": 72, "y": 12},
             {"name": "ring_left", "x": 12, "y": 34},
             {"name": "inner", "x": 100, "y": 20},
             {"name": "other_top", "x": 72, "y": 64},
         ]},
    ]
    # M2-BJ：按下环（第 40 字段 pr + 两侧 2px #475569 内描边）。与 HOVER 同形：两个 Ghost Button 纵向，
    # go(12,12,120,44) 带 hover=go;press=go → 环带 2 逻辑像素 #475569（悬停 1px 先画、按下 2px 后画盖住它）；
    # other(12,64,120,44) 无环。探针：环顶 1/2 行与环左 = PRESS；内侧 (100,20) 非 PRESS；未按下 other 顶边 (72,64) 非 PRESS。
    PRESS_SRC = "\n".join([
        'Column { id: "root", spacing: 8, padding: 12 }',
        'Button { id: "go", parent_id: "root", label: "按下", variant: Ghost, width: Px(120), height: Px(44), on_tap: "hide:tip" }',
        'Button { id: "other", parent_id: "root", label: "别的", variant: Ghost, width: Px(120), height: Px(44), on_tap: "hide:tip" }',
        'Text { id: "tip", parent_id: "root", text: "提示", size: 12 }',
    ])
    PRESS_SPECS = [
        {"tag": "PRESS", "source": PRESS_SRC, "state": "hover=go;press=go",
         "pixProbes": [
             {"name": "ring_top", "x": 72, "y": 12},
             {"name": "ring_top2", "x": 72, "y": 13},
             {"name": "ring_left", "x": 12, "y": 34},
             {"name": "inner", "x": 100, "y": 20},
             {"name": "other_top", "x": 72, "y": 64},
         ]},
    ]
    # M2-BL：图形件颜色（Divider.color / Icon.color → Box.ink → 两侧绘制）。
    # Column(spacing 8, padding 12)：div(12,12,120,2) 红、ic(12,22,24,24) 蓝、plain(12,54,120,2) 默认、ic_plain(12,64,24,24) 默认。
    # 探针：div_color=(60,12) = #dc2626、icon_color=(24,34) = #2563eb；plain_div=(60,54) 远离红、plain_icon=(24,76) 远离蓝。
    DIVICON_SRC = "\n".join([
        'Column { id: "root", spacing: 8, padding: 12 }',
        'Divider { id: "div", parent_id: "root", thickness: 2, width: Px(120), color: Named("error") }',
        'Icon { id: "ic", parent_id: "root", size: 24, color: Rgb(37, 99, 235) }',
        'Divider { id: "plain", parent_id: "root", thickness: 2, width: Px(120) }',
        'Icon { id: "ic_plain", parent_id: "root", size: 24 }',
    ])
    DIVICON_SPECS = [
        {"tag": "DIVICON", "source": DIVICON_SRC, "state": "",
         "pixProbes": [
             {"name": "div_color", "x": 60, "y": 12},
             {"name": "icon_color", "x": 24, "y": 34},
             {"name": "plain_div", "x": 60, "y": 54},
             {"name": "plain_icon", "x": 24, "y": 76},
         ]},
    ]
    # M2-BM：Avatar.shape（Circle/Rounded/Square → 第 41 盒字段 shape → 两侧绘制）。
    # Column(spacing 8, padding 12)：四个 64×64 Avatar 纵向（不写 / Circle / Rounded / Square）。
    # 探针：默认与 Circle 角点非 MUTED、中心 MUTED；Rounded 角点非 MUTED、round_near 与中心 MUTED；Square 角点与中心 MUTED。
    AVSHAPE_SRC = "\n".join([
        'Column { id: "root", spacing: 8, padding: 12 }',
        'Avatar { id: "av_none", parent_id: "root", src: "a.png", size: 64 }',
        'Avatar { id: "av_circle", parent_id: "root", src: "b.png", size: 64, shape: Circle }',
        'Avatar { id: "av_round", parent_id: "root", src: "c.png", size: 64, shape: Rounded }',
        'Avatar { id: "av_square", parent_id: "root", src: "d.png", size: 64, shape: Square }',
    ])
    AVSHAPE_SPECS = [
        {"tag": "AVSHAPE", "source": AVSHAPE_SRC, "state": "",
         "pixProbes": [
             {"name": "default_corner", "x": 12, "y": 12},
             {"name": "default_center", "x": 44, "y": 44},
             {"name": "circle_corner", "x": 12, "y": 84},
             {"name": "circle_center", "x": 44, "y": 116},
             {"name": "round_corner", "x": 12, "y": 156},
             {"name": "round_near", "x": 16, "y": 158},
             {"name": "round_center", "x": 44, "y": 188},
             {"name": "square_corner", "x": 12, "y": 228},
             {"name": "square_center", "x": 44, "y": 260},
         ]},
    ]
    NEST_SPECS = NEST_SPECS + BAR_SPECS + MASKOV_SPECS + FOCUS_SPECS + HOVER_SPECS + PRESS_SPECS + DIVICON_SPECS + AVSHAPE_SPECS

    CK = {"ok": False, "why": "未加载"}
    _ckp = ROOT / "tools" / "canvas_kind.py"
    if not _ckp.exists():
        CK["why"] = "tools/canvas_kind.py 不存在"
    else:
        try:
            import importlib.util as _ilu3
            _spec3 = _ilu3.spec_from_file_location("canvas_kind", _ckp)
            _mod3 = _ilu3.module_from_spec(_spec3)
            _spec3.loader.exec_module(_mod3)
            CK = _mod3.collect(chart_spec=[CHART_SPEC, CHART_SPEC2],
                    rich={"md": _mod3.MD_SAMPLE, "mm": _mod3.MM_SAMPLE},
                    scroll_spec=SCROLL_SPECS, nest_spec=NEST_SPECS)
        except Exception as e:
            CK = {"ok": False, "why": ("canvas_kind 抛错：" + repr(e))[:160]}

    ks = CK.get("screens") or {}

    def kper(tag, kind=None):
        return [p for p in ((ks.get(tag) or {}).get("per") or [])
                if (kind is None or p["kind"] == kind) and (p.get("cov") or 0) >= 0.9]

    def kcorners(p):
        return [p.get(k) for k in ("tl", "tr", "bl", "br")]

    def klum(c):
        return (c[0] + c[1] + c[2]) / 3.0 if c else None

    ALL_K = {t: kper(t) for t in ks}
    imgs = [(t, p) for t in ks for p in ALL_K[t] if p["kind"] == "Image"]
    # 无遮罩的屏：05_dialog 的遮罩会改底色，那里「下半行有没有字」不可判（样本不适用，不是判据弱）
    clean = [t for t in ks if not any(p["kind"] == "Dialog" for p in (ks[t].get("per") or []))]
    tiles = [p for t in clean for p in ALL_K[t] if p["kind"] == "ListTile"]
    subs = [p for p in tiles if p.get("sub")]
    nosub = [p for p in tiles if not p.get("sub")]
    divs = [p for t in ks for p in ALL_K[t] if p["kind"] == "Divider"]
    dlg = kper("05_dialog", "Dialog")
    MUTED_GRAY = (183, 187, 195)

    # P90 圆角真的裁掉了角：r=48 四角 ≤0.02；反向 r=-1（没写 radius）四角 ≥0.25
    sharp = [p for _, p in imgs if (p.get("radius") if p.get("radius") is not None else -1) == -1]
    r48 = [p for _, p in imgs if p.get("radius") == 48]
    p90 = bool(CK.get("ok")) and len(imgs) == 5 and len(sharp) == 2 and len(r48) == 1 \
        and all(max(kcorners(p)) <= 0.02 for p in r48) \
        and all(min(kcorners(p)) >= 0.25 for p in sharp)

    # P91 圆角越大角越空（单调）：按 radius 升序的四角均值必须单调不增，且首尾差 ≥0.25
    seq = sorted([((p.get("radius") if p.get("radius") is not None else -1),
                   round(sum(kcorners(p)) / 4.0, 3)) for _, p in imgs])
    mono = bool(seq) and all(seq[i][1] >= seq[i + 1][1] - 1e-9 for i in range(len(seq) - 1))
    p91 = bool(CK.get("ok")) and len(seq) == 5 and mono and seq[0][1] - seq[-1][1] >= 0.25

    # P92 图像本体在（占位块铺满、中心是 MUTED 灰，不是白）：center ≥0.95 且 centerAvg ≈ MUTED ±20
    p92 = bool(CK.get("ok")) and len(imgs) == 5 and all(
        (p.get("center") or 0) >= 0.95 and p.get("centerAvg")
        and all(abs(a - b) <= 20 for a, b in zip(p["centerAvg"], MUTED_GRAY))
        for _, p in imgs)

    # P93 Divider 真画线（整盒即线色，ink=1）；反向：同屏 ListTile 只该有字，ink ≤0.15
    p93 = bool(CK.get("ok")) and len(divs) == 5 \
        and all((p.get("ink") or 0) >= 0.95 for p in divs) \
        and all((p.get("ink") or 0) <= 0.15 for p in tiles)

    # P94 遮罩压暗整屏（盒外明显变暗）；反向：除 05_dialog 外的每一屏整屏都不是暗的。
    # 阈值 230 → **200**（M2-AI）：新增的 `12_loading` 里有一个 312×44 的主色按钮，
    # 占整屏 17.7%，把整屏均值从 255 拉到 231 上下——它没遮罩，只是「有一块大的深色」。
    # 「整屏够白」不是遮罩的反面，「整屏不发暗」才是；真遮罩的屏（05_dialog）outerAvg=152，
    # 200 这条线把它与「有大色块」的屏干净地分开。
    p94_avg = {t: (round(klum((ks[t] or {}).get("screenAvg")), 1)
                   if klum((ks[t] or {}).get("screenAvg")) is not None else None) for t in ks}
    p94 = bool(CK.get("ok")) and len(dlg) == 1 \
        and klum(dlg[0].get("outerAvg")) is not None and klum(dlg[0]["outerAvg"]) <= 180 \
        and all(v is not None and v >= 200 for t, v in p94_avg.items() if t != "05_dialog")

    # P95 遮罩之下对话框本身是亮的（内 − 外 亮度差 ≥60）
    p95 = bool(CK.get("ok")) and len(dlg) == 1 \
        and klum(dlg[0].get("innerAvg")) is not None and klum(dlg[0].get("outerAvg")) is not None \
        and klum(dlg[0]["innerAvg"]) - klum(dlg[0]["outerAvg"]) >= 60

    # P96 有 sub 的 ListTile 真画出第二行（row2 ≥0.005），且主行仍在（row1 ≥0.03）
    p96 = bool(CK.get("ok")) and len(subs) == 5 \
        and all((p.get("row1") or 0) >= 0.03 and (p.get("row2") or 0) >= 0.005 for p in subs)

    # P97 无 sub 的 ListTile 只有一行（row2 <0.003 且 row1 ≥0.02）——反向守卫，防「多画一行」
    p97 = bool(CK.get("ok")) and len(nosub) == 9 \
        and all(p.get("row2") is not None and p["row2"] < 0.003 and (p.get("row1") or 0) >= 0.02
                for p in nosub)

    # ===== M2-AH：字宽表从「判定输入」升级到「像素事实」（P98–P101）=====
    # M2-AC 修的是「两侧喂同一个 textW」（P82：判定 15/15 + 字宽 8/8），
    # 但那只证明**两侧算出来的数相等**，不证明这个数**够用**。
    # 声明宽度只有在 `>= 任一端实际 advance` 时，`textW <= w - 8` 才真的保证不溢出——
    # 否则判定说「装得下」，画出来却多出几个像素（D88 的第二层：判定一致了，量还是不够）。
    #
    # 实测（`.csiv/exp_textw2.py`，34 个带 label 的 Text/Button 盒）：
    #   旧两档系数（全角 1.0 / 半角 0.55）：2 条声明不够宽 ——
    #     `手冲咖啡壶 500ml` tw=166 而 canvas advance=168.52；`¥ 189` tw=60 / advC=60.82。
    #   逐字符表（`tools/char_adv.json`，k 取两端 advance 的较大者）后 34/34 成立，
    #     且墨迹（inkW）从未超过声明（max inkW-tw = 0.00）。
    ADVDOC = {}
    _advp = ROOT / "tools" / "char_adv.json"
    if _advp.exists():
        try:
            ADVDOC = json.loads(_advp.read_text(encoding="utf-8"))
        except Exception:
            ADVDOC = {}
    # M2-AI：`ld`（loading）的盒**不进这批样本**——它的设计就是「不画 label、只画弧」，
    # 拿它去问「墨迹够不够宽」是问错了对象（样本不适用，不是判据弱）。
    # 语料 12 屏共 38 个带 label 的 Text/Button，减掉 12_loading/pay 这 1 个 → 37。
    labelled = [p for t in ks for p in ALL_K[t]
                if p["kind"] in ("Text", "Button") and p.get("label") and p.get("inkW")
                and not p.get("ld")]
    LAB_N = 37
    tw_fn = tw_py
    if tw_fn is None or not ADVDOC.get("k"):
        p98 = p99 = p101 = False
        ah_note = "缺 Pillow tabs_text_w" if tw_fn is None else "缺 tools/char_adv.json"
    else:
        tri = [(p, tw_fn(p["label"], p.get("size") or 14)) for p in labelled]
        # P98 墨迹不超声明（声明是上界；超了说明判定会放行溢出）
        over = [(p["id"], round(p["inkW"] - tw, 2)) for p, tw in tri if p["inkW"] > tw + 2.0]
        p98 = len(tri) == LAB_N and not over
        # P99 声明不虚高（虚高会让「明明装得下」判成不画）
        low = [(p["id"], round(p["inkW"] / tw, 3)) for p, tw in tri if tw and p["inkW"] < tw * 0.70]
        p99 = len(tri) == LAB_N and not low
        # P101 声明 >= 两端 advance（这才是「不溢出」的不变量本身）
        badc = [(p["id"], tw, p.get("adv")) for p, tw in tri if p.get("adv") and tw < p["adv"]]
        badp = []
        for p, tw in tri:
            try:
                ap = float(_mod.font(p.get("size") or 14).getlength(p["label"]))
            except Exception:
                ap = None
            if ap is not None and tw < ap:
                badp.append((p["id"], tw, round(ap, 2)))
        p101 = len(tri) == LAB_N and not badc and not badp
        ah_note = (f"样本 {len(tri)}；墨迹超声明 {len(over)} 条；"
                   f"声明虚高(<0.70) {len(low)} 条；声明<advC {len(badc)} / <advP {len(badp)} 条")

    # P100 两侧字宽表逐项同源（这是 P82 的延伸：同表才谈得上同数）
    js_tab = None
    try:
        _jsrc = (ROOT / "assets" / "render" / "lumen_canvas.js").read_text(encoding="utf-8")
        import re as _re
        # 表里含 `{` 与 `}` 两个**键**（可打印 ASCII 都有），所以不能用 `[^}]*` 圈——
        # 会在 `"{"` 处提前截断，抽出 0 项（本段第一次就踩了：报「canvas 内联 0 项」）。
        # 表是单行字面量，贪婪到行内最后一个 `}` 再要求 `;` 结尾。
        _m = _re.search(r"const CHAR_ADV = (\{.*\});", _jsrc)
        js_tab = json.loads(_m.group(1)) if _m else None
    except Exception:
        js_tab = None
    py_tab = ADVDOC.get("k") or {}
    p100 = bool(py_tab) and js_tab == py_tab and len(py_tab) == 95
    diff100 = [k for k in set(list(py_tab) + list(js_tab or {}))
               if (py_tab.get(k) != (js_tab or {}).get(k))][:6]

    # ===== M2-AI：`Button.loading` 真参与（P102–P107）=====
    # 起点（`.csiv/exp_mai.mjs`，S0 口径）：`loading: true` 的按钮点下去 handled=true、
    # state 真的变了——与一个字都不写的按钮逐字段相同；盒表 31 字段里也没有任何 loading 痕迹。
    # 本轮要把它变成「拦得住 + 看得见」。判据必须同时钉住五件不同的事，缺一条就有一种假绿：
    #   1) 字真的没了（P102）——只加弧不擦字，P103 照样能绿；
    #   2) 环上真有一圈、且**缺一角**（P103）——整圈与 3/4 圈在语义上不同；
    #   3) 普通按钮没被一起改掉（P104）——否则「全擦字 + 全画圈」也能绿；
    #   4) 组合优先级 `enabled:false` 赢（P105，专图）——这条只在两处绘制代码里各写一遍；
    #   5) 几何一个像素不动（P106）——M2-J §70 三条约束里唯一能被测量的那条。
    # 观测口径（两侧同构，都不抄绘制端的 `r = min(w,h)/2 - 12`）：
    #   `core` = 以盒中心为心、d < 0.36·R（R = min(w,h)/2）内**与盒底色不同**的像素占比。
    #            字居中，直径约 8 逻辑像素的圆必落在字形行内；弧在 d ≈ 9..11，进不来。
    #   `quad` = 环带 0.30R–0.55R 按左上/右上/左下/右下分四个象限，各自的非底色占比。
    #            3/4 弧 → 三个象限高、左上一个近乎空；整圈 → 四个都高；没画 → 四个都低。
    #            带宽刻意放宽：44 高时覆盖 6.6–12.1（弧 9–11），36 高时覆盖 5.4–9.9（弧 6）。
    LD_SRC = "\n".join([
        'Column { id: "root", spacing: 12, padding: 24, width: Pct(100) }',
        'Text { id: "title", parent_id: "root", text: "确认订单", size: 20, weight: 600 }',
        'Button { id: "pay", parent_id: "root", label: "支付 ¥ 189", loading: true, '
        'width: Pct(100), on_tap: "hide:note" }',
        'Button { id: "cancel", parent_id: "root", label: "取消订单", variant: Ghost, width: Pct(100) }',
        'Text { id: "note", parent_id: "root", text: "支付中请不要关闭页面", size: 12 }',
    ])
    LD_WHY_SRC = "\n".join([
        'Column { id: "root", spacing: 12, padding: 24, width: Pct(100) }',
        'Button { id: "a_load", parent_id: "root", label: "提交", loading: true, width: Pct(100) }',
        'Button { id: "b_both", parent_id: "root", label: "提交", loading: true, enabled: false, '
        'width: Pct(100) }',
        'Button { id: "c_norm", parent_id: "root", label: "提交", width: Pct(100) }',
    ])

    def render_png(tag, src):
        """任意源码 → (Pillow 图, 盒表)。与 narrow_paint 同一条链，只是源码由调用方给。"""
        bj = CSIV / f"ld_boxes_{tag}.json"
        png = CSIV / f"ld_paint_{tag}.png"
        run = CSIV / f"_ld_{tag}.cjs"
        run.write_text(
            "const fs = require('fs');\n"
            "const code = fs.readFileSync('assets/render/lumen_api.js','utf8');\n"
            "const api = new Function(code + '; return {lumen_render};')();\n"
            f"const r = JSON.parse(api.lumen_render({json.dumps(src)}));\n"
            f"fs.writeFileSync({json.dumps(str(bj).replace(chr(92), '/'))},\n"
            "  JSON.stringify({screen:'M2-AI loading', nodes:r.boxes.length, boxes:r.boxes}, null, 1));\n",
            encoding="utf-8")
        rl = subprocess.run(["node", str(run.relative_to(ROOT))], cwd=str(ROOT),
                            capture_output=True, text=True, encoding="utf-8", errors="replace")
        if rl.returncode != 0:
            raise RuntimeError(f"取盒表失败(ld {tag})：{(rl.stderr or '')[-300:]}")
        d = json.loads(bj.read_text(encoding="utf-8"))
        pl = subprocess.run([sys.executable, "tools/paint_layout.py", str(bj), "-o", str(png)],
                            cwd=str(ROOT), capture_output=True, text=True,
                            encoding="utf-8", errors="replace")
        if pl.returncode != 0:
            raise RuntimeError(f"Pillow 画布失败(ld {tag})：{(pl.stderr or pl.stdout)[-300:]}")
        return Image.open(png).convert("RGB"), d

    def ld_mode(img, b):
        """盒内纵向中间带的众数色（不假设白底：primary 是白字蓝底，ghost 是白底蓝字）。"""
        c = Counter()
        y0, y1 = int((b["y"] + b["h"] * 0.2) * 2), int((b["y"] + b["h"] * 0.8) * 2)
        for yy in range(y0, y1):
            for xx in range(int(b["x"] * 2), int((b["x"] + b["w"]) * 2)):
                c[img.getpixel((xx, yy))] += 1
        return c.most_common(1)[0][0] if c else (255, 255, 255)

    def ld_span(img, b, ins=3):
        """中间带（20%–80%）非底色像素的**横向跨度**（逻辑像素）。与 canvas_kind 的 spanOf 同口径。

        三档区分（`.csiv/exp_mai2.json` 实测，312×44 的盒）：
          一排字  67.5（≈ 声明宽度 tw）
          一条弧  20.5（≈ 弧直径，与 label 长短无关）
          什么都没画 0.0
        """
        base = ld_mode(img, b)
        x0, x1 = 1e9, -1
        for yy in range(int((b["y"] + b["h"] * 0.2) * 2), int((b["y"] + b["h"] * 0.8) * 2)):
            for xx in range(int((b["x"] + ins) * 2), int((b["x"] + b["w"] - ins) * 2)):
                p = img.getpixel((xx, yy))
                if abs(p[0] - base[0]) + abs(p[1] - base[1]) + abs(p[2] - base[2]) > 60:
                    if xx < x0:
                        x0 = xx
                    if xx > x1:
                        x1 = xx
        return round((x1 - x0 + 1) / 2.0, 2) if x1 >= x0 else 0.0

    def ld_quad(img, b):
        """环带四片 [上左, 上右, 下左, 下右] 的非底色占比。与 canvas_kind 的 quadRatio 逐字同构。

        环带 `d ∈ [8.5, 12]` 且排除 `|dy| < 8.5`——关键就在这个排除：字的纵向墨迹只在 |dy| ≤ 8，
        排除之后**字对这四片的贡献恒为 0**（`exp_mai2.json` 的 `text` 行就是全 0），
        于是四片只可能被弧点亮。实测：3/4 弧 → [0.00, 0.38, 0.37, 0.38]；整圈 → 四片 0.37；无弧 → 全 0。
        """
        cx, cy = b["x"] + b["w"] / 2.0, b["y"] + b["h"] / 2.0
        base = ld_mode(img, b)

        def diff(p):
            return abs(p[0] - base[0]) + abs(p[1] - base[1]) + abs(p[2] - base[2])

        n_q = [0, 0, 0, 0]
        h_q = [0, 0, 0, 0]
        for yy in range(int(b["y"] * 2), int((b["y"] + b["h"]) * 2)):
            for xx in range(int(b["x"] * 2), int((b["x"] + b["w"]) * 2)):
                dx, dy = xx / 2.0 - cx, yy / 2.0 - cy
                if abs(dy) < 8.5:
                    continue
                d = math.hypot(dx, dy)
                if d < 8.5 or d > 12:
                    continue
                q = (0 if dy < 0 else 2) + (0 if dx < 0 else 1)
                n_q[q] += 1
                if diff(img.getpixel((xx, yy))) > 60:
                    h_q[q] += 1
        return [(h_q[i] / float(n_q[i])) if n_q[i] else None for i in range(4)]

    # 两个绝对阈值，都来自上面的三档实测：弧 20.5 / 字 ≥ 26（2 个汉字 14 号 = 28）。
    SPAN_ARC_MAX = 24.0     # ≤ 24 → 横向只有一条弧
    SPAN_TXT_MIN = 26.0     # ≥ 26 → 横向是一排字

    def is_arc3(q):
        """3/4 弧：上左空（≤0.06），其余三片都亮（≥0.15）。缺口必须在**左上**——
        两侧绘制都从 12 点顺时针画到 9 点，缺口落在左上；这条同时抓住「画整圈」（上左不空）。"""
        return bool(q) and q[0] is not None and q[0] <= 0.06 and \
            all((x is not None and x >= 0.15) for x in q[1:])

    def no_arc(q):
        return bool(q) and all((x is not None and x <= 0.06) for x in q)

    ld_img, ld_doc = render_png("corpus", LD_SRC)
    ldb = {b["id"]: b for b in ld_doc["boxes"]}
    wh_img, wh_doc = render_png("why", LD_WHY_SRC)
    whb = {b["id"]: b for b in wh_doc["boxes"]}

    p102 = p103 = p104 = p105 = p106 = p107 = False
    ld_note = ""
    ld_why_note = ""
    ld_ck_note = ""
    if not all(k in ldb for k in ("pay", "cancel")):
        ld_note = "盒表缺 pay/cancel"
    else:
        pay_span, pay_quad = ld_span(ld_img, ldb["pay"]), ld_quad(ld_img, ldb["pay"])
        can_span, can_quad = ld_span(ld_img, ldb["cancel"]), ld_quad(ld_img, ldb["cancel"])
        # P102 横向只剩一条弧（字没了）。弧的直径 20.5 与 label 长短无关，所以「≤24」不会误伤
        p102 = pay_span <= SPAN_ARC_MAX
        # P103 环上有一圈且缺左上角（整圈会让上左不空 → 红；没画 → 其余三片不亮 → 红）
        p103 = is_arc3(pay_quad)
        # P104 反向：普通按钮横向是一排字、环上全空
        p104 = (can_span >= SPAN_TXT_MIN) and no_arc(can_quad)
        # P106 几何不变：两个 `Pct(100)` 按钮的 w/h 逐字段全等
        p106 = (ldb["pay"]["w"], ldb["pay"]["h"]) == (ldb["cancel"]["w"], ldb["cancel"]["h"])
        ld_note = (f"pay span={pay_span} quad={[None if q is None else round(q, 3) for q in pay_quad]}；"
                   f"cancel span={can_span} quad={[None if q is None else round(q, 3) for q in can_quad]}；"
                   f"w/h={ldb['pay']['w']}×{ldb['pay']['h']} vs "
                   f"{ldb['cancel']['w']}×{ldb['cancel']['h']}")
        # P105 组合优先级：loading→弧；loading+disabled→禁用外观（字在、无弧）；normal→字在、无弧
        if all(k in whb for k in ("a_load", "b_both", "c_norm")):
            a_span, a_quad = ld_span(wh_img, whb["a_load"]), ld_quad(wh_img, whb["a_load"])
            b_span, b_quad = ld_span(wh_img, whb["b_both"]), ld_quad(wh_img, whb["b_both"])
            c_span, c_quad = ld_span(wh_img, whb["c_norm"]), ld_quad(wh_img, whb["c_norm"])
            p105 = (a_span <= SPAN_ARC_MAX and is_arc3(a_quad)
                    and b_span >= SPAN_TXT_MIN and no_arc(b_quad)
                    and c_span >= SPAN_TXT_MIN and no_arc(c_quad))
            _f = lambda s, q: f"{s}/{[None if x is None else round(x, 2) for x in q]}"
            ld_why_note = f"a(load)={_f(a_span, a_quad)} b(both)={_f(b_span, b_quad)} c(norm)={_f(c_span, c_quad)}"
        else:
            ld_why_note = "专图盒表缺 a_load/b_both/c_norm"
        # P107 canvas 侧同构（依赖 canvas_kind 的 inkW/quad）
        ld_ck = [p for p in (ks.get("12_loading") or {}).get("per") or [] if p["kind"] == "Button"]
        byc = {p["id"]: p for p in ld_ck}
        if byc.get("pay") and byc.get("cancel"):
            _pw, _cw = byc["pay"].get("inkW"), byc["cancel"].get("inkW")
            p107 = (_pw is not None and _pw <= SPAN_ARC_MAX and is_arc3(byc["pay"].get("quad"))
                    and _cw is not None and _cw >= SPAN_TXT_MIN and no_arc(byc["cancel"].get("quad")))
            ld_ck_note = (f"canvas pay inkW={_pw} quad={byc['pay'].get('quad')}；"
                          f"cancel inkW={_cw} quad={byc['cancel'].get('quad')}")
        else:
            ld_ck_note = "12_loading 里没有 pay/cancel 的 Button 读数"

    cpx_why = "" if CPX.get("ok") else str(CPX.get("why") or "未知")[:90]
    ck_why = "" if CK.get("ok") else str(CK.get("why") or "未知")[:90]
    # M2-BH A′（双轨）：Canvas2D 文字能力缺口（Obscura 0.3.0）走逐判据 SKIP；几何判据仍真跑。
    # 口径：Chrome = 154 项计分轨；Podman/Obscura = 截图 + 几何验证轨；SKIP 带原因、绝不计绿。
    cpx_caps = CPX.get("caps") or {}
    ck_caps = CK.get("caps") or {}
    TEXT_GAP_PREFIXES = (
        "M2-AG ListTile 两行",
        "M2-AG ListTile 单行",
        "M2-AG Image 本体铺满",
        "M2-AH 墨迹不超声明",
        "M2-AH 声明不虚高",
        "M2-AH 声明 ≥ 两端 advance",
        "M2-AI canvas 侧同构",
        "M2-AK TextField 占位符按 advance 画",
        "M2-AK TextField 边框闭合 + 灰占位符 vs 墨真值",
        "M2-AN 标题分级",
        "M2-AN 代码块底比字浅 20+",
        "M2-AN 节点有框有字且居中",
    )
    canvas_text_gap = (ck_caps.get("text") is False) or (cpx_caps.get("text") is False)
    text_gap_why = ("canvas-text-gap：Canvas2D 文字排版/字体缺口（Obscura 0.3.0；仅截图补偿，不进 154 计分）"
                    if canvas_text_gap else "")

    checks += [
        (f"M2-AG Image 圆角裁角（r=48 四角 {[kcorners(p) for p in r48]} ≤0.02；"
         f"反向 r=-1 四角 ≥0.25：{[kcorners(p) for p in sharp]}）", p90),
        (f"M2-AG Image 圆角单调（radius→角均值 {seq}，须单调不增且首尾差 ≥0.25）", p91),
        (f"M2-AG Image 本体铺满（5 处 center={[(t, p.get('center')) for t, p in imgs]} ≥0.95、"
         f"中心色 ≈MUTED{MUTED_GRAY}）", p92),
        (f"M2-AG Divider 画成线（5 处 ink={[p.get('ink') for p in divs]} ≥0.95；"
         f"反向 ListTile ink ≤0.15：max={max([p.get('ink') or 0 for p in tiles] or [0])}）", p93),
        (f"M2-AG 遮罩压暗盒外（05_dialog 盒外亮度 "
         f"{round(klum(dlg[0]['outerAvg']), 1) if len(dlg) == 1 and dlg[0].get('outerAvg') else '—'} ≤180；"
         f"反向其余 {max(0, len(p94_avg) - 1)} 屏整屏亮度 ≥200：最低 "
         f"{min([v for t, v in p94_avg.items() if t != '05_dialog' and v is not None], default='—')}）", p94),
        (f"M2-AG 遮罩下对话框仍亮（内 − 外 ≥60："
         f"{round(klum(dlg[0]['innerAvg']) - klum(dlg[0]['outerAvg']), 1) if len(dlg) == 1 and dlg[0].get('innerAvg') and dlg[0].get('outerAvg') else '—'}）", p95),
        (f"M2-AG ListTile 两行（有 sub {len(subs)} 盒 row2 "
         f"{[p.get('row2') for p in subs]} ≥0.005、row1 ≥0.03）", p96),
        (f"M2-AG ListTile 单行（无 sub {len(nosub)} 盒 row2 "
         f"{[p.get('row2') for p in nosub]} <0.003、row1 ≥0.02）", p97),
    ]
    checks += [
        (f"M2-AH 墨迹不超声明（inkW ≤ tw+2：{ah_note}）", p98),
        ("M2-AH 声明不虚高（inkW ≥ tw×0.70："
         f"最小比值 {round(min([p['inkW'] / tw_fn(p['label'], p.get('size') or 14) for p, tw in tri]), 3) if tw_fn and labelled else '—'}）"
         if tw_fn and labelled else "M2-AH 声明不虚高（读数占位为空）", p99),
        (f"M2-AC 字宽表逐项同源（tools/char_adv.json {len(py_tab)} 项 vs canvas 内联 {len(js_tab or {})} 项；"
         f"差异 {diff100 if diff100 else '无'}）", p100),
        (f"M2-AH 声明 ≥ 两端 advance（{len(tri)} 个 label：tw ≥ canvas measureText 且 ≥ Pillow textlength）", p101),
    ]
    checks += [
        (f"M2-AI loading 按钮不画字（span ≤ {SPAN_ARC_MAX}：{ld_note or '读数占位为空'}）", p102),
        (f"M2-AI loading 环上三高一低、缺在左上（quad：{ld_note or '读数占位为空'}）", p103),
        (f"M2-AI 反向守卫：普通按钮有字、无弧（{ld_note or '读数占位为空'}）", p104),
        (f"M2-AI enabled:false 压过 loading（专图三按钮 span/quad：{ld_why_note or '读数占位为空'}）", p105),
        (f"M2-AI loading 不改几何（{ld_note or '读数占位为空'}）", p106),
        (f"M2-AI canvas 侧同构（{ld_ck_note or '读数占位为空'}）", p107),
    ]
    # ===== M2-AK：TextField 的占位符与边框（P108–P109）=====
    # 起点（D94）：TextField 5 个样本没有任何像素判据。卡点不在「量什么」，而在**怎么量**——
    # 占位符字与四边闭合的边框在同一个盒里，`spanOf` 的「非底色跨度」会把左右竖边一起量进去。
    # 实测（`.csiv/_probe_ak.json`，5 个样本，见 `.csiv/_show_ak.py`）：
    #   不内缩的 `inkW` 全部 = 312 = 盒宽（5/5）：这一档量到的是框，不是字；
    #   内缩 5 的 `inkWi` / canvas measureText：0.916 / 0.921 / 0.946 / 1.000 / 0.996。
    #   差的不是误差——全角括号的 advance 含两侧 bearing，墨迹比 advance 窄，所以阈值给 0.85 不贴边。
    #   字色 `dark`：ph=True 的 4 个盒 = 164.7（#9ca3af 的亮度），ph=False 的 1 个 = 26.7（INK）——差 138。
    # 两条判据各钉住一件不同的事，缺一条就有一种假绿：
    #   P108 字的**宽度**对（不画 → 0；画大 → 超 adv；画小 → 低于 0.85·adv），
    #        并反向要求「不内缩那一档必须量到边框」——否则这一段的立足点（边框会污染）没有证据；
    #   P109 字的**颜色分层**（占位符灰 / 真值墨）+ **边框闭合**（左右竖边真的在）。
    #        「占位符和值同一个颜色」在宽度上完全看不出来，只能靠颜色。
    tfd = [p for t in ks for p in (ks[t].get("per") or [])
           if p["kind"] == "TextField" and (p.get("cov") or 0) >= 0.9]
    TF_N = 5
    tfd_ph = [p for p in tfd if p.get("ph")]
    tfd_val = [p for p in tfd if not p.get("ph")]
    over_w = [(p["id"], round(p["inkWi"] - p["adv"], 2)) for p in tfd
              if p.get("inkWi") is not None and p.get("adv") and p["inkWi"] > p["adv"] + 2.0]
    low_w = [(p["id"], round(p["inkWi"] / p["adv"], 3)) for p in tfd
             if p.get("inkWi") is not None and p.get("adv") and p["inkWi"] < p["adv"] * 0.85]
    # 反向守卫：不内缩那一档必须量到边框（≈ 盒宽），否则「必须内缩」这件事没有证据。
    # 触发器：若某天 TextField 改成无边框（或边框内缩 ≥3），这条会红——那是口径变更，不是回归。
    no_edge = [p["id"] for p in tfd if p.get("inkW") is None or p["inkW"] < p["w"] - 2]
    # 空读数不是合规：字完全没画时 `inkWi` 是 null，over/low 两条都沉默——那会变成假绿。
    no_ink = [p["id"] for p in tfd if p.get("inkWi") is None or not p.get("adv")]
    p108 = (len(tfd) == TF_N and not over_w and not low_w and not no_edge and not no_ink)
    closed = [p["id"] for p in tfd
              if (p.get("edgeL") or 0) < 0.3 or (p.get("edgeR") or 0) < 0.3]
    ph_dark = [p.get("dark") for p in tfd_ph]
    val_dark = [p.get("dark") for p in tfd_val]
    # 灰占位符的亮度区间是双边的：只给下界时「一个字都不画」（最暗=白底 255）也会过。
    ph_ok = bool(ph_dark) and all(d is not None and 140 <= d <= 220 for d in ph_dark)
    val_ok = bool(val_dark) and all(d is not None and d <= 100 for d in val_dark)
    gap = (min(ph_dark) - max(val_dark)) if (ph_ok and val_ok) else None
    p109 = (len(tfd) == TF_N and not closed and ph_ok and val_ok
            and gap is not None and gap >= 40)
    ak_note = (f"样本 {len(tfd)}（占位符 {len(tfd_ph)} / 真值 {len(tfd_val)}）；"
               f"超 adv {len(over_w)} 条 / 窄于 0.85·adv {len(low_w)} 条 / "
               f"未量到边框 {len(no_edge)} 条 / 无字读数 {len(no_ink)} 条；"
               f"inkWi÷adv {[round(p['inkWi'] / p['adv'], 3) for p in tfd if p.get('adv') and p.get('inkWi') is not None]}；"
               f"dark 占位符 {ph_dark} / 真值 {val_dark}")
    checks += [
        (f"M2-AK TextField 占位符按 advance 画（inkWi ≤ adv+2 且 ≥0.85·adv；{ak_note}）", p108),
        (f"M2-AK TextField 边框闭合 + 灰占位符 vs 墨真值（左右竖边 ≥0.3；"
         f"dark 差 {gap if gap is not None else '—'} ≥40）", p109),
    ]
    # M2-AE：判据名固定成「读数占位为空」的形态，原因只在 [SKIP] 行出现一次。
    # （M2-AD 时把 `or cpx_why` 塞进名字里，红行是点名的；但 skip 时同一句话会出现两遍。）
    checks += [
        (f"M2-AD canvas 宽段画字（360/3 三段中部蓝 {[(s['id'], s['midBlue']) for s in cseg('w360n3')]} 均 ≥ 10）", p84),
        (f"M2-AD canvas 窄段不带字（96/16 字形区蓝 {[s['glyphN'] for s in cseg('w96n16')[:4]]}，应全 0）", p85),
        (f"M2-AD canvas 极窄段无描边（96/32 主色 {[s['primN'] for s in cseg('w96n32')[:4]]} < 20、"
         f"非白 {[round(s['nonwhite'], 2) for s in cseg('w96n32')[:3]]} < 0.5；反向：96/8 未选中段仍有描边）", p86),
        (f"M2-AD canvas 选中环降级（96/32 与 96/16 选中段选中色 "
         f"{[s['selN'] for s in cseg('w96n32') if s.get('sel')]} / "
         f"{[s['selN'] for s in cseg('w96n16') if s.get('sel')]} < 30；反向：96/8 选中段 ≥ 30）", p87),
        (f"M2-AD 跨端逐档同构（8 档 × {{字, 标}}：{' '.join(p88_detail) if p88_detail else '未采集'}）", p88),
        (f"M2-AD canvas 真语料零回归（09_tabs 三段中部蓝 {[s['midBlue'] for s in t09per]}，含选中环）", p89),
    ]

    # M2-AZ：canvas 侧 Tabs 后置层真像素判据（收 D79：记账不是像素）
    checks += [
        (f"M2-AZ canvas 指示条压在选中段上（像素：t09 sel=tab_a {ov0.get('indN')}/{ov0.get('expect')} px "
         f"x {ov0.get('x0')}..{ov0.get('x1')}、t09b sel=tab_b {ov1.get('indN')}/{ov1.get('expect')} px "
         f"x {ov1.get('x0')}..{ov1.get('x1')}；段外主色 {ov0.get('underOther')}/{ov1.get('underOther')}、"
         f"y {ov0.get('y0')}..{ov0.get('y1')}；基线仍在 {ov0.get('bandMuted')} px）", p140),
        (f"M2-AZ canvas 分隔线贴段边界（像素：{len(az_divs)} 条，x {[d.get('x') for d in az_divs]}、"
         f"覆盖 {[d.get('frac') for d in az_divs]}、盒顶以上 {[d.get('above') for d in az_divs]}，期望 [124, 236] 全覆盖）",
         p141),
    ]

    # ===== M2-AL：图表语义编译（P110–P114）=====
    # 这一段判的不是「图画得好看」，而是**编译链每一段都能被单独证伪**（规格卡 §6）：
    #   盒 → 数据   P110b：h/plotH == val/vmax（长度编码不说谎；零基线是它的前提）
    #   像素 → 盒   P110a：inkH == h（画出来的就是盒里写的）
    #   柱脚 → 轴   P111：每根柱的墨迹底 == plot 底（柱脚漂移时柱高仍可能对）
    #   轴 → 线性   P112：6 条网格等距 ±1（等距是线性轴的唯一像素证据）
    #   标签       P113 不重叠 + P114 抽稀步长 == 规则（盒层独立复核编译器的算术）
    # 阈值来历（实测 `.csiv/_probe_al.json`）：h=19/50/45/73/85/62 → inkH 恒 +1
    # （柱顶行与柱底行都被计入，且抗锯齿会多占 1 行），所以容差 1.5；
    # 比例差实测最大 0.006（`floor` 量化上限 1/plotH ≈ 0.006），容差 0.02 留 3 倍余量。
    ch = [p for t_ in ("CHART",) for p in ((ks.get(t_) or {}).get("per") or [])
          if (p.get("cov") or 0) >= 0.9]
    ch_plot = [p for p in ch if p.get("role") == "plot"]
    ch_bars = [p for p in ch if p.get("role") == "bar"]
    ch_grids = [p for p in ch if p.get("role") == "gridY"]
    ch_lx = [p for p in ch if p.get("role") == "labelX"]
    ch_axisx = [p for p in ch if p.get("role") == "axisX"]
    AL_BARS = 8
    al_vmax = ch_plot[0].get("val") if len(ch_plot) == 1 else None
    al_plot_h = ch_plot[0]["h"] if len(ch_plot) == 1 else 0
    al_plot_w = ch_plot[0]["w"] if len(ch_plot) == 1 else 0
    al_base = (ch_plot[0]["y"] + ch_plot[0]["h"]) if len(ch_plot) == 1 else None
    al_h_bad = []
    al_r_bad = []
    for p in ch_bars:
        if p.get("inkH") is None:
            al_h_bad.append((p["id"], "no-ink"))
            continue
        if abs(p["inkH"] - p["h"]) > 1.5:
            al_h_bad.append((p["id"], round(p["inkH"] - p["h"], 2)))
        if al_vmax and al_plot_h:
            want = (p.get("val") or 0) / al_vmax
            got = p["h"] / al_plot_h
            if abs(got - want) > 0.02:
                al_r_bad.append((p["id"], round(got - want, 3)))
    # 亮度层次（DAL-5 实测出来的缺口）：非零柱必须明显比网格深。
    # 原判据只比「墨迹与底色的差」，把柱改成与网格同色的浅灰后 inkH 仍然对、全绿——
    # 于是「哪里是柱」在图上已不可辨，判据却说没问题。这里比的是**两个观测面的平均亮度**，
    # 不抄绘制端的色常量（抄了等于把被观测者的私有常量搬进观测器）。
    # 参考亮度取网格里**最亮**的那条：底边那条网格与横轴同 y，被后画的 INK 轴覆盖
    # （绘制端顺序 gc 网格 → 轴 → 柱，轴在最上，几何上是对的）。取 min 会把它当成
    # 「网格色 = 27」的深色，于是正常情形里 124 的柱也判异常——实测就是这么红的。
    al_grid_avg = [p.get("avg") for p in ch_grids if p.get("avg") is not None]
    al_lum_bad = [(p["id"], p.get("avg")) for p in ch_bars
                  if (p.get("h") or 0) > 0
                  and (p.get("avg") is None
                       or (al_grid_avg and p["avg"] > max(al_grid_avg) - 20))]
    p110 = (len(ch_bars) == AL_BARS and len(ch_plot) == 1
            and not al_h_bad and not al_r_bad and not al_lum_bad)
    al_axis_ink = ch_axisx[0].get("inkAxis") if len(ch_axisx) == 1 else None
    al_foot = [(p["id"], round((p.get("bot") or 0) - al_base, 2)) for p in ch_bars
               if (p.get("h") or 0) > 0 and al_base is not None
               and abs((p.get("bot") or 0) - al_base) > 1.5]
    p111 = (al_axis_ink is not None and al_axis_ink >= 0.9
            and al_base is not None and not al_foot)
    al_gys = sorted([p["y"] for p in ch_grids])
    al_gaps = sorted(set([al_gys[i + 1] - al_gys[i] for i in range(len(al_gys) - 1)])) \
        if len(al_gys) > 1 else []
    al_g_want = al_plot_h // 5 if al_plot_h else 0
    al_g_bad = [d for d in al_gaps if not (al_g_want - 1 <= d <= al_g_want + 1)]
    al_grid_ink = [p.get("inkGrid") for p in ch_grids]
    p112 = (len(ch_grids) == 6 and not al_g_bad
            and bool(al_grid_ink) and all((v or 0) >= 0.9 for v in al_grid_ink))
    al_lx_sorted = sorted(ch_lx, key=lambda p: p["x"])
    al_overlap = [(a["id"], b["id"]) for a, b in zip(al_lx_sorted, al_lx_sorted[1:])
                  if a["x"] + a["w"] > b["x"]]
    al_out = [p["id"] for p in ch_lx
              if p.get("inkWi") is not None and p["inkWi"] > p["w"] + 2]
    # 溢出（DAL-4 的缺口）：`inkWi` 只在盒内量，字号放大后被盒边裁掉，读出来恒 ≤ w。
    # 所以另看盒左右各 6 逻辑像素里有没有非底色像素——「墨画出了自己的盒」这件事
    # 只在盒外才有采样面。左右分开报，好区分「一边溢出」与「整体居中放大」。
    al_bleed = [(p["id"], p.get("bl"), p.get("br")) for p in ch_lx
                if (p.get("bl") or 0) > 0 or (p.get("br") or 0) > 0]
    p113 = (bool(ch_lx) and not al_overlap and not al_out and not al_bleed)
    al_ids = []
    for p in ch_lx:
        try:
            al_ids.append(int(p["id"].rsplit("_", 1)[-1]))
        except Exception:
            pass
    al_ids = sorted(al_ids)
    al_step = (al_ids[1] - al_ids[0]) if len(al_ids) > 1 else 1
    al_even = all(al_ids[i + 1] - al_ids[i] == al_step for i in range(len(al_ids) - 1))
    al_expect = (AL_BARS + al_step - 1) // al_step if al_step > 0 else 0
    al_slot = (al_plot_w // AL_BARS) if al_plot_w else 0
    al_lw = max([p["w"] for p in ch_lx] or [0])
    al_step_ok = al_slot * al_step >= al_lw
    p114 = (bool(al_ids) and al_ids[0] == 0 and al_even and len(ch_lx) == al_expect
            and al_step_ok)
    al_note = (f"plot {al_plot_w}×{al_plot_h} vmax={al_vmax}；柱 {len(ch_bars)}"
               f"（h {[p['h'] for p in ch_bars]} / inkH {[p.get('inkH') for p in ch_bars]}）；"
               f"柱均亮 {[round(p.get('avg') or 0) for p in ch_bars]} / 网格均亮 "
               f"{[round(v) if v is not None else None for v in al_grid_avg]}；"
               f"比例差最大 {max([abs(x) for _, x in al_r_bad] or [0])}")
    checks += [
        (f"M2-AL 柱高服从数据（像素 inkH≈h 差 {len(al_h_bad)} 条、盒 h/plotH≈val/vmax 差 {len(al_r_bad)} 条、"
         f"亮度层次差 {len(al_lum_bad)} 条；{al_note}）", p110),
        (f"M2-AL 零基线（横轴覆盖 {al_axis_ink} ≥0.9；柱脚偏离 plot 底 {len(al_foot)} 条）", p111),
        (f"M2-AL 刻度等距（gridY {len(ch_grids)} 条、间距 {al_gaps} 对 plotH/5={al_g_want}、"
         f"偏离 {len(al_g_bad)} 种）", p112),
        (f"M2-AL 标签不重叠（{len(ch_lx)} 个，区间相交 {len(al_overlap)} 对、出盒 {len(al_out)} 个、"
         f"溢出 {len(al_bleed)} 个；最大标签宽 {al_lw}）", p113),
        (f"M2-AL 抽稀步长与规则一致（步长 {al_step}、盒数 {len(ch_lx)} 期望 {al_expect}、"
         f"槽宽×步长 {al_slot * al_step} ≥ 标签宽 {al_lw}）", p114),
    ]

    # ===== M2-AM：抽稀的像素证据（第二屏 `CHART2`，step=2）=====
    # R6 是图表编译里**唯一会改变元素数量**的规则，所以它的坏法与其它规则不同：
    # 不是「位置偏了」，是「该少的没少」或「少的不是该少的那几个」。
    # 盒层（check_api 39f）已经判了「少没少」（步长、盒数）——这里判「少的对不对」：
    # 留下的 6 个标签是否各自对着**自己那根柱**。后者是唯一不能由盒数推出来的事。
    ch2 = [p for p in ((ks.get("CHART2") or {}).get("per") or [])
           if (p.get("cov") or 0) >= 0.9]
    a_bars = sorted([p for p in ch2 if p.get("role") == "bar"], key=lambda p: p["x"])
    a_lx = sorted([p for p in ch2 if p.get("role") == "labelX"], key=lambda p: p["x"])
    a_plot = [p for p in ch2 if p.get("role") == "plot"]
    AL2_N, AL2_STEP = 12, 2
    am_bars = len(a_bars) == AL2_N                      # a) 柱一根不少（抽稀不许顺手抽柱）
    am_expect = (AL2_N + AL2_STEP - 1) // AL2_STEP
    am_count = len(a_lx) == am_expect                   # b) 只剩 6 个标签
    am_in = [p["id"] for p in a_lx                      # c) 墨在自己盒里
             if (p.get("inkWi") is not None and p["inkWi"] > p["w"] + 2)
             or (p.get("bl") or 0) > 0 or (p.get("br") or 0) > 0]
    am_over = [(a["id"], b["id"]) for a, b in zip(a_lx, a_lx[1:])   # d) 不相交
               if a["x"] + a["w"] > b["x"]]
    am_cx, am_off, am_align = [], [], []
    for k, p in enumerate(a_lx):
        idx = k * AL2_STEP                              # e) 第 k 个标签 ↔ 第 k·step 根柱
        cx = p["x"] + p["w"] / 2
        am_cx.append(round(cx, 1))
        if idx < len(a_bars):
            bb = a_bars[idx]
            d = abs(cx - (bb["x"] + bb["w"] / 2))
            am_off.append(round(d, 2))
            if d > 2:
                am_align.append((p["id"], round(d, 2)))
        else:
            am_off.append(None)
            am_align.append((p["id"], "no-bar"))
    p115 = (am_bars and am_count and not am_in and not am_over and not am_align)
    am_note = ("CHART2：plot %s×%s；柱 %d；标签 %d（中线 x %s）；对柱偏移 %s"
               % (a_plot[0]["w"] if a_plot else "?",
                  a_plot[0]["h"] if a_plot else "?",
                  len(a_bars), len(a_lx), am_cx, am_off))
    checks += [
        ("M2-AM 抽稀的像素证据（柱 %d/%d、标签 %d/%d、出盒 %d、相交 %d、错位 %d；%s"
         % (len(a_bars), AL2_N, len(a_lx), am_expect, len(am_in), len(am_over),
            len(am_align), am_note), p115),
    ]


    # ===== M2-AN：Markdown / Mermaid（两个源文本 → 盒表 的编译器）=====
    #
    # 这一组的判据结构与 M2-AL/AM 不同：那两组判的是「一个**数值**有没有如实变成几何」
    # （柱高、柱脚、步长），这一组判的是「一条**排版规则**有没有落到像素」——
    # 字号分级、圆点是不是圆的、竖条有没有压字、代码块的底比字浅、边线端点贴不贴、
    # 箭头朝哪边、层距是否等距。规则型的判据更容易「恒真」，所以每条都配了一个
    # **能在盒表层面被绕开**的读法（见各条注释）。
    md = [p for p in ((ks.get("MD") or {}).get("per") or []) if (p.get("cov") or 0) >= 0.9]
    mm = [p for p in ((ks.get("MM") or {}).get("per") or []) if (p.get("cov") or 0) >= 0.9]
    an_present = bool(ks.get("MD")) and bool(ks.get("MM"))

    def mrole(rows, r):
        return [p for p in rows if p.get("role") == r]

    # ---- P116 标题：字号分级真的分到了像素 ----
    # 防的假绿：盒里写 size 24/20/17，绘制端却按固定 14 画——盒表全对、屏上三行一样大。
    # 所以这条既判**声明**（size 递减、属于六级表、盒高 = size+10），
    # 也判**后果**（墨高 vspan ≈ size、墨够深 dark ≤ 150）。
    # 只判声明是盒表的活（check_api §40），只判后果又分不出「三行一样大」和「字号表错了」。
    hs = sorted(mrole(md, "md_h"), key=lambda p: p["y"])
    an_h_n = len(hs) == 3
    an_h_size = [p["size"] for p in hs]
    an_h_dec = len(hs) >= 2 and all(an_h_size[i] > an_h_size[i + 1] for i in range(len(an_h_size) - 1))
    an_h_tab = bool(an_h_size) and all(s in (24, 20, 17, 15, 13, 12) for s in an_h_size)
    an_h_boxh = [p["h"] - p["size"] for p in hs]
    an_h_vbad = [p["id"] for p in hs
                 if p.get("vspan") is None or abs(p["vspan"] - p["size"]) > 3.5]
    an_h_dark = [round(p.get("dark") if p.get("dark") is not None else 255) for p in hs]
    an_h_darkbad = [d for d in an_h_dark if d > 150]
    p116 = (an_present and an_h_n and an_h_dec and an_h_tab
            and bool(an_h_boxh) and all(x == 10 for x in an_h_boxh)
            and not an_h_vbad and not an_h_darkbad)

    # ---- P117 列表圆点：它是圆的，不是方块 ----
    # 防的假绿：盒是 8×8、覆盖率 0.85，方块也是 0.99——只看「有墨」两条都过。
    # 所以量四角的白占比：圆内切于方盒，四角必白（实测 0.264）；方块四角是墨（≈0）。
    bl1 = mrole(md, "md_bullet")
    an_b_n = len(bl1) == 1
    an_b_box = bool(bl1) and abs(bl1[0]["w"] - 8) <= 0.5 and abs(bl1[0]["h"] - 8) <= 0.5
    an_b_ink = [p.get("ink") for p in bl1]
    an_b_round = bool(bl1) and all(0.70 <= (p.get("ink") or 0) <= 0.92 for p in bl1)
    an_b_corner = bool(bl1) and all((p.get("cornerWhite") or 0) >= 0.15 for p in bl1)
    p117 = an_present and an_b_n and an_b_box and an_b_round and an_b_corner

    # ---- P118 引用竖条：位置对，而且没压字 ----
    # 防的假绿：竖条画对了，但文本 x 也挪到 16——两者叠在一起，覆盖率一样是 1。
    # 所以除了「竖条 x=16 / w=3 / 整条是墨」，还要「同 y 的正文左边留出 ≥4 的空气位」。
    qb = mrole(md, "md_quote_bar")
    an_q_n = len(qb) == 1
    an_q_geo = bool(qb) and abs(qb[0]["x"] - 16) <= 0.5 and abs(qb[0]["w"] - 3) <= 0.5
    an_q_cover = bool(qb) and (qb[0].get("rowCover") or 0) >= 0.9
    qp = ([p for p in md if p.get("role") == "md_p" and abs(p["y"] - qb[0]["y"]) <= 1]
          if qb else [])
    an_q_gap = [round(p["x"] - (qb[0]["x"] + qb[0]["w"]), 1) for p in qp]
    an_q_space = bool(an_q_gap) and all(g >= 4 for g in an_q_gap)
    p118 = an_present and an_q_n and an_q_geo and an_q_cover and an_q_space

    # ---- P119 代码块：底比字浅 20+ ----
    # 防的假绿：代码行画在白底上——字仍然在、行高仍然对、覆盖率仍然满，
    # 唯独「块」这个东西不存在。所以判「块的内部亮 ≥230（有底色）且 ≤252（不是纯白）」，
    # 再判「行里的最暗像素比那块底深 20+」（字压在底色上，而不是浮在白底上）。
    cb = mrole(md, "md_code_block")
    cl = mrole(md, "md_code_line")
    an_c_n = len(cb) == 1 and len(cl) >= 1
    an_c_bg = bool(cb) and 230 <= (cb[0].get("innerAvg") or 0) <= 252
    an_c_deep = bool(cb) and bool(cl) and all(
        (p.get("dark") is not None and p["dark"] <= (cb[0].get("innerAvg") or 0) - 20) for p in cl)
    an_c_ink = bool(cl) and all((p.get("ink") or 0) >= 0.9 for p in cl)
    p119 = an_present and an_c_n and an_c_bg and an_c_deep and an_c_ink

    # ---- P120 分隔线：它在，而且盖满内容宽 ----
    # 防的假绿：1px 高的盒，「有墨」和「只画了 10px」在 `ink` 上差 30 倍但都 >0；
    # 所以用中线一行的非白占比（rowCover）判「盖满」，另判 h=1 与 w≥300。
    hr = mrole(md, "md_hr")
    an_r_n = len(hr) == 1
    an_r_geo = bool(hr) and abs(hr[0]["h"] - 1) <= 0.5 and hr[0]["w"] >= 300
    an_r_cov = bool(hr) and (hr[0].get("rowCover") or 0) >= 0.9
    an_r_last = bool(hr) and bool(md) and hr[0]["y"] >= max(
        [p["y"] + p["h"] for p in md if p.get("role") not in ("md_page", "md_hr")] or [0])
    p120 = an_present and an_r_n and an_r_geo and an_r_cov and an_r_last

    # ---- P121 图节点：每个节点有框，每个节点有字，字在框里居中 ----
    # 防的假绿：「节点画了」很容易过——画一个灰块也是节点。所以分三档：
    # 数量（6/6）、包含（每个 label 的矩形整个落在某个 node 里）、居中（中心差 ≤2）。
    nodes = [p for p in mm if (p.get("role") or "").startswith("mm_node_")
             and p.get("role") != "mm_node_label"]
    labs = mrole(mm, "mm_node_label")
    an_n_n = len(nodes) == 6 and len(labs) == 6

    def an_inside(l, n):
        return (n["x"] - 0.5 <= l["x"] and l["x"] + l["w"] <= n["x"] + n["w"] + 0.5
                and n["y"] - 0.5 <= l["y"] and l["y"] + l["h"] <= n["y"] + n["h"] + 0.5)

    an_n_out = [l["id"] for l in labs if not any(an_inside(l, n) for n in nodes)]
    an_n_off = []
    for l in labs:
        cand = [n for n in nodes if an_inside(l, n)]
        if cand:
            n = cand[0]
            dx = abs((l["x"] + l["w"] / 2) - (n["x"] + n["w"] / 2))
            dy = abs((l["y"] + l["h"] / 2) - (n["y"] + n["h"] / 2))
            if dx > 2 or dy > 2:
                an_n_off.append((l["id"], round(dx, 1), round(dy, 1)))
    an_n_ink = [p["id"] for p in nodes if (p.get("ink") or 0) < 0.05]
    p121 = an_present and an_n_n and not an_n_out and not an_n_off and not an_n_ink

    # ---- P122 边：端点真的贴住节点（或贴住折线的横段 / 箭头的底）----
    # 防的假绿：边画在「差不多」的位置——离节点 3px 的缝在盒表里看不出来，
    # 在像素上也只是「一条线段」，覆盖率照样 1。所以判端点坐标：竖段的起止
    # 必须落在某个节点的底边 / 顶边、横段的 y、或箭头盒的顶边（±1.5）。
    hs2 = mrole(mm, "mm_edge_h")
    ars = mrole(mm, "mm_arrow")
    vs = mrole(mm, "mm_edge_v")
    an_tops = [(n["y"], n["x"], n["x"] + n["w"]) for n in nodes]
    an_bots = [(n["y"] + n["h"], n["x"], n["x"] + n["w"]) for n in nodes]
    an_hy = [(h["y"], h["x"], h["x"] + h["w"]) for h in hs2]
    an_ay = [(a["y"], a["x"], a["x"] + a["w"]) for a in ars]

    def an_near(v, ys, tol=1.5):
        return any(abs(v - y) <= tol for y, _, _ in ys)

    an_e_bad = []
    for p in vs:
        y0, y1 = p["y"], p["y"] + p["h"]
        ok0 = an_near(y0, an_bots) or an_near(y0, an_hy)
        ok1 = an_near(y1, an_tops) or an_near(y1, an_hy) or an_near(y1, an_ay)
        if not (ok0 and ok1):
            an_e_bad.append((p["id"], y0, round(y1, 1)))
    an_e_cover = [p["id"] for p in vs if (p.get("rowCover") or 0) < 0.9]
    an_e_n = len(vs) >= 5
    p122 = an_present and an_e_n and not an_e_bad and not an_e_cover

    # ---- P123 箭头：朝上，且对着目标节点的中心 ----
    # 防的假绿：箭头画反了仍然「是一个箭头」——盒是 8×8、覆盖率 0.56，正反一模一样。
    # 唯一的方向痕迹是**上下两半的墨宽**：尖端朝上时下半宽（8）上半窄（3）。
    # 再加一条「箭头中心 x = 目标节点中心 x」——反了方向但位置对，也会被这一条抓住（若目标在另一列）。
    an_a_n = len(ars) == 5
    an_a_dir = [p["id"] for p in ars
                if (p.get("inkWBot") or 0) - (p.get("inkWTop") or 0) < 2]
    an_a_x = []
    for a in ars:
        cxx = a["x"] + a["w"] / 2
        ayy = a["y"] + a["h"]
        if not any(abs(n["y"] - ayy) <= 1.5 and abs((n["x"] + n["w"] / 2) - cxx) <= 2 for n in nodes):
            an_a_x.append(a["id"])
    # 反向证据：`---` 的边不许有箭头（它的竖段一直画到节点顶）
    an_a_none = len([p for p in vs if an_near(p["y"] + p["h"], an_tops)]) >= 1
    an_a_top = sorted([round(p.get("inkWTop") or 0, 1) for p in ars])
    an_a_bot = sorted([round(p.get("inkWBot") or 0, 1) for p in ars])
    p123 = an_present and an_a_n and not an_a_dir and not an_a_x and an_a_none

    # ---- P124 层次：同层对齐、层距等距、行高统一 ----
    # 防的假绿：层距写死 36 而节点高 34 —— 差 2 在肉眼上几乎看不出，但它是
    # 「层间距是否由一条规则决定」的唯一证据。同层多节点（第 2、3 层各 2 个）
    # 是 M2-AM 的教训：一层一个节点时「等分」这条规则永远不可达。
    an_ys = sorted(set(round(p["y"], 1) for p in nodes))
    an_l_n = len(an_ys) == 4
    an_l_step = [round(an_ys[i + 1] - an_ys[i], 1) for i in range(len(an_ys) - 1)]
    an_l_ok = bool(an_l_step) and all(abs(d - 70) <= 0.5 for d in an_l_step)
    an_l_cnt = {}
    for p in nodes:
        k = round(p["y"], 1)
        an_l_cnt[k] = an_l_cnt.get(k, 0) + 1
    an_l_same = sorted(an_l_cnt.values()) == [1, 1, 2, 2]
    an_l_h = all(abs(p["h"] - 34) <= 0.5 for p in nodes)
    p124 = an_present and an_l_n and an_l_ok and an_l_same and an_l_h

    # ---- P125 滚动偏移（M2-AP，关台账 #9）：裁掉的不画 / 搬走的还在画 / 钳位两态同画 ----
    # 为什么 `cov` 不能当证据：cov = 盒 ∩ clip 面积 / 盒面积，是**盒表算术**。
    # 绘制层即使完全不裁剪，滚出视口的盒也是 cov=0（采样区落在视口外，读到的是背景）。
    # 真正的像素证据只有两种：
    #   ① 滚出之后，视口上沿以上的条带**没有墨**（不裁剪，f1 的墨会跑到 -56..-8，即画面顶部）；
    #   ② 被搬进视口的元素，盒内墨占比与无偏移态同量级（不认偏移后的 y，那里就是空白）。
    # 滚动样本在**独立面** `CK["scroll"]` 上（见 canvas_kind.collect 的 B4 说明）。
    # 读 ks 会拿到空表 → ap_present 假、三条判据全红，而红的原因与实现无关。
    aps = CK.get("scroll") or {}
    ap0 = aps.get("FEED0") or {}
    ap1 = aps.get("SCROLL") or {}
    ap9 = aps.get("SCROLL999") or {}
    ap_off = {p["id"]: p for p in (ap0.get("per") or [])}
    ap_on = {p["id"]: p for p in (ap1.get("per") or [])}
    ap_cl = {p["id"]: p for p in (ap9.get("per") or [])}
    ap_present = bool(ap0) and bool(ap1) and bool(ap9)

    # P125a 裁剪：滚动态 0..12 带零墨；无偏移态 12..60 带有墨（反向证据：样本本身有效）
    ap_a_top = (ap1.get("regionInk") or 0) <= 0.001
    ap_a_ref = (ap0.get("regionInk") or 0) >= 0.02
    # f1（12→-56）在无偏移态满覆盖有墨、滚动态无采样面积
    # 注意 `== 0` 必须直接比：写成 `(x or 1) == 0` 时，x=0 会被 `or` 换成 1，
    # 判据永远红——本段 B3 就是这么红了两条，读数却全对。
    ap_a_gone = ((ap_off.get("f1") or {}).get("cov") or 0) >= 0.9 \
                and (ap_on.get("f1") or {}).get("cov") == 0
    p125a = ap_present and ap_a_top and ap_a_ref and ap_a_gone

    # P125b 位移：f3（108→40，完全在视口内）两态墨占比同量级；
    # f6（252→184，从视口外滚进来）在无偏移态无墨、滚动态有墨。
    # M2-AR：读 `inkR`（右内缩 8px）而不是 `ink`——最右 8px 是滚动条的地盘。
    # 不换的话 f6 的「由 0→0.048」里含了条本身：内容没画出来时这条也会绿（判据被削弱）。
    ap_b_off = (ap_off.get("f3") or {}).get("inkR") or 0
    ap_b_on = (ap_on.get("f3") or {}).get("inkR") or 0
    ap_b_same = ap_b_off >= 0.02 and abs(ap_b_on - ap_b_off) <= max(0.005, 0.12 * ap_b_off)
    ap_b_in = ((ap_on.get("f6") or {}).get("inkR") or 0) >= 0.02 \
              and (ap_off.get("f6") or {}).get("cov") == 0
    p125b = ap_present and ap_b_same and ap_b_in

    # P125c 钳位：999 与 68 两态逐盒 ink 相同、整屏墨量相同（钳位若只改回显串，这里会分叉）
    ap_on_inks = [(k, round((v.get("ink") or -1), 4)) for k, v in sorted(ap_on.items())]
    ap_cl_inks = [(k, round((v.get("ink") or -1), 4)) for k, v in sorted(ap_cl.items())]
    p125c = ap_present and ap_on_inks == ap_cl_inks and ap9.get("screenInk") == ap1.get("screenInk")

    # ---- P126 嵌套裁剪（M2-AQ）：外层视口之上零墨 / 该画的仍画 / 单层内滚不恒零 ----
    # 为什么非做不可：盒表 `vis` 是**逐层**判的（与每一层滚动祖先视口都相交），观测器的 rectOf 也逐层求交，
    # 而两个绘制后端只裁 `b.clip` 这一层 —— `scroll=outer:60,inner:48` 时 t3（0..48）的 0..12
    # 被画到外层视口之上（起点实测 band(0..12) = 0.0175，无偏移 0.0000）。
    # 采样区**不能**走 rectOf：观测器自己裁了就永远读 0（E115 通则 3「cov 不是证据」的同一类）。
    # 所以用 `rawProbes`（盒矩形 ∩ 子带，不 ∩ 裁剪）与整屏 band（`regions`）。
    ns = CK.get("nest") or {}
    n_both = ns.get("NEST") or {}
    n_outer = ns.get("NEST_OUTER") or {}
    n_off = ns.get("NEST_OFF") or {}
    n_inner = ns.get("NEST_INNER") or {}
    n_present = bool(n_both) and bool(n_outer) and bool(n_off) and bool(n_inner)

    def rg(s, i, dflt=1.0):
        v = s.get("regionInks") or []
        return v[i] if i < len(v) else dflt

    def probe(s, i):
        v = s.get("probes") or []
        return (v[i] or {}).get("ink") if i < len(v) else None

    aq_top_both = rg(n_both, 0)
    aq_top_outer = rg(n_outer, 0)
    aq_ref_off = rg(n_off, 0)
    aq_a = aq_top_both <= 0.001 and aq_top_outer <= 0.001 and (aq_ref_off or 0) >= 0.01

    aq_mid = probe(n_both, 1)          # t3 的 12..24：该画的那一段（墨 12..20 在里面）
    aq_top = probe(n_both, 0)          # t3 的 0..12：必须被外层裁掉（墨 4..12 若在就会读到）
    aq_ref_low = probe(n_off, 0)       # 无偏移时的 t2 同相对位置（64..76）：本来有墨（反向证据）
    aq_b = (aq_mid or 0) >= 0.01 and (aq_top is not None and aq_top <= 0.001) \
           and (aq_ref_low or 0) >= 0.01

    aq_c = rg(n_inner, 0) <= 0.001 and (rg(n_inner, 1, 0) or 0) >= 0.01

    # P127：Pillow 后端对**同一份盒表**出图。两个后端都改了，判据就必须两个后端各判一次——
    # 只判 canvas 的话，`tools/paint_layout.py` 保持单层裁剪也照样全绿（M2-AJ 到 M2-AK 反复踩的坑）。
    def band_ink(img, y0, y1):
        px2 = img.load()
        w2, h2 = img.size
        a2, b2 = max(0, int(y0 * 2)), min(h2, int(y1 * 2))
        n2 = k2 = 0
        for yy in range(a2, b2):
            for xx in range(w2):
                p2 = px2[xx, yy]
                n2 += 1
                if not (p2[0] > 244 and p2[1] > 244 and p2[2] > 244):
                    k2 += 1
        return (k2 / n2) if n2 else None

    def pillow_bands(boxes, tag):
        """同一份盒表交给 Pillow 后端出图，返回 {带: ink}。两个后端必须各判一次（D4）。"""
        if not boxes:
            return None
        try:
            bj = CSIV / ("_aq_pillow_%s.json" % tag)
            bj.write_text(json.dumps({"screen": "M2-AQ %s (Pillow)" % tag, "nodes": len(boxes),
                                      "boxes": boxes}, ensure_ascii=False, indent=1),
                          encoding="utf-8")
            png = CSIV / ("_aq_pillow_%s.png" % tag)
            ppr = subprocess.run([sys.executable, "tools/paint_layout.py", str(bj), "-o", str(png)],
                                 cwd=str(ROOT), capture_output=True, text=True,
                                 encoding="utf-8", errors="replace")
            if ppr.returncode != 0:
                return None
            im2 = Image.open(png).convert("RGB")
            # 只取这两带，**故意**不取内层底边（92 上下）：Pillow 后端的 ListTile 墨带与 canvas 不同
            # （实测 NEST_INNER 下 t3 的墨密度 0.0035，比 canvas 的 0.039 低一个数量级），
            # 「该裁」的 92..100 在**未裁**的 Pillow 出图里也只有 0.0035 —— 拿它当判据就是恒绿。
            # 内层那一刀由 P126d（canvas 侧）承担；Pillow 侧的内层判据记为可信基 LIM-3（规格卡 §6）。
            return {(y0, y1): band_ink(im2, y0, y1) for (y0, y1) in
                    [(0, 12), (12, 32)]}
        except Exception:
            return None

    pl_both = pillow_bands(n_both.get("boxes"), "nest")
    aq_pl_top = pl_both.get((0, 12)) if pl_both else None
    aq_pl_mid = pl_both.get((12, 32)) if pl_both else None
    aq_d = aq_pl_top is not None and aq_pl_top <= 0.001 and (aq_pl_mid or 0) >= 0.01

    # ---------- M2-AU：内层视口下沿（E116 LIM-3） ----------
    # 读法：`rawProbes` 是「盒矩形 ∩ 子带、**不** ∩ 祖先裁剪」（canvas_kind 的 rawInk）。
    # 观测器自己算上裁剪就必然读到 0，那就判不出绘制端到底裁没裁（E115 通则 3）。
    n_long = ns.get("NEST_LONG") or {}
    n_present_long = bool(n_long)
    au_in = probe(n_long, 0)          # 内层内部 16..28：该画
    au_below = probe(n_long, 1)       # 内层下沿 72 以下 76..88：该裁（LIM-3 的正题）
    au_out = probe(n_long, 2)         # 外层下沿 132 以下 136..148：**不作判据**
    # 为什么外层那一条不作判据：canvas 高 = root 高（144），136..148 离画布底只有 8 像素，
    # 「裁住」与「画布截断」在这里读同一个 0，不可分辨。内层那刀离画布底 72，不受此扰（LIM-9）。
    au_d = (au_in or 0) >= 0.01 and au_below is not None and au_below <= 0.001

    # P135：Pillow 后端的内层下沿（LIM-3 的后半）。M2-AQ 时这条读不到证据（该带墨密度 0.0035，
    # 未裁也只有 0.0035 —— 恒绿），现在内容拉长后「不裁」那段是 0.0238，可判。
    # 判法用**同一份盒表的反事实对照**：把指 inner 的 clip 改指 outer（= 单层裁剪，正是 AQ-2
    # 的真实缺陷态），下沿以下必须出现墨。判据自带分辨力证明，不必等变异脚本替它作证。
    def au_pillow(boxes, tag, remap):
        if not boxes:
            return None
        try:
            bxs = [dict(b, clip="outer") if remap and b.get("clip") == "inner" else b
                   for b in boxes]
            bj = CSIV / ("_au_pillow_%s.json" % tag)
            bj.write_text(json.dumps({"screen": "M2-AU %s (Pillow)" % tag, "nodes": len(bxs),
                                      "boxes": bxs}, ensure_ascii=False, indent=1),
                          encoding="utf-8")
            png = CSIV / ("_au_pillow_%s.png" % tag)
            ppr = subprocess.run([sys.executable, "tools/paint_layout.py", str(bj), "-o", str(png)],
                                 cwd=str(ROOT), capture_output=True, text=True,
                                 encoding="utf-8", errors="replace")
            if ppr.returncode != 0:
                return None
            im2 = Image.open(png).convert("RGB")
            return {"in": band_ink(im2, 16, 28), "below": band_ink(im2, 76, 88)}
        except Exception:
            return None

    au_pl = au_pillow(n_long.get("boxes"), "base", False)
    au_pl_one = au_pillow(n_long.get("boxes"), "onestep", True)
    au_pl_in = au_pl.get("in") if au_pl else None
    au_pl_below = au_pl.get("below") if au_pl else None
    au_pl_below_one = au_pl_one.get("below") if au_pl_one else None
    au_e = au_pl_below is not None and au_pl_below <= 0.001 and (au_pl_in or 0) >= 0.01 \
        and (au_pl_below_one or 0) >= 0.01

    # ---------- M2-AV：外层视口下沿（收 LIM-9） ----------
    # 与 M2-AU 同构：canvas rawProbes 读「外层内部有墨 / 下沿以下零墨」两带配对；
    # Pillow 侧用同一份盒表出两张图——原样（outer 裁住）vs 清掉 n* 的 clip（= outer 下沿不存在）。
    av = ns.get("AV_DIRECT") or {}
    av_present = bool(av)
    av_in = probe(av, 0)
    av_below = probe(av, 1)
    av_d = (av_in or 0) >= 0.01 and av_below is not None and av_below <= 0.001

    def av_pillow(boxes, tag, clear):
        if not boxes:
            return None
        try:
            bxs = [dict(b, clip="") if clear and str(b.get("id", "")).startswith("n") else b
                   for b in boxes]
            bj = CSIV / ("_av_pillow_%s.json" % tag)
            bj.write_text(json.dumps({"screen": "M2-AV %s (Pillow)" % tag, "nodes": len(bxs),
                                      "boxes": bxs}, ensure_ascii=False, indent=1),
                          encoding="utf-8")
            png = CSIV / ("_av_pillow_%s.png" % tag)
            ppr = subprocess.run([sys.executable, "tools/paint_layout.py", str(bj), "-o", str(png)],
                                 cwd=str(ROOT), capture_output=True, text=True,
                                 encoding="utf-8", errors="replace")
            if ppr.returncode != 0:
                return None
            im2 = Image.open(png).convert("RGB")
            return {"in": band_ink(im2, 16, 28), "below": band_ink(im2, 136, 148)}
        except Exception:
            return None

    av_pl = av_pillow(av.get("boxes"), "base", False)
    av_pl_nc = av_pillow(av.get("boxes"), "noclip", True)
    av_pl_in = av_pl.get("in") if av_pl else None
    av_pl_below = av_pl.get("below") if av_pl else None
    av_pl_below_nc = av_pl_nc.get("below") if av_pl_nc else None
    av_e = av_pl_below is not None and av_pl_below <= 0.001 and (av_pl_in or 0) >= 0.01 \
        and (av_pl_below_nc or 0) >= 0.01

    # ---------- M2-AR：滚动条 ----------
    # 读数来自 `kindStats` 的 `bars`（按**条色** (148,163,184)±6 扫每个 ScrollView 的右侧
    # 12 逻辑像素），不是按墨判——`10_feed` 的 ListTile 分隔线就在同一条带上（实测差 50px）。
    bar0 = (ns.get("BAR0") or {}).get("bars") or {}
    barmax = (ns.get("BARMAX") or {}).get("bars") or {}
    barshort = (ns.get("BARSHORT") or {}).get("bars") or {}
    barhid = (ns.get("BARHID") or {}).get("bars") or {}
    barthin = (ns.get("BARTHIN") or {}).get("bars") or {}
    g0 = bar0.get("bar") or {}
    gmax = barmax.get("bar") or {}
    gshort = barshort.get("bar") or {}
    ghid = barhid.get("bar") or {}
    gthin = barthin.get("bar") or {}
    ar_present = bool(g0) and bool(gmax)
    ar_top0 = g0.get("top")
    ar_topmax = gmax.get("top")
    ar_a = (ar_present and ar_top0 is not None and ar_topmax is not None
            and abs(ar_top0 - 12) <= 2 and abs(ar_topmax - (12 + 57)) <= 2
            and (ar_topmax - ar_top0) >= 40)
    ar_b = (bool(gshort) and bool(ghid)
            and (gshort.get("cov") or 0) <= 0.001 and (ghid.get("cov") or 0) <= 0.001)
    ar_left = g0.get("left")
    ar_right = g0.get("right")
    ar_c = (ar_left is not None and ar_right is not None
            and abs(ar_left - 340) <= 2 and abs(ar_right - 344) <= 2)
    ar_d = (bool(gthin) and (gthin.get("left") is not None) and (gthin.get("right") is not None)
            and abs((gthin.get("right") - gthin.get("left")) - 3) <= 1)

    # M2-AS：两条可信基的读数。
    gmin = ((ns.get("BARMIN") or {}).get("bars") or {}).get("bar") or {}
    gst = (ns.get("BARSTYLE") or {}).get("bars") or {}
    ga = gst.get("a") or {}
    gb = gst.get("b") or {}
    as_a = (bool(gmin) and gmin.get("top") is not None
            and abs(gmin.get("top") - 12) <= 2
            and abs((gmin.get("bot") or 0) - 32) <= 2
            and (gmin.get("spill") or 0) <= 0.001)
    as_b = (bool(ga) and bool(gb)
            and ga.get("right") is not None and gb.get("right") is not None
            and abs(ga.get("right") - 344) <= 2 and abs(gb.get("right") - 344) <= 2
            and abs((ga.get("right") - ga.get("left")) - 3) <= 1
            and abs((gb.get("right") - gb.get("left")) - 6) <= 1)
    # M2-AX：LIM-7——溢出量读数 overPx（盒下沿连续条色行，最多 24 逻辑像素；正常态全 0）。
    gtiny = ((ns.get("BARTINY") or {}).get("bars") or {}).get("bar") or {}
    ax_a = (bool(g0) and bool(gmin) and bool(gtiny) and bool(ga) and bool(gb)
            and g0.get("overPx") == 0 and gmin.get("overPx") == 0
            and ga.get("overPx") == 0 and gb.get("overPx") == 0
            and abs((gtiny.get("barH") or -1) - 8) <= 1
            and gtiny.get("overPx") == 0)

    # M2-AT：带内第三色的两条读数（一个判分离、一个判「判据不是恒为 0」）。
    gti = ((ns.get("BARTILE") or {}).get("bars") or {}).get("bar") or {}
    ti = gti.get("third") or {}
    gfd = ((ks.get("10_feed") or {}).get("bars") or {}).get("feed") or {}
    tf = gfd.get("third") or {}
    t_rgb = ti.get("rgb") or []
    at_a = (bool(ti) and ti.get("n") == 96
            and len(t_rgb) == 3
            and abs(t_rgb[0] - 229) <= 4 and abs(t_rgb[1] - 231) <= 4 and abs(t_rgb[2] - 235) <= 4
            and ti.get("top") is not None and gti.get("bot") is not None
            and ti.get("top") >= gti.get("bot") - 1
            and ti.get("rowsBoth") == 0
            and abs((gti.get("top") or 0) - 12) <= 2
            and abs((gti.get("bot") or 0) - 62) <= 2
            and gti.get("barH") == 50)
    at_b = (bool(tf) and tf.get("n") == 144
            and abs((tf.get("rowsBoth") or 0) - 3) <= 1
            and tf.get("rgb") == [229, 231, 235])
    # M2-AY：LIM-8——浅色第三色（disabled Button 底 241/245/249）也要被读到。
    # 旧 isNear（三通道 ≥240）会把它当成底色；按已知色距离（距纯白 ≤3 才判底）则算第三色。
    glt = ((ns.get("LIGHT") or {}).get("bars") or {}).get("bar") or {}
    lti = glt.get("third") or {}
    lt_rgb = lti.get("rgb") or []
    ay_a = (bool(lti) and (lti.get("n") or 0) >= 1000
            and len(lt_rgb) == 3 and lti.get("top") is not None)

    # ---------- M2-BA：遮罩下的后置层（借 CUI 的浮层层序）----------
    # 同一份 MASKOV 盒表两侧各取 5 个逻辑点：遮罩下的 Tabs 指示条/滚动条必须被蒙灰，
    # Dialog 内（遮罩之上）的保持原色；`bg_base` 是既有遮罩下的基线色，作对照读数。
    MOV_PTS = {"bg_ind": (50, 51), "bg_base": (450, 51), "bg_bar": (502, 80),
               "fg_ind": (200, 96), "fg_bar": (390, 105)}
    MOV_BAR_RGB = (148, 163, 184)

    def mov_dim(rgb):
        """遮罩 alpha 0.45、INK=(17,24,39)：out = rgb*0.55 + INK*0.45（两侧同一公式）。"""
        return tuple(int(round(rgb[i] * 0.55 + INK[i] * 0.45)) for i in range(3))

    MOV_PRIMARY_D = mov_dim(PRIMARY)
    MOV_BAR_D = mov_dim(MOV_BAR_RGB)

    def mov_near(c, want, tol=6):
        return c is not None and len(c) == 3 and all(abs(c[i] - want[i]) <= tol for i in range(3))

    mov = ns.get("MASKOV") or {}
    mov_pix = mov.get("pix") or {}

    def mov_pl(boxes):
        """Pillow 用**同一份** MASKOV 盒表出图，取同样的逻辑点中心色。"""
        if not boxes:
            return {}
        try:
            bj = CSIV / "_ba_pillow.json"
            bj.write_text(json.dumps({"screen": "M2-BA MASKOV (Pillow)", "nodes": len(boxes),
                                      "boxes": boxes}, ensure_ascii=False, indent=1),
                          encoding="utf-8")
            png = CSIV / "_ba_pillow.png"
            ppr = subprocess.run([sys.executable, "tools/paint_layout.py", str(bj), "-o", str(png)],
                                 cwd=str(ROOT), capture_output=True, text=True,
                                 encoding="utf-8", errors="replace")
            if ppr.returncode != 0:
                return {}
            im = Image.open(png).convert("RGB")
            return {k: im.getpixel((x * 2 + 1, y * 2 + 1)) for k, (x, y) in MOV_PTS.items()}
        except Exception:
            return {}

    mov_p = mov_pl(mov.get("boxes"))

    def mov_ok(mp, bg_key, fg_key, pure, dim, min_gap):
        bg = mp.get(bg_key)
        fg = mp.get(fg_key)
        if bg is None or fg is None:
            return False
        return (mov_near(tuple(bg), dim, 6) and mov_near(tuple(fg), pure, 6)
                and max(abs(bg[i] - fg[i]) for i in range(3)) >= min_gap)

    p142 = bool(CK.get("ok")) and bool(mov_pix) and mov_ok(mov_pix, "bg_ind", "fg_ind", PRIMARY, MOV_PRIMARY_D, 60)
    p143 = bool(CK.get("ok")) and bool(mov_p) and mov_ok(mov_p, "bg_ind", "fg_ind", PRIMARY, MOV_PRIMARY_D, 60)
    p144 = bool(CK.get("ok")) and bool(mov_pix) and mov_ok(mov_pix, "bg_bar", "fg_bar", MOV_BAR_RGB, MOV_BAR_D, 40)
    p145 = bool(CK.get("ok")) and bool(mov_p) and mov_ok(mov_p, "bg_bar", "fg_bar", MOV_BAR_RGB, MOV_BAR_D, 40)

    # ---------- M2-BE：焦点环（第 38 字段 fo；canvas 与 Pillow 同画 2px INK 内描边）----------
    FOC_PTS = {"ring_top": (72, 13), "ring_left": (13, 34), "inner": (100, 20), "other_top": (72, 65)}
    FOC_INK = INK  # (17, 24, 39)
    foc = ns.get("FOCUS") or {}
    foc_pix = foc.get("pix") or {}

    def foc_pl(boxes):
        """Pillow 用同一份 FOCUS 盒表出图，取同样的逻辑点中心色。"""
        if not boxes:
            return {}
        try:
            bj = CSIV / "_be_pillow.json"
            bj.write_text(json.dumps({"screen": "M2-BE FOCUS (Pillow)", "nodes": len(boxes),
                                      "boxes": boxes}, ensure_ascii=False, indent=1),
                          encoding="utf-8")
            png = CSIV / "_be_pillow.png"
            ppr = subprocess.run([sys.executable, "tools/paint_layout.py", str(bj), "-o", str(png)],
                                 cwd=str(ROOT), capture_output=True, text=True,
                                 encoding="utf-8", errors="replace")
            if ppr.returncode != 0:
                return {}
            im = Image.open(png).convert("RGB")
            return {k: im.getpixel((x * 2 + 1, y * 2 + 1)) for k, (x, y) in FOC_PTS.items()}
        except Exception:
            return {}

    foc_p = foc_pl(foc.get("boxes"))

    def foc_near(c, want, tol=8):
        return c is not None and len(c) == 3 and all(abs(c[i] - want[i]) <= tol for i in range(3))

    def foc_ok(mp):
        """环顶/环左 = INK；内侧与未聚焦 other 顶边都远离 INK（反向守卫：全盒画环会红）。"""
        rt, rl = mp.get("ring_top"), mp.get("ring_left")
        inn, ot = mp.get("inner"), mp.get("other_top")
        if rt is None or rl is None or inn is None or ot is None:
            return False
        return (foc_near(tuple(rt), FOC_INK) and foc_near(tuple(rl), FOC_INK)
                and not foc_near(tuple(inn), FOC_INK, 40) and not foc_near(tuple(ot), FOC_INK, 40))

    p146 = bool(CK.get("ok")) and bool(foc_pix) and foc_ok(foc_pix)
    p147 = bool(CK.get("ok")) and bool(foc_p) and foc_ok(foc_p)

    # ---------- M2-BI：悬停环（第 39 字段 hv；canvas 与 Pillow 同画 1px HOVER_RING 内描边）----------
    HOV_PTS = {"ring_top": (72, 12), "ring_left": (12, 34), "inner": (100, 20), "other_top": (72, 64)}
    HOV_RGB = (148, 163, 184)
    hov = ns.get("HOVER") or {}
    hov_pix = hov.get("pix") or {}

    def hov_pl(boxes):
        """Pillow 用同一份 HOVER 盒表出图，取同样的逻辑点中心色。"""
        if not boxes:
            return {}
        try:
            bj = CSIV / "_bi_pillow.json"
            bj.write_text(json.dumps({"screen": "M2-BI HOVER (Pillow)", "nodes": len(boxes),
                                      "boxes": boxes}, ensure_ascii=False, indent=1),
                          encoding="utf-8")
            png = CSIV / "_bi_pillow.png"
            ppr = subprocess.run([sys.executable, "tools/paint_layout.py", str(bj), "-o", str(png)],
                                 cwd=str(ROOT), capture_output=True, text=True,
                                 encoding="utf-8", errors="replace")
            if ppr.returncode != 0:
                return {}
            im = Image.open(png).convert("RGB")
            return {k: im.getpixel((x * 2 + 1, y * 2 + 1)) for k, (x, y) in HOV_PTS.items()}
        except Exception:
            return {}

    hov_p = hov_pl(hov.get("boxes"))

    def hov_near(c, want, tol=8):
        return c is not None and len(c) == 3 and all(abs(c[i] - want[i]) <= tol for i in range(3))

    def hov_ok(mp):
        """环顶/环左 = HOVER；内侧与未悬停 other 顶边都远离 HOVER（反向守卫：全盒画环会红）。"""
        rt, rl = mp.get("ring_top"), mp.get("ring_left")
        inn, ot = mp.get("inner"), mp.get("other_top")
        if rt is None or rl is None or inn is None or ot is None:
            return False
        return (hov_near(tuple(rt), HOV_RGB) and hov_near(tuple(rl), HOV_RGB)
                and not hov_near(tuple(inn), HOV_RGB, 40) and not hov_near(tuple(ot), HOV_RGB, 40))

    p148 = bool(CK.get("ok")) and bool(hov_pix) and hov_ok(hov_pix)
    p149 = bool(CK.get("ok")) and bool(hov_p) and hov_ok(hov_p)

    # ---------- M2-BJ：按下环（第 40 字段 pr；canvas 与 Pillow 同画 2px PRESS_RING 内描边）----------
    PRS_PTS = {"ring_top": (72, 12), "ring_top2": (72, 13), "ring_left": (12, 34), "inner": (100, 20), "other_top": (72, 64)}
    PRS_RGB = (71, 85, 105)
    prs = ns.get("PRESS") or {}
    prs_pix = prs.get("pix") or {}

    def prs_pl(boxes):
        """Pillow 用同一份 PRESS 盒表出图，取同样的逻辑点中心色。"""
        if not boxes:
            return {}
        try:
            bj = CSIV / "_bj_pillow.json"
            bj.write_text(json.dumps({"screen": "M2-BJ PRESS (Pillow)", "nodes": len(boxes),
                                      "boxes": boxes}, ensure_ascii=False, indent=1),
                          encoding="utf-8")
            png = CSIV / "_bj_pillow.png"
            ppr = subprocess.run([sys.executable, "tools/paint_layout.py", str(bj), "-o", str(png)],
                                 cwd=str(ROOT), capture_output=True, text=True,
                                 encoding="utf-8", errors="replace")
            if ppr.returncode != 0:
                return {}
            im = Image.open(png).convert("RGB")
            return {k: im.getpixel((x * 2 + 1, y * 2 + 1)) for k, (x, y) in PRS_PTS.items()}
        except Exception:
            return {}

    prs_p = prs_pl(prs.get("boxes"))

    def prs_near(c, want, tol=8):
        return c is not None and len(c) == 3 and all(abs(c[i] - want[i]) <= tol for i in range(3))

    def prs_ok(mp):
        """环顶 1/2 行与环左 = PRESS；内侧与未按下 other 顶边都远离 PRESS（反向守卫：全盒画环会红）。"""
        rt, rt2, rl = mp.get("ring_top"), mp.get("ring_top2"), mp.get("ring_left")
        inn, ot = mp.get("inner"), mp.get("other_top")
        if rt is None or rt2 is None or rl is None or inn is None or ot is None:
            return False
        return (prs_near(tuple(rt), PRS_RGB) and prs_near(tuple(rt2), PRS_RGB) and prs_near(tuple(rl), PRS_RGB)
                and not prs_near(tuple(inn), PRS_RGB, 40) and not prs_near(tuple(ot), PRS_RGB, 40))

    p150 = bool(CK.get("ok")) and bool(prs_pix) and prs_ok(prs_pix)
    p151 = bool(CK.get("ok")) and bool(prs_p) and prs_ok(prs_p)

    # ---------- M2-BL：图形件颜色（Divider.color / Icon.color → Box.ink → 两侧绘制）----------
    DIC_PTS = {"div_color": (60, 12), "icon_color": (24, 34), "plain_div": (60, 54), "plain_icon": (24, 76)}
    DIC_ERR = (220, 38, 38)
    DIC_PRI = (37, 99, 235)
    dic = ns.get("DIVICON") or {}
    dic_pix = dic.get("pix") or {}

    def dic_pl(boxes):
        """Pillow 用同一份 DIVICON 盒表出图，取同样的逻辑点中心色。"""
        if not boxes:
            return {}
        try:
            bj = CSIV / "_bl_pillow.json"
            bj.write_text(json.dumps({"screen": "M2-BL DIVICON (Pillow)", "nodes": len(boxes),
                                      "boxes": boxes}, ensure_ascii=False, indent=1),
                          encoding="utf-8")
            png = CSIV / "_bl_pillow.png"
            ppr = subprocess.run([sys.executable, "tools/paint_layout.py", str(bj), "-o", str(png)],
                                 cwd=str(ROOT), capture_output=True, text=True,
                                 encoding="utf-8", errors="replace")
            if ppr.returncode != 0:
                return {}
            im = Image.open(png).convert("RGB")
            return {k: im.getpixel((x * 2 + 1, y * 2 + 1)) for k, (x, y) in DIC_PTS.items()}
        except Exception:
            return {}

    dic_p = dic_pl(dic.get("boxes"))

    def dic_near(c, want, tol=8):
        return c is not None and len(c) == 3 and all(abs(c[i] - want[i]) <= tol for i in range(3))

    def dic_ok(mp):
        """div_color=#dc2626、icon_color=#2563eb；plain_div 远离红、plain_icon 远离蓝（反向：全部涂色会红）。"""
        dc, ic = mp.get("div_color"), mp.get("icon_color")
        pd, pi = mp.get("plain_div"), mp.get("plain_icon")
        if dc is None or ic is None or pd is None or pi is None:
            return False
        return (dic_near(tuple(dc), DIC_ERR) and dic_near(tuple(ic), DIC_PRI)
                and not dic_near(tuple(pd), DIC_ERR, 40) and not dic_near(tuple(pi), DIC_PRI, 40))

    p152 = bool(CK.get("ok")) and bool(dic_pix) and dic_ok(dic_pix)
    p153 = bool(CK.get("ok")) and bool(dic_p) and dic_ok(dic_p)

    # ---------- M2-BM：Avatar.shape（Circle/Rounded/Square → 第 41 盒字段 shape → 两侧绘制）----------
    AVS_PTS = {
        "default_corner": (12, 12), "default_center": (44, 44),
        "circle_corner": (12, 84), "circle_center": (44, 116),
        "round_corner": (12, 156), "round_near": (16, 158), "round_center": (44, 188),
        "square_corner": (12, 228), "square_center": (44, 260),
    }
    AVS_MUTED = (229, 231, 235)
    avs = ns.get("AVSHAPE") or {}
    avs_pix = avs.get("pix") or {}

    def avs_pl(boxes):
        """Pillow 用同一份 AVSHAPE 盒表出图，取同样的 9 个逻辑点中心色。"""
        if not boxes:
            return {}
        try:
            bj = CSIV / "_bm_pillow.json"
            bj.write_text(json.dumps({"screen": "M2-BM AVSHAPE (Pillow)", "nodes": len(boxes),
                                      "boxes": boxes}, ensure_ascii=False, indent=1),
                          encoding="utf-8")
            png = CSIV / "_bm_pillow.png"
            ppr = subprocess.run([sys.executable, "tools/paint_layout.py", str(bj), "-o", str(png)],
                                 cwd=str(ROOT), capture_output=True, text=True,
                                 encoding="utf-8", errors="replace")
            if ppr.returncode != 0:
                return {}
            im = Image.open(png).convert("RGB")
            return {k: im.getpixel((x * 2 + 1, y * 2 + 1)) for k, (x, y) in AVS_PTS.items()}
        except Exception:
            return {}

    avs_p = avs_pl(avs.get("boxes"))

    def avs_near(c, want, tol=8):
        return c is not None and len(c) == 3 and all(abs(c[i] - want[i]) <= tol for i in range(3))

    def avs_ok(mp):
        """默认/Circle 角点非 MUTED、中心 MUTED；Rounded 角点非 MUTED、round_near/中心 MUTED；Square 角点/中心 MUTED。"""
        need = ["default_corner", "default_center", "circle_corner", "circle_center",
                "round_corner", "round_near", "round_center", "square_corner", "square_center"]
        if any(mp.get(k) is None for k in need):
            return False
        return (not avs_near(tuple(mp["default_corner"]), AVS_MUTED)
                and avs_near(tuple(mp["default_center"]), AVS_MUTED)
                and not avs_near(tuple(mp["circle_corner"]), AVS_MUTED)
                and avs_near(tuple(mp["circle_center"]), AVS_MUTED)
                and not avs_near(tuple(mp["round_corner"]), AVS_MUTED)
                and avs_near(tuple(mp["round_near"]), AVS_MUTED)
                and avs_near(tuple(mp["round_center"]), AVS_MUTED)
                and avs_near(tuple(mp["square_corner"]), AVS_MUTED)
                and avs_near(tuple(mp["square_center"]), AVS_MUTED))

    p154 = bool(CK.get("ok")) and bool(avs_pix) and avs_ok(avs_pix)
    p155 = bool(CK.get("ok")) and bool(avs_p) and avs_ok(avs_p)

    def bar_pl(boxes, tag):
        """Pillow 后端对**同一份**盒表出图，按同一条色判（E116：两条后端各判一次）。"""
        if not boxes:
            return None
        try:
            bj = CSIV / ("_ar_pillow_%s.json" % tag)
            bj.write_text(json.dumps({"screen": "M2-AR %s (Pillow)" % tag, "nodes": len(boxes),
                                      "boxes": boxes}, ensure_ascii=False, indent=1),
                          encoding="utf-8")
            png = CSIV / ("_ar_pillow_%s.png" % tag)
            ppr = subprocess.run([sys.executable, "tools/paint_layout.py", str(bj), "-o", str(png)],
                                 cwd=str(ROOT), capture_output=True, text=True,
                                 encoding="utf-8", errors="replace")
            if ppr.returncode != 0:
                return None
            im3 = Image.open(png).convert("RGB")
            px3 = im3.load()
            w3, h3 = im3.size
            top = bot = left = right = None
            k3 = n3 = 0
            for yy in range(h3):
                for xx in range(0, w3):
                    p3 = px3[xx, yy]
                    if (abs(p3[0] - 148) <= 6 and abs(p3[1] - 163) <= 6 and abs(p3[2] - 184) <= 6):
                        k3 += 1
                        if top is None:
                            top = yy
                        bot = yy
                        left = xx if left is None else min(left, xx)
                        right = xx if right is None else max(right, xx)
                    n3 += 1
            return {"cov": round(k3 / n3, 4) if n3 else None,
                    "top": None if top is None else round(top / 2, 2),
                    "bot": None if bot is None else round((bot + 1) / 2, 2),
                    "left": None if left is None else round(left / 2, 2),
                    "right": None if right is None else round((right + 1) / 2, 2)}
        except Exception:
            return None

    ar_pl0 = bar_pl((ns.get("BAR0") or {}).get("boxes"), "bar0")
    ar_plmax = bar_pl((ns.get("BARMAX") or {}).get("boxes"), "barmax")
    ar_e = (ar_pl0 is not None and ar_plmax is not None
            and ar_pl0.get("top") is not None and ar_plmax.get("top") is not None
            and abs(ar_pl0.get("top") - 12) <= 2 and abs(ar_plmax.get("top") - 69) <= 2
            and abs(ar_pl0.get("left") - 340) <= 2 and abs(ar_pl0.get("right") - 344) <= 2)

    checks += [
        ("M2-AN 标题分级（%d 级 %s、盒高-字号 %s、墨高 %s、最暗 %s；坏 %d）"
         % (len(hs), an_h_size, an_h_boxh, [p.get("vspan") for p in hs], an_h_dark,
            len(an_h_vbad) + len(an_h_darkbad)), p116),
        ("M2-AN 圆点是圆的（%d 个，盒 %s×%s，ink %s、四角白 %s）"
         % (len(bl1), bl1[0]["w"] if bl1 else "?", bl1[0]["h"] if bl1 else "?",
            an_b_ink, [p.get("cornerWhite") for p in bl1]), p117),
        ("M2-AN 引用竖条不压字（竖条 x=%s w=%s 覆盖 %s；正文留白 %s）"
         % (qb[0]["x"] if qb else "?", qb[0]["w"] if qb else "?",
            [p.get("rowCover") for p in qb], an_q_gap), p118),
        ("M2-AN 代码块底比字浅 20+（底 %s、字最暗 %s、行覆盖 %s）"
         % ([p.get("innerAvg") for p in cb], [p.get("dark") for p in cl],
            [p.get("ink") for p in cl]), p119),
        ("M2-AN 分隔线盖满内容宽（h=%s w=%s 覆盖 %s、在最后 %s）"
         % (hr[0]["h"] if hr else "?", hr[0]["w"] if hr else "?",
            [p.get("rowCover") for p in hr], an_r_last), p120),
        ("M2-AN 节点有框有字且居中（节点 %d 字 %d、出框 %d、偏心 %d、无墨 %d）"
         % (len(nodes), len(labs), len(an_n_out), len(an_n_off), len(an_n_ink)), p121),
        ("M2-AN 边端点贴合（竖段 %d 条、端点不贴 %d、线不连续 %d；横段 %d）"
         % (len(vs), len(an_e_bad), len(an_e_cover), len(hs2)), p122),
        ("M2-AN 箭头朝上且对准（%d 个、方向错 %d、错位 %d、无箭头边 %s；上 %s 下 %s）"
         % (len(ars), len(an_a_dir), len(an_a_x), an_a_none, an_a_top, an_a_bot), p123),
        ("M2-AN 层次等距（%d 层 y %s、层距 %s、每层节点数 %s、行高统一 %s）"
         % (len(an_ys), an_ys, an_l_step, sorted(an_l_cnt.values()), an_l_h), p124),
        (f"M2-AR 条随偏移移动（canvas：BAR0 顶 {ar_top0}、BARMAX 顶 {ar_topmax}，"
         f"差 {None if ar_top0 is None or ar_topmax is None else round(ar_topmax - ar_top0, 1)} ≥40；"
         f"期望 12 / 69）", ar_a),
        (f"M2-AR 不超与 Hidden 不画（BARSHORT cov {gshort.get('cov')}、BARHID cov {ghid.get('cov')} ≤0.001）", ar_b),
        (f"M2-AR 条宽与右边距（BAR0 左缘 {ar_left} / 右缘 {ar_right}，期望 340 / 344：距右 4、宽 4）", ar_c),
        (f"M2-AR Thin 更窄（左 {gthin.get('left')} 右 {gthin.get('right')} → 宽 "
         f"{None if gthin.get('left') is None else round(gthin.get('right') - gthin.get('left'), 1)}，期望 3）", ar_d),
        (f"M2-AS 24 下限与视口上限都执行（BARMIN 顶 {gmin.get('top')} / 底 {gmin.get('bot')}，"
         f"视口高 20；视口下沿以下条色 {gmin.get('spill')} ≤0.001）", as_a),
        (f"M2-AS 两种样式同屏各生效（右缘 thin {ga.get('right')} / rounded {gb.get('right')} 都 344；"
         f"宽 thin {None if ga.get('left') is None else round(ga.get('right') - ga.get('left'), 1)}、"
         f"rounded {None if gb.get('left') is None else round(gb.get('right') - gb.get('left'), 1)}，期望 3 / 6）", as_b),
        (f"M2-AX 溢出量可读（overPx：BAR0 {g0.get('overPx')}、BARMIN {gmin.get('overPx')}、"
         f"BARTINY barH {gtiny.get('barH')} / overPx {gtiny.get('overPx')}；标准态应全 0，"
         f"BAR-7 下 BARMIN 4.00 / BARTINY 16.00）", ax_a),
        (f"M2-AT 带内第三色可识别且不污染条读数（BARTILE：third {ti.get('n')} 像素 "
         f"rgb {t_rgb}、y {ti.get('top')} 起（条底 {gti.get('bot')}）、共行 {ti.get('rowsBoth')}；"
         f"条 {gti.get('top')}..{gti.get('bot')} = barH {gti.get('barH')}）", at_a),
        (f"M2-AT 第三色与条共行的情形真实存在（10_feed：third {tf.get('n')} 像素 rgb {tf.get('rgb')}、"
         f"共行 {tf.get('rowsBoth')} —— 与 BARTILE 的 0 对照，判据不是恒为 0）", at_b),
        (f"M2-AY 浅色第三色可识别（LIGHT 禁用底 241/245/249：third {lti.get('n')} 像素 "
         f"rgb {lt_rgb}、y {lti.get('top')} 起、共行 {lti.get('rowsBoth')}；旧 isNear≥240 会把 1188 像素漏读）", ay_a),
        (f"M2-AR Pillow 同盒表同判（顶 {None if ar_pl0 is None else ar_pl0.get('top')} / "
         f"{None if ar_plmax is None else ar_plmax.get('top')}；左 {None if ar_pl0 is None else ar_pl0.get('left')} / "
         f"右 {None if ar_pl0 is None else ar_pl0.get('right')}）", ar_e),
        ("M2-AP 滚出视口的不画（上沿带上墨 %s ≤0.001；无偏移同带 %s ≥0.02；f1 覆盖 %s→%s）"
         % (ap1.get("regionInk"), ap0.get("regionInk"),
            (ap_off.get("f1") or {}).get("cov"), (ap_on.get("f1") or {}).get("cov")), p125a),
        ("M2-AP 搬进视口的还在画（f3 墨 %s↔%s；f6 由 %s→%s）"
         % (ap_b_off, ap_b_on, (ap_off.get("f6") or {}).get("cov"),
            (ap_on.get("f6") or {}).get("ink")), p125b),
        ("M2-AP 钳位两态同画（999 与 68 逐盒 ink 相同=%s、整屏 %s↔%s）"
         % (ap_on_inks == ap_cl_inks, ap1.get("screenInk"), ap9.get("screenInk")), p125c),
        ("M2-AQ 外层视口之上零墨（both %s / outerOnly %s ≤0.001；无偏移 12..60 带 %s ≥0.01）"
         % (aq_top_both, aq_top_outer, aq_ref_off), n_present and aq_a),
        ("M2-AQ 裁在该停处、该画的仍画（t3 的 12..24 %s ≥0.01、0..12 %s ≤0.001；无偏移同相对位置 %s ≥0.01）"
         % (aq_mid, aq_top, aq_ref_low), n_present and aq_b),
        ("M2-AQ 单层内滚不恒零（innerOnly 的 0..12 %s ≤0.001、12..60 带 %s ≥0.01）"
         % (rg(n_inner, 0), rg(n_inner, 1, 0)), n_present and aq_c),
        ("M2-AQ Pillow 后端同裁（0..12 %s ≤0.001、12..32 %s ≥0.01）"
         % (aq_pl_top, aq_pl_mid), n_present and aq_d),
        ("M2-AU 内层视口下沿裁住（NEST_LONG：内层内部 16..28 %s ≥0.01、下沿 72 以下 76..88 %s "
         "≤0.001；同一盒表不裁时实测 0.0238）" % (au_in, au_below), n_present_long and au_d),
        ("M2-AU Pillow 后端内层下沿同判（base 内部 %s ≥0.01、下沿 %s ≤0.001；"
         "单层裁剪对照 %s ≥0.01）" % (au_pl_in, au_pl_below, au_pl_below_one),
         n_present_long and au_e),
        ("M2-AV 外层视口下沿裁住（AV_DIRECT：外层内部 16..28 %s ≥0.01、下沿 132 以下 136..148 %s "
         "≤0.001；同盒表不裁时实测 0.0148）" % (av_in, av_below), av_present and av_d),
        ("M2-AV Pillow 后端外层下沿同判（base 内部 %s ≥0.01、下沿 %s ≤0.001；"
         "清 clip 对照 %s ≥0.01）" % (av_pl_in, av_pl_below, av_pl_below_nc),
         av_present and av_e),
    ]

    # M2-BA：遮罩下的后置层（借 CUI 的浮层层序；两侧各判一次）
    checks += [
        (f"M2-BA 遮罩下的 Tabs 指示条被蒙灰（canvas：bg {mov_pix.get('bg_ind')} vs Dialog 内 {mov_pix.get('fg_ind')}，"
         f"期望 {list(MOV_PRIMARY_D)} / {list(PRIMARY)}；背景对照 {mov_pix.get('bg_base')}）", p142),
        (f"M2-BA Pillow 后端遮罩下指示条同判（bg {mov_p.get('bg_ind')} vs Dialog 内 {mov_p.get('fg_ind')}；"
         f"背景对照 {mov_p.get('bg_base')}）", p143),
        (f"M2-BA 遮罩下的滚动条被蒙灰（canvas：bg {mov_pix.get('bg_bar')} vs Dialog 内 {mov_pix.get('fg_bar')}，"
         f"期望 {list(MOV_BAR_D)} / {list(MOV_BAR_RGB)}）", p144),
        (f"M2-BA Pillow 后端遮罩下滚动条同判（bg {mov_p.get('bg_bar')} vs Dialog 内 {mov_p.get('fg_bar')}）", p145),
    ]

    # M2-BE：焦点环（第 38 字段 fo；两侧各判一次，反向：内侧/未聚焦盒不得有环色）
    checks += [
        (f"M2-BE canvas 焦点环（ring_top={foc_pix.get('ring_top')} ring_left={foc_pix.get('ring_left')} = INK，"
         f"inner={foc_pix.get('inner')} other_top={foc_pix.get('other_top')} 远离 INK）", p146),
        (f"M2-BE Pillow 后端焦点环同判（ring_top={foc_p.get('ring_top')} ring_left={foc_p.get('ring_left')}，"
         f"inner={foc_p.get('inner')} other_top={foc_p.get('other_top')}）", p147),
    ]

    # M2-BI：悬停环（第 39 字段 hv；两侧各判一次，反向：内侧/未悬停盒不得有悬停环色）
    checks += [
        (f"M2-BI canvas 悬停环（ring_top={hov_pix.get('ring_top')} ring_left={hov_pix.get('ring_left')} = HOVER，"
         f"inner={hov_pix.get('inner')} other_top={hov_pix.get('other_top')} 远离 HOVER）", p148),
        (f"M2-BI Pillow 后端悬停环同判（ring_top={hov_p.get('ring_top')} ring_left={hov_p.get('ring_left')}，"
         f"inner={hov_p.get('inner')} other_top={hov_p.get('other_top')}）", p149),
    ]

    # M2-BJ：按下环（第 40 字段 pr；两侧各判一次，反向：内侧/未按下盒不得有按下环色；样本带 hover 验证悬停先、按下后）
    checks += [
        (f"M2-BJ canvas 按下环（ring_top={prs_pix.get('ring_top')} ring_top2={prs_pix.get('ring_top2')} ring_left={prs_pix.get('ring_left')} = PRESS，"
         f"inner={prs_pix.get('inner')} other_top={prs_pix.get('other_top')} 远离 PRESS）", p150),
        (f"M2-BJ Pillow 后端按下环同判（ring_top={prs_p.get('ring_top')} ring_top2={prs_p.get('ring_top2')} ring_left={prs_p.get('ring_left')}，"
         f"inner={prs_p.get('inner')} other_top={prs_p.get('other_top')}）", p151),
    ]

    # M2-BL：图形件颜色（Divider.color / Icon.color → ink；两侧各判一次 + 反向）
    checks += [
        (f"M2-BL canvas Divider/Icon color（div_color={dic_pix.get('div_color')} = #dc2626，icon_color={dic_pix.get('icon_color')} = #2563eb；"
         f"plain_div={dic_pix.get('plain_div')} 远离红、plain_icon={dic_pix.get('plain_icon')} 远离蓝）", p152),
        (f"M2-BL Pillow 后端 Divider/Icon color 同判（div_color={dic_p.get('div_color')}，icon_color={dic_p.get('icon_color')}；"
         f"plain_div={dic_p.get('plain_div')}，plain_icon={dic_p.get('plain_icon')}）", p153),
    ]

    # M2-BM：Avatar.shape（三态；两侧各判一次 + 反向：Circle 角点空、Rounded 角点空但 near 满、Square 角点满）
    checks += [
        (f"M2-BM canvas Avatar shape（default_corner={avs_pix.get('default_corner')} 非 MUTED、default_center={avs_pix.get('default_center')}；"
         f"circle_corner={avs_pix.get('circle_corner')} 非 MUTED、circle_center={avs_pix.get('circle_center')}；"
         f"round_corner={avs_pix.get('round_corner')} 非 MUTED、round_near={avs_pix.get('round_near')} = MUTED、round_center={avs_pix.get('round_center')}；"
         f"square_corner={avs_pix.get('square_corner')} = MUTED、square_center={avs_pix.get('square_center')}）", p154),
        (f"M2-BM Pillow 后端 Avatar shape 同判（default_corner={avs_p.get('default_corner')}，circle_corner={avs_p.get('circle_corner')}，"
         f"round_corner={avs_p.get('round_corner')}，round_near={avs_p.get('round_near')}，square_corner={avs_p.get('square_corner')}）", p155),
    ]

    # M2-AE：三态收尾。
    # 三态 = PASS / FAIL / SKIP。`SKIP` 是「这一次没能观测」：不计红（红只表示
    # 「观测到了而且不对」），但也不许当通过——有 skip 就退 3（D89）。
    # 现在两个不可测源：canvas 像素采集（M2-AD 的 8 档 Tabs）与 canvas 逐 kind 采集（M2-AG）。
    def is_text_gap(n):
        return bool(text_gap_why) and any(n.startswith(p) for p in TEXT_GAP_PREFIXES)

    def is_skipped(n):
        if is_text_gap(n):
            return True
        return (bool(cpx_why) and (n.startswith("M2-AD ") or n.startswith("M2-AZ "))) or \
               (bool(ck_why) and (n.startswith("M2-AG ") or n.startswith("M2-AH ")
                                  or n.startswith("M2-AK ")
                                  or n.startswith("M2-AL ")
                                  or n.startswith("M2-AM ")
                                  or n.startswith("M2-AN ")
                                  or n.startswith("M2-AP ")
                                  or n.startswith("M2-AQ ")
                                  or n.startswith("M2-AR ")
                                  or n.startswith("M2-AS ")
                                  or n.startswith("M2-AT ")
                                  or n.startswith("M2-AU ")
                                  or n.startswith("M2-AV ")
                                  or n.startswith("M2-AX ")
                                  or n.startswith("M2-AY ")
                                  or n.startswith("M2-BA ")
                                 or n.startswith("M2-BE ")
                                  or n.startswith("M2-BI ")
                                  or n.startswith("M2-BJ ")
                                  or n.startswith("M2-BL ")
                                  or n.startswith("M2-BM ")
                                  or n.startswith("M2-AI canvas ")))

    bad = [n for n, ok in checks if not ok and not is_skipped(n)]
    for n, ok in checks:
        if is_skipped(n):
            _w = ck_why if n.startswith(("M2-AG ", "M2-AH ", "M2-AK ", "M2-AL ", "M2-AM ", "M2-AN ",
                                         "M2-AP ", "M2-AQ ", "M2-AR ", "M2-AS ", "M2-AT ",
                                         "M2-AU ", "M2-AV ", "M2-AX ", "M2-AY ", "M2-BA ", "M2-BE ", "M2-BI ", "M2-BJ ", "M2-BL ", "M2-BM ", "M2-AI canvas ")) else cpx_why
            if is_text_gap(n):
                _w = text_gap_why
            print(f"[SKIP] {n}（{_w}）")
        else:
            print(f"[{'PASS' if ok else 'FAIL'}] {n}")
    skip_n = sum(1 for n, _ in checks if is_skipped(n))
    print(f"TOTAL {len(checks)} 项，红 {len(bad)}，skip {skip_n}{p0_note}；"
          f"dan_off 底色={px('dan_off')} pri_off 底色={px('pri_off')}")
    return 0 if (not bad and not skip_n) else 3


if __name__ == "__main__":
    sys.exit(main())
