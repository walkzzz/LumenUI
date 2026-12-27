# -*- coding: utf-8 -*-
"""M2-AD 起点实验：能不能在 headless Chrome 里读到 canvas 的真像素？

做法：生成一个极简页（只加载 lumen_api.js + lumen_canvas.js），把一屏画进 `#grid`，
在页内用 `ctx.getImageData` 逐屏统计，把结果写进 `<pre id="px">`，
再用 `chrome --headless=new --dump-dom` 抓回来解析。

要回答三件事：
1. `getImageData` 在 file:// 下会不会被 taint（跨源污染）——只要不画外部图就不会。
2. `--dump-dom` 能不能拿到**页面执行之后**的 DOM（而不是初始 HTML）。
3. 页内统计与 Pillow 侧同口径能对上多少（决定后续判据要不要容差）。

八档同 M2-AC：96/360 宽 × 3/8/16/32 段。真 `Tabs` + `Button{Ghost}` 段。
"""
import json
import os
import random
import subprocess

ROOT = r"D:\forMoonbit365\LumenUI"
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
CSIV = os.path.join(ROOT, ".csiv")

# 与 check_paint 的 band_text 同口径：蓝 = p[2]-p[0] > 80
JS_STATS = r"""
function pxStats(cv, segs, sc) {
  const ctx = cv.getContext('2d');
  const W = cv.width, H = cv.height;
  const d = ctx.getImageData(0, 0, W, H).data;
  const at = (x, y) => { const i = (y * W + x) * 4; return [d[i], d[i+1], d[i+2]]; };
  const isInk = (p) => !(p[0] > 244 && p[1] > 244 && p[2] > 244);
  const isBlue = (p) => (p[2] - p[0]) > 80;
  // SEL = #4f46e5（lumen_canvas.js 的 SEL 常量），±40 容差吃掉抗锯齿
  const isSel = (p) => Math.abs(p[0] - 79) < 40 && Math.abs(p[1] - 70) < 40 && Math.abs(p[2] - 229) < 40;
  let ink = 0, blue = 0, sel = 0, tot = 0;
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
    const p = at(x, y); tot++;
    if (isInk(p)) ink++;
    if (isBlue(p)) blue++;
    if (isSel(p)) sel++;
  }
  const per = segs.map((s) => {
    // S = 2：canvas 像素是逻辑坐标的 2 倍（lumen_canvas.js 顶部 `const S = 2`）
    const x0 = s.x * sc, y0 = s.y * sc, x1 = (s.x + s.w) * sc, y1 = (s.y + s.h) * sc;
    let si = 0, sb = 0, ss = 0, sn = 0;
    for (let y = y0; y < y1; y++) for (let x = x0; x < x1; x++) {
      const p = at(x, y); sn++;
      if (isInk(p)) si++;
      if (isBlue(p)) sb++;
      if (isSel(p)) ss++;
    }
    return { id: s.id, w: s.w, ink: +(si / sn).toFixed(3), blue: sb, sel: ss };
  });
  return { w: W, h: H, ink: +(ink / tot).toFixed(4), blue: blue, sel: sel, per: per };
}
"""


def build_html(width, n, label="段", extra=""):
    return """<!DOCTYPE html><html><head><meta charset="utf-8"><style>
body{margin:0;background:#fff}#grid{display:flex;gap:8px}
canvas{background:#fff}</style></head><body>
<div id="grid"></div><div id="stats"></div><pre id="px">PENDING</pre>
<script src="../assets/render/lumen_api.js"></script>
<script src="../assets/render/lumen_canvas.js"></script>
<script>
(function(){
  const W = %d, N = %d, LB = %s, EXTRA = %s;
  const src = ['Column { id: "root", padding: 0, spacing: 0, width: ' + W + ' }',
               'Tabs { id: "bar", parent_id: "root"' + EXTRA + ' }']
    .concat(Array.from({length: N}, (_, i) =>
      'Button { id: "s' + i + '", parent_id: "bar", label: "' + LB + (i+1) + '", variant: Ghost }'))
    .join('\\n');
  const r = JSON.parse(window.lumen_render(src));
  const screens = [{ screen: 'MAD ' + W + '/' + N, boxes: r.boxes }];
  window.LumenCanvas.mount(screens, 'grid', 'stats');
  const cv = document.querySelector('#grid canvas');
  const segs = r.boxes.filter((b) => b.parent === 'bar')
    .map((b) => ({ id: b.id, x: b.x, y: b.y, w: b.w, h: b.h }));
  const maxX = Math.max.apply(null, r.boxes.map((b) => b.x + b.w));
  const sc = cv.width / maxX;
  %s
  const st = pxStats(cv, segs, sc);
  st.n = N; st.reqW = W; st.reqN = N;
  document.getElementById('px').textContent = JSON.stringify(st);
})();
</script></body></html>
""" % (width, n, json.dumps(label, ensure_ascii=False), json.dumps(extra), JS_STATS)


def shot(width, n, extra=""):
    html = os.path.join(CSIV, "_mad_probe.html")
    open(html, "w", encoding="utf-8", newline="\n").write(build_html(width, n, "段", extra))
    prof = os.path.join(os.environ["TEMP"], "mad_%d" % random.randint(1, 10 ** 7))
    url = "file:///" + html.replace("\\", "/")
    r = subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars",
                        "--force-device-scale-factor=1", "--window-size=800,600",
                        "--virtual-time-budget=15000", "--user-data-dir=" + prof,
                        "--dump-dom", url], capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    dom = r.stdout or ""
    i, j = dom.find('<pre id="px">'), dom.find("</pre>", dom.find('<pre id="px">'))
    if i < 0 or j < 0:
        return {"ERROR": "未找到 #px", "rc": r.returncode, "tail": (r.stderr or "")[-400:]}
    return json.loads(dom[i + len('<pre id="px">'):j])


if __name__ == "__main__":
    rows = []
    for W in (360, 96):
        for n in (3, 8, 16, 32):
            st = shot(W, n)
            rows.append({"req": "%d/%d" % (W, n), **st})
            print(W, n, "->", json.dumps(st, ensure_ascii=False)[:260])
    open(os.path.join(CSIV, "exp_mad.json"), "w", encoding="utf-8").write(
        json.dumps(rows, ensure_ascii=False, indent=1))
