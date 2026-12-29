# -*- coding: utf-8 -*-
"""Obscura Canvas2D 文字探针第五弹：data: URL 字体（外部 CSS / 外部 JS），不经过 file:// 网络加载。"""
import base64
import importlib.util
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROBE = os.path.join(ROOT, ".csiv", "_canvas_probe5.html")
CSSF = os.path.join(ROOT, ".csiv", "_font_data.css")
JSF = os.path.join(ROOT, ".csiv", "_font_data_url.js")
FONT_CANDS = ["C:/Windows/Fonts/simhei.ttf", "C:/Windows/Fonts/Deng.ttf", "C:/Windows/Fonts/msyh.ttc"]

HTML = r"""<!DOCTYPE html><html><head><meta charset="utf-8">
<link rel="stylesheet" href="_font_data.css">
<style>body{margin:0;background:#fff;font:12px sans-serif}#grid{display:flex;flex-wrap:wrap;gap:4px}
canvas{background:#fff;outline:1px solid #ddd}</style></head><body>
<div id="grid"></div><pre id="px">PENDING</pre>
<script src="_font_data_url.js"></script>
<script>
const W = 220, H = 100;
function stats(ctx) {
  const d = ctx.getImageData(0, 0, W, H).data;
  let n = 0, x0 = 1e9, y0 = 1e9, x1 = -1, y1 = -1;
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
    const i = (y * W + x) * 4;
    if (!(d[i] > 244 && d[i+1] > 244 && d[i+2] > 244)) {
      n++;
      if (x < x0) x0 = x; if (x > x1) x1 = x;
      if (y < y0) y0 = y; if (y > y1) y1 = y;
    }
  }
  return { n, bbox: x1 < 0 ? null : [x0, y0, x1, y1] };
}
function run(ctx, name, font, str, opts) {
  opts = opts || {};
  ctx.fillStyle = '#ffffff'; ctx.fillRect(0, 0, W, H);
  ctx.save();
  ctx.font = font;
  ctx.fillStyle = '#000000';
  ctx.textBaseline = opts.baseline || 'alphabetic';
  ctx.textAlign = 'left';
  let mt = null;
  try { mt = ctx.measureText(str).width; } catch (e) { mt = 'ERR:' + e; }
  ctx.fillText(str, 10, opts.y || 60);
  ctx.restore();
  const st = stats(ctx);
  return { name, font, str, measure: mt, n: st.n, bbox: st.bbox };
}
</script>
<script>
(async function () {
  const out = { errors: [] };
  try {
    const du = window.__FONT_DATA_URL || '';
    out.dataUrlLen = du.length;
    const ff = new FontFace('DataApi', du);
    const loaded = await ff.load();
    document.fonts.add(loaded);
    out.api = loaded.status;
  } catch (e) { out.errors.push('api: ' + String(e)); }
  try {
    const loaded = await document.fonts.load('24px DataCss', '段1中文ABC');
    out.css = loaded.length;
  } catch (e) { out.errors.push('css: ' + String(e)); }
  try {
    out.checkCss = document.fonts.check('24px DataCss', '段1中文ABC');
    out.checkApi = document.fonts.check('24px DataApi', '段1中文ABC');
  } catch (e) {}
  const cv = document.createElement('canvas'); cv.width = W; cv.height = H;
  document.getElementById('grid').appendChild(cv);
  const ctx = cv.getContext('2d');
  const tests = [
    ['sans24_cn', '24px sans-serif', '段1中文', {}],
    ['C_ABC', '24px DataCss', 'ABC', {}],
    ['C_cn', '24px DataCss', '段1中文', {}],
    ['C32_cn', '32px DataCss', '段1中文', {}],
    ['CB_cn', 'bold 24px DataCss', '段1中文', {}],
    ['A_ABC', '24px DataApi', 'ABC', {}],
    ['A_cn', '24px DataApi', '段1中文', {}],
    ['AB_cn', 'bold 24px DataApi', '段1中文', {}],
    ['C_cn_center', '24px DataCss', '段1中文', { align: 'center', x: 110 }],
    ['C_cn_top', '24px DataCss', '段1中文', { baseline: 'top', y: 20 }],
  ];
  out.tests = [];
  for (const [name, font, str, opts] of tests) {
    try { out.tests.push(run(ctx, name, font, str, opts)); }
    catch (e) { out.tests.push({ name, error: String(e) }); }
  }
  document.getElementById('px').textContent = JSON.stringify(out);
})();
</script></body></html>
"""


def main():
    src = None
    for p in FONT_CANDS:
        if os.path.exists(p):
            src = p
            break
    if not src:
        print("no host font")
        return 2
    raw = open(src, "rb").read()
    b64 = base64.b64encode(raw).decode("ascii")
    data_url = "data:font/ttf;base64," + b64
    with open(CSSF, "w", encoding="ascii", newline="\n") as f:
        f.write("@font-face{font-family:'DataCss';src:url(" + data_url + ");}\n")
    with open(JSF, "w", encoding="ascii", newline="\n") as f:
        f.write('window.__FONT_DATA_URL="' + data_url + '";\n')
    with open(PROBE, "w", encoding="utf-8", newline="\n") as f:
        f.write(HTML)
    spec = importlib.util.spec_from_file_location("canvas_px", os.path.join(ROOT, "tools", "canvas_px.py"))
    cpx = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cpx)
    url = "file:///" + PROBE.replace("\\", "/")
    got = cpx.dump_dom(url, timeout_ms=120000, prof_prefix="cprobe5")
    print("via=%s ok=%s rc=%s why=%s" % (got.get("kind"), got.get("ok"), got.get("rc"), got.get("why")))
    if not got.get("ok"):
        print(json.dumps(got, ensure_ascii=False, indent=1))
        return 3
    obj, err = cpx.extract_px(got.get("dom") or "")
    if obj is None:
        print("parse failed:", err)
        print((got.get("dom") or "")[-800:])
        return 3
    print(json.dumps(obj, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
