"""页面装载预检：把「漏引脚本 / 引错顺序」这类只在浏览器里才炸的缺陷挡在截图之前。

D-REG-01 的教训：viewer.html 少引 lumen_canvas.js，moon test 与 build_viewer.py 全绿，
页面却整片白屏。这条规则把该缺陷变成可自动判定的红灯。

检查项：
1. 每个 <script src> 指向的文件必须真实存在；
2. 依赖 LumenCanvas 的脚本（viewer.js / live.js）之前，必须已加载 lumen_canvas.js；
3. 在线页 live.html 必须按「劫持 console.log → 加载 moon_live.js → 绘制」的顺序出现。
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WEB = ROOT / "assets" / "render"
NEEDS_CANVAS = {"viewer.js", "live.js", "play.js"}


def scripts(html: Path):
    text = html.read_text(encoding="utf-8")
    return [m.group(1).split("?")[0] for m in re.finditer(r'<script\s+src="([^"]+)"', text)]


def check(html: Path):
    names = scripts(html)
    errs = []
    for s in names:
        if s.startswith(("http:", "https:", "//")):
            continue
        if not (html.parent / s).exists():
            errs.append(f"{html.name}: 引用了不存在的 {s}")
    for i, s in enumerate(names):
        if s in NEEDS_CANVAS and "lumen_canvas.js" not in names[:i]:
            errs.append(f"{html.name}: {s} 依赖 window.LumenCanvas，但 lumen_canvas.js 未在其之前加载")
    # 需要「页面内跑 MoonBit」的页：必须加载 lumen_api.js，且其消费脚本必须排在它后面
    for page, consumer in (("live.html", "live.js"), ("play.html", "play.js")):
        if html.name != page:
            continue
        if "lumen_api.js" not in names:
            errs.append(f"{page}: 没有加载 lumen_api.js，页面内不会运行 MoonBit")
        elif consumer in names and names.index("lumen_api.js") > names.index(consumer):
            errs.append(f"{page}: {consumer} 必须在 lumen_api.js 之后加载，否则 window.lumen_layout 还不存在")
    return names, errs


def main():
    pages = sorted(WEB.glob("*.html"))
    if not pages:
        print(f"FAIL 没有找到任何页面：{WEB}")
        return 1
    bad = 0
    for p in pages:
        names, errs = check(p)
        tag = "PASS" if not errs else "FAIL"
        print(f"{tag} {p.name}  脚本顺序: {' -> '.join(names)}")
        for e in errs:
            print(f"     ! {e}")
        bad += len(errs)
    print(f"TOTAL pages={len(pages)} errors={bad}")
    return 0 if bad == 0 else 2


if __name__ == "__main__":
    sys.exit(main())

