# -*- coding: utf-8 -*-
"""Obscura Canvas2D 文字/字体探针（第二弹：字体加载 + 字号/字重/对齐/基线）。

需要容器挂载字体目录 /fonts（bat 里设 LUMEN_PODMAN_FONT_SRC=/mnt/c/Windows/Fonts）。
"""
import importlib.util
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROBE = os.path.join(ROOT, ".csiv", "_canvas_probe2.html")

HTML = r"""<!DOCTYPE html><html><head><meta charset="utf-8">
<style>
@font-face { font-family: 'CssProbe'; src: url('file:///fonts/msyh.ttc'); }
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
  ctx.textBaseline = opts.baseline || 'top';
  ctx.textAlign = opts.align || 'left';
  const setFont = ctx.font;
  let mt = null;
  try { mt = ctx.measureText(str).width; } catch (e) { mt = 'ERR:' + e; }
  ctx.fillText(str, opts.x || 10, opts.y || 20);
  ctx.restore();
  const st = stats(ctx);
  return { name, font, str, setFont, measure: mt, n: st.n, bbox: st.bbox };
}
</script>
<script>
(async function () {
  const grid = document.getElementById('grid');
  const cv = document.createElement('canvas'); cv.width = W; cv.height = H;
  grid.appendChild(cv);
  const ctx = cv.getContext('2d');
  const out = { fonts: {}, tests: [], errors: [] };
  try {
    out.fonts.FontFace = typeof FontFace;
    out.fonts.check0 = document.fonts ? document.fonts.check('24px CssProbe') : null;
  } catch (e) { out.errors.push('fontface init: ' + e); }

  // try FontFace API loading from file:///fonts/msyh.ttc
  try {
    if (typeof FontFace === 'function') {
      const ff = new FontFace('ApiProbe', 'url(file:///fonts/msyh.ttc)');
      document.fonts.add(ff);
      const loaded = await ff.load();
      out.fonts.api = loaded.status;
    }
  } catch (e) { out.errors.push('FontFace api: ' + String(e)); }

  try {
    if (document.fonts && document.fonts.load) {
      const loaded = await document.fonts.load('24px CssProbe', '段1ABC');
      out.fonts.cssLoaded = loaded.length;
    }
  } catch (e) { out.errors.push('fonts.load css: ' + String(e)); }

  const F = '24px "Microsoft YaHei","PingFang SC",sans-serif';
  const FB = 'bold 24px "Microsoft YaHei","PingFang SC",sans-serif';
  const C = '24px CssProbe';
  const CB = 'bold 24px CssProbe';
  const A = '24px ApiProbe';
  const AB = 'bold 24px ApiProbe';
  const tests = [
    ['sans12_ABC', '12px sans-serif', 'ABC', {}],
    ['sans24_ABC', '24px sans-serif', 'ABC', {}],
    ['sans48_ABC', '48px sans-serif', 'ABC', {}],
    ['sans24_cn', '24px sans-serif', '段1中文', {}],
    ['F_ABC', F, 'ABC', {}],
    ['FB_ABC', FB, 'ABC', {}],
    ['F_cn', F, '段1中文', {}],
    ['FB_cn', FB, '段1中文', {}],
    ['C_ABC', C, 'ABC', {}],
    ['CB_ABC', CB, 'ABC', {}],
    ['C_cn', C, '段1中文', {}],
    ['CB_cn', CB, '段1中文', {}],
    ['C_cn_center', C, '段1中文', { align: 'center', x: 110 }],
    ['C_cn_right', C, '段1中文', { align: 'right', x: 210 }],
    ['C_cn_alphabetic', C, '段1中文', { baseline: 'alphabetic', y: 60 }],
    ['C_cn_middle', C, '段1中文', { baseline: 'middle', y: 50 }],
    ['A_ABC', A, 'ABC', {}],
    ['AB_ABC', AB, 'ABC', {}],
    ['A_cn', A, '段1中文', {}],
    ['AB_cn', AB, '段1中文', {}],
    ['C_weight600', '600 24px CssProbe', 'ABC', {}],
    ['C_weight700', '700 24px CssProbe', 'ABC', {}],
    ['C_number', '24px CssProbe', '123', {}],
    ['C_latin_cn', '24px CssProbe', 'A段1', {}],
  ];
  for (const [name, font, str, opts] of tests) {
    try { out.tests.push(run(ctx, name, font, str, opts)); }
    catch (e) { out.tests.push({ name, error: String(e) }); }
  }
  try { out.fonts.check1 = document.fonts.check('24px CssProbe'); } catch (e) {}
  try { out.fonts.check2 = document.fonts.check('24px ApiProbe'); } catch (e) {}
  document.getElementById('px').textContent = JSON.stringify(out);
})();
</script></body></html>
"""


def main():
    os.makedirs(os.path.dirname(PROBE), exist_ok=True)
    with open(PROBE, "w", encoding="utf-8", newline="\n") as f:
        f.write(HTML)
    spec = importlib.util.spec_from_file_location("canvas_px", os.path.join(ROOT, "tools", "canvas_px.py"))
    cpx = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cpx)
    url = "file:///" + PROBE.replace("\\", "/")
    got = cpx.dump_dom(url, timeout_ms=60000, prof_prefix="cprobe2")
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
