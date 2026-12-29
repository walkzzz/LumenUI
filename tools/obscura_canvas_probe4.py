# -*- coding: utf-8 -*-
"""Obscura Canvas2D 文字探针第四弹：把字体复制到工作区（/work 内）再 @font-face / FontFace(url)。

之前 file:///fonts 在 /work 之外，被 Obscura 的 file 策略拒了（NetworkError）；这次放到 .csiv/_fonts/simhei.ttf，
相对 URL 与 file:///work/.csiv/... 都试。
"""
import importlib.util
import json
import os
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROBE = os.path.join(ROOT, ".csiv", "_canvas_probe4.html")
FONTDIR = os.path.join(ROOT, ".csiv", "_fonts")
FONTFILE = os.path.join(FONTDIR, "simhei.ttf")
SRC_CANDS = ["C:/Windows/Fonts/simhei.ttf", "C:/Windows/Fonts/Deng.ttf", "C:/Windows/Fonts/msyh.ttc"]

HTML = r"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
@font-face { font-family: 'CssProbe'; src: url('file:///work/.csiv/_fonts/simhei.ttf'); }
@font-face { font-family: 'CssProbeRel'; src: url('_fonts/simhei.ttf'); }
body{margin:0;background:#fff;font:12px sans-serif}#grid{display:flex;flex-wrap:wrap;gap:4px}
canvas{background:#fff;outline:1px solid #ddd}</style></head><body>
<div id="grid"></div><pre id="px">PENDING</pre>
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
  ctx.textAlign = opts.align || 'left';
  let mt = null;
  try { mt = ctx.measureText(str).width; } catch (e) { mt = 'ERR:' + e; }
  ctx.fillText(str, opts.x || 10, opts.y || 60);
  ctx.restore();
  const st = stats(ctx);
  return { name, font, str, measure: mt, n: st.n, bbox: st.bbox };
}
</script>
<script>
(async function () {
  const out = { errors: [] };
  try {
    const ff = new FontFace('ApiProbe', 'url(file:///work/.csiv/_fonts/simhei.ttf)');
    document.fonts.add(ff);
    const loaded = await ff.load();
    out.apiAbs = loaded.status;
  } catch (e) { out.errors.push('apiAbs: ' + String(e)); }
  try {
    const ff = new FontFace('ApiProbeRel', 'url(_fonts/simhei.ttf)');
    document.fonts.add(ff);
    const loaded = await ff.load();
    out.apiRel = loaded.status;
  } catch (e) { out.errors.push('apiRel: ' + String(e)); }
  try {
    const loaded = await document.fonts.load('24px CssProbe', '段1中文ABC');
    out.cssAbs = loaded.length;
  } catch (e) { out.errors.push('cssAbs: ' + String(e)); }
  try {
    const loaded = await document.fonts.load('24px CssProbeRel', '段1中文ABC');
    out.cssRel = loaded.length;
  } catch (e) { out.errors.push('cssRel: ' + String(e)); }
  try {
    out.checkAbs = document.fonts.check('24px CssProbe', '段1中文ABC');
    out.checkRel = document.fonts.check('24px CssProbeRel', '段1中文ABC');
    out.checkApi = document.fonts.check('24px ApiProbe', '段1中文ABC');
    out.checkApiRel = document.fonts.check('24px ApiProbeRel', '段1中文ABC');
  } catch (e) {}
  const cv = document.createElement('canvas'); cv.width = W; cv.height = H;
  document.getElementById('grid').appendChild(cv);
  const ctx = cv.getContext('2d');
  const tests = [
    ['sans24_cn', '24px sans-serif', '段1中文', {}],
    ['C_ABC', '24px CssProbe', 'ABC', {}],
    ['C_cn', '24px CssProbe', '段1中文', {}],
    ['CB_cn', 'bold 24px CssProbe', '段1中文', {}],
    ['CR_ABC', '24px CssProbeRel', 'ABC', {}],
    ['CR_cn', '24px CssProbeRel', '段1中文', {}],
    ['CRB_cn', 'bold 24px CssProbeRel', '段1中文', {}],
    ['A_cn', '24px ApiProbe', '段1中文', {}],
    ['AB_cn', 'bold 24px ApiProbe', '段1中文', {}],
    ['C_cn_center', '24px CssProbe', '段1中文', { align: 'center', x: 110 }],
    ['C_cn_right', '24px CssProbe', '段1中文', { align: 'right', x: 210 }],
    ['C_cn_top', '24px CssProbe', '段1中文', { baseline: 'top', y: 20 }],
    ['C_cn_middle', '24px CssProbe', '段1中文', { baseline: 'middle', y: 50 }],
  ];
  for (const [name, font, str, opts] of tests) {
    try { out.tests = out.tests || []; out.tests.push(run(ctx, name, font, str, opts)); }
    catch (e) { out.tests.push({ name, error: String(e) }); }
  }
  document.getElementById('px').textContent = JSON.stringify(out);
})();
</script></body></html>
"""


def main():
    os.makedirs(FONTDIR, exist_ok=True)
    src = None
    for p in SRC_CANDS:
        if os.path.exists(p):
            src = p
            break
    if not src:
        print("no host font found")
        return 2
    if not os.path.exists(FONTFILE) or os.path.getsize(FONTFILE) != os.path.getsize(src):
        shutil.copyfile(src, FONTFILE)
    with open(PROBE, "w", encoding="utf-8", newline="\n") as f:
        f.write(HTML)
    spec = importlib.util.spec_from_file_location("canvas_px", os.path.join(ROOT, "tools", "canvas_px.py"))
    cpx = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cpx)
    url = "file:///" + PROBE.replace("\\", "/")
    got = cpx.dump_dom(url, timeout_ms=90000, prof_prefix="cprobe4")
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
