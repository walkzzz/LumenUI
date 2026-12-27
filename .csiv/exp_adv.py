# -*- coding: utf-8 -*-
"""M2-AH 第三跑：给「半角 0.55 系数」找依据。

M2-AH 第二跑实测出 2 条 C 违规：`tw < canvas advance`
（`手冲咖啡壶 500ml` tw=166 / advC=168.52；`¥ 189` tw=60 / advC=60.82）。
说明单系数 0.55 在半角串上不够保守。要定的不是「再拍一个大一点的小数」，
而是**每个字符类在两端各自的 advance 上界**——声明宽度取上界，两端才都安全。

本脚本对一个字符集 × 一组字号，量：
  advC = 浏览器 measureText（lumen_canvas.js 用的同一字体串）
  advP = Pillow msyh.ttc 的 getlength
输出每类 max(advC, advP)/size 的实测上界，供字宽表分类查表用。

只读：输出 .csiv/exp_adv.json。
"""
import io
import json
import os
import random
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import canvas_px  # noqa: E402
from paint_layout import font  # noqa: E402

SIZES = [12, 13, 14, 16, 18, 20, 22, 24]
# 每类给足代表字：全角汉字、全角标点、拉丁小写、拉丁大写、数字、空格、半角符号
GROUPS = {
    "cjk": ["中", "文", "登", "录", "获", "赞", "手", "冲"],
    "cjk_punct": ["：", "，", "、", "！", "（", "）", "。"],
    "latin_lower": ["m", "l", "k", "a", "i", "w"],
    "latin_upper": ["A", "W", "M", "I"],
    "digit": ["0", "1", "5", "8", "9"],
    "space": [" "],
    "symbol": ["¥", "￥", ".", "#", "-", "_", ":"],
}
CHARS = [c for g in GROUPS.values() for c in g]

HTML = """<!DOCTYPE html><html><head><meta charset="utf-8"></head><body>
<pre id="px">PENDING</pre>
<script>
const SIZES = %s, CHARS = %s;
const F = %s;
const ctx = document.createElement('canvas').getContext('2d');
const out = [];
for (const sz of SIZES) {
  for (const c of CHARS) {
    ctx.font = sz + 'px ' + F;
    out.push([c, sz, +ctx.measureText(c).width.toFixed(3)]);
  }
}
document.getElementById('px').textContent = JSON.stringify({FONT: F, rows: out});
</script></body></html>
"""


def adv_canvas(chars=None, sizes=None):
    chrome = canvas_px._chrome()
    if not chrome:
        print("FAIL 找不到 chrome")
        sys.exit(3)
    # 字体串从 lumen_canvas.js 读，保证与绘制端同一份（不在这里抄第二遍）。
    js = io.open(os.path.join(ROOT, "assets", "render", "lumen_canvas.js"),
                 encoding="utf-8", newline="").read()
    i = js.find("const FONT = ")
    j = js.find(";", i)
    fontstr = js[i + len("const FONT = "):j].strip()
    probe = os.path.join(ROOT, ".csiv", "_adv_probe.html")
    with io.open(probe, "w", encoding="utf-8", newline="\n") as f:
        f.write(HTML % (json.dumps(sizes or SIZES),
                        json.dumps(chars or CHARS, ensure_ascii=False), fontstr))
    prof = os.path.join(os.environ.get("TEMP", "."), "adv_%d" % random.randint(1, 10 ** 7))
    url = "file:///" + probe.replace("\\", "/")
    try:
        r = subprocess.run([chrome, "--headless=new", "--disable-gpu", "--hide-scrollbars",
                            "--force-device-scale-factor=1", "--virtual-time-budget=8000",
                            "--user-data-dir=" + prof, "--dump-dom", url],
                           capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=60)
    finally:
        shutil.rmtree(prof, ignore_errors=True)
    dom = r.stdout or ""
    k = dom.find('<pre id="px">')
    body = dom[k + len('<pre id="px">'):dom.find("</pre>", k)].strip()
    if body in ("", "PENDING"):
        print("FAIL 探针没跑完")
        sys.exit(3)
    # `--dump-dom` 是 HTML 序列化：`&` `<` `>` `"` 会被写成实体。
    # 不还原的话，这三个字符会以 `&amp;` 之类的键出现，查表查不到（第一跑就少了 3 项）。
    import html as _html
    return json.loads(_html.unescape(body))


def main():
    got = adv_canvas()
    adv = {}
    for c, sz, w in got["rows"]:
        adv[(c, sz)] = w
    rows = []
    for c in CHARS:
        for sz in SIZES:
            ac = adv[(c, sz)]
            ap = float(font(sz).getlength(c))
            rows.append({"ch": c, "size": sz, "advC": round(ac, 3), "advP": round(ap, 3),
                         "kC": round(ac / sz, 4), "kP": round(ap / sz, 4),
                         "kMax": round(max(ac, ap) / sz, 4)})
    json.dump({"font": got["FONT"], "rows": rows,
               "groups": {g: cs for g, cs in GROUPS.items()}},
              io.open(os.path.join(ROOT, ".csiv", "exp_adv.json"), "w",
                      encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)

    print("字体串（绘制端原文）：%s" % got["FONT"])
    print("\n逐类上界（max(advC,advP)/size 的最大值，按字号全量取）")
    print("%-12s %-8s %-8s %-8s %s" % ("group", "kMax", "kC", "kP", "最宽的字"))
    for g, cs in GROUPS.items():
        sub = [r for r in rows if r["ch"] in cs]
        km = max(sub, key=lambda r: r["kMax"])
        kc = max(sub, key=lambda r: r["kC"])
        kp = max(sub, key=lambda r: r["kP"])
        print("%-12s %-8.4f %-8.4f %-8.4f %s(%d)" %
              (g, km["kMax"], kc["kC"], kp["kP"], km["ch"], km["size"]))

    print("\n单系数 0.55 的检验（半角类里 kMax > 0.55 的字）")
    bad = [r for g, cs in GROUPS.items() if g not in ("cjk", "cjk_punct")
           for r in rows if r["ch"] in cs and r["kMax"] > 0.55]
    seen = set()
    for r in bad:
        if r["ch"] in seen:
            continue
        seen.add(r["ch"])
        print("  %r kMax=%.4f (advC/size=%.4f advP/size=%.4f) @%dpx" %
              (r["ch"], r["kMax"], r["kC"], r["kP"], r["size"]))
    print("\n半角类全局最大 kMax = %.4f" % max(r["kMax"] for g, cs in GROUPS.items()
                                          if g not in ("cjk", "cjk_punct")
                                          for r in rows if r["ch"] in cs))
    cj = [r for g in ("cjk", "cjk_punct") for r in rows if r["ch"] in GROUPS[g]]
    print("全角类全局最大 kMax = %.4f（0.98 以下说明「全角=字号」是安全上界）" %
          max(r["kMax"] for r in cj))


if __name__ == "__main__":
    main()
