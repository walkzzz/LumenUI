# -*- coding: utf-8 -*-
"""Obscura Canvas2D 文字探针第三弹：把宿主字体作为 ArrayBuffer 喂给 FontFace（不走 file:// 网络加载）。

生成的 HTML 只引用外部 _font_probe.js（base64），避免 dump html 把 10MB 字体再吐一遍。
"""
import base64
import importlib.util
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROBE = os.path.join(ROOT, ".csiv", "_canvas_probe3.html")
FONTJS = os.path.join(ROOT, ".csiv", "_font_probe.js")

FONT_CANDS = [
    "C:/Windows/Fonts/simhei.ttf",
    "C:/Windows/Fonts/Deng.ttf",
    "C:/Windows/Fonts/msyh.ttc",
    "C:/Windows/Fonts/msyh.ttf",
]

HTML = r"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
body{margin:0;background:#fff;font:12px sans-serif}#grid{display:flex;flex-wrap:wrap;gap:4px}
canvas{background:#fff;outline:1px solid #ddd}</style></head><body>
<div id="grid"></div><pre id="px">PENDING</pre>
<script src="_font_probe.js"></script>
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
  const out = { fontFile: document.documentElement.getAttribute('data-font') || '', errors: [], tests: [] };
  try {
    const b64 = window.__PROBE_FONT_B64 || '';
    out.b64len = b64.length;
    const bin = atob(b64);
    const bytes = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
    out.bytes = bytes.length;
    if (typeof FontFace === 'function') {
      const ff = new FontFace('LumenProbe', bytes.buffer);
      const loaded = await ff.load();
      document.fonts.add(loaded);
      out.fontStatus = loaded.status;
      out.check = document.fonts.check('24px LumenProbe', '段1中文ABC');
    } else {
      out.errors.push('no FontFace');
    }
  } catch (e) {
    out.errors.push('FontFace bytes: ' + String(e));
  }
  const cv = document.createElement('canvas'); cv.width = W; cv.height = H;
  document.getElementById('grid').appendChild(cv);
  const ctx = cv.getContext('2d');
  const tests = [
    ['sans24_ABC', '24px sans-serif', 'ABC', {}],
    ['sans24_cn', '24px sans-serif', '段1中文', {}],
    ['P_ABC', '24px LumenProbe', 'ABC', {}],
    ['P_cn', '24px LumenProbe', '段1中文', {}],
    ['P24_ABC', '24px "LumenProbe"', 'ABC', {}],
    ['P24_cn', '24px "LumenProbe"', '段1中文', {}],
    ['P32_cn', '32px LumenProbe', '段1中文', {}],
    ['P48_cn', '48px LumenProbe', '段1中文', {}],
    ['P_bold_cn', 'bold 24px LumenProbe', '段1中文', {}],
    ['P_cn_top', '24px LumenProbe', '段1中文', { baseline: 'top', y: 20 }],
    ['P_cn_middle', '24px LumenProbe', '段1中文', { baseline: 'middle', y: 50 }],
  ];
  for (const [name, font, str, opts] of tests) {
    try { out.tests.push(run(ctx, name, font, str, opts)); }
    catch (e) { out.tests.push({ name, error: String(e) }); }
  }
  document.getElementById('px').textContent = JSON.stringify(out);
})();
</script></body></html>
"""


def main():
    font_path = None
    for p in FONT_CANDS:
        if os.path.exists(p):
            font_path = p
            break
    if not font_path:
        print("no host font found in", FONT_CANDS)
        return 2
    raw = open(font_path, "rb").read()
    b64 = base64.b64encode(raw).decode("ascii")
    with open(FONTJS, "w", encoding="ascii", newline="\n") as f:
        f.write('window.__PROBE_FONT_B64="' + b64 + '";\n')
    os.makedirs(os.path.dirname(PROBE), exist_ok=True)
    html = HTML.replace("<html><head>", "<html data-font=\"%s\"><head>" % os.path.basename(font_path), 1)
    with open(PROBE, "w", encoding="utf-8", newline="\n") as f:
        f.write(html)
    spec = importlib.util.spec_from_file_location("canvas_px", os.path.join(ROOT, "tools", "canvas_px.py"))
    cpx = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cpx)
    url = "file:///" + PROBE.replace("\\", "/")
    got = cpx.dump_dom(url, timeout_ms=90000, prof_prefix="cprobe3")
    print("via=%s ok=%s rc=%s why=%s font=%s" % (
        got.get("kind"), got.get("ok"), got.get("rc"), got.get("why"), os.path.basename(font_path)))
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
