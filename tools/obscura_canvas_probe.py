# -*- coding: utf-8 -*-
"""Obscura Canvas2D 兼容性探针（M2-BH 后续适配用）。

在 Podman 容器里的 Obscura 跑一组最小 Canvas2D 图元，读回每格的像素统计 JSON，
用来定位哪些图元 / 字体串与 Chrome 不同（不是判据，只是诊断工具）。
用法：run_m2bh_canvas_probe.bat（内部设 LUMEN_BROWSER=podman 后跑本脚本）
"""
import importlib.util
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROBE = os.path.join(ROOT, ".csiv", "_canvas_probe.html")

HTML = r"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
body{margin:0;background:#fff;font:12px sans-serif}#grid{display:flex;flex-wrap:wrap;gap:4px}
canvas{background:#fff;outline:1px solid #ddd}</style></head><body>
<div id="grid"></div><pre id="px">PENDING</pre>
<script>
const W = 160, H = 80;
const TESTS = [];
function T(name, fn) { TESTS.push([name, fn]); }
function clear(ctx) { ctx.fillStyle = '#ffffff'; ctx.fillRect(0, 0, W, H); }
function rrPath(ctx, x, y, w, h, r) {
  r = Math.max(0, Math.min(r, w / 2, h / 2));
  ctx.beginPath(); ctx.moveTo(x + r, y);
  ctx.arcTo(x + w, y, x + w, y + h, r);
  ctx.arcTo(x + w, y + h, x, y + h, r);
  ctx.arcTo(x, y + h, x, y, r);
  ctx.arcTo(x, y, x + w, y, r);
  ctx.closePath();
}
T('fillRect', (ctx) => { ctx.fillStyle = '#ff0000'; ctx.fillRect(20, 20, 60, 40); });
T('strokeRect', (ctx) => { ctx.strokeStyle = '#0000ff'; ctx.lineWidth = 4; ctx.strokeRect(20, 20, 60, 40); });
T('arcFill', (ctx) => { ctx.beginPath(); ctx.arc(80, 40, 20, 0, Math.PI * 2); ctx.fillStyle = '#ff0000'; ctx.fill(); });
T('arcStroke', (ctx) => { ctx.beginPath(); ctx.arc(80, 40, 20, 0, Math.PI * 2); ctx.strokeStyle = '#0000ff'; ctx.lineWidth = 4; ctx.stroke(); });
T('arcPartialStroke', (ctx) => { ctx.beginPath(); ctx.arc(80, 40, 20, -Math.PI / 2, Math.PI, false); ctx.strokeStyle = '#0000ff'; ctx.lineWidth = 4; ctx.stroke(); });
T('ellipseFill', (ctx) => { ctx.beginPath(); ctx.ellipse(80, 40, 30, 15, 0, 0, Math.PI * 2); ctx.fillStyle = '#ff0000'; ctx.fill(); });
T('ellipseStroke', (ctx) => { ctx.beginPath(); ctx.ellipse(80, 40, 30, 15, 0, 0, Math.PI * 2); ctx.strokeStyle = '#0000ff'; ctx.lineWidth = 4; ctx.stroke(); });
T('roundRectFill', (ctx) => { ctx.beginPath(); ctx.roundRect(20, 20, 120, 40, 10); ctx.fillStyle = '#ff0000'; ctx.fill(); });
T('roundRectStroke', (ctx) => { ctx.beginPath(); ctx.roundRect(20, 20, 120, 40, 10); ctx.strokeStyle = '#0000ff'; ctx.lineWidth = 4; ctx.stroke(); });
T('roundRectSharpFill', (ctx) => { ctx.beginPath(); ctx.roundRect(20, 20, 120, 40, 0); ctx.fillStyle = '#ff0000'; ctx.fill(); });
T('arcToFill', (ctx) => { rrPath(ctx, 20, 20, 120, 40, 10); ctx.fillStyle = '#ff0000'; ctx.fill(); });
T('arcToStroke', (ctx) => { rrPath(ctx, 20, 20, 120, 40, 10); ctx.strokeStyle = '#0000ff'; ctx.lineWidth = 4; ctx.stroke(); });
T('polygonFill', (ctx) => { ctx.beginPath(); ctx.moveTo(80, 15); ctx.lineTo(130, 65); ctx.lineTo(30, 65); ctx.closePath(); ctx.fillStyle = '#ff0000'; ctx.fill(); });
T('polygonStroke', (ctx) => { ctx.beginPath(); ctx.moveTo(80, 15); ctx.lineTo(130, 65); ctx.lineTo(30, 65); ctx.closePath(); ctx.strokeStyle = '#0000ff'; ctx.lineWidth = 4; ctx.stroke(); });
T('clipRect', (ctx) => { ctx.save(); ctx.beginPath(); ctx.rect(40, 20, 60, 40); ctx.clip(); ctx.fillStyle = '#ff0000'; ctx.fillRect(0, 0, W, H); ctx.restore(); });
T('clipRectRestore', (ctx) => { ctx.save(); ctx.beginPath(); ctx.rect(40, 20, 60, 40); ctx.clip(); ctx.fillStyle = '#ff0000'; ctx.fillRect(0, 0, W, H); ctx.restore(); ctx.fillStyle = '#0000ff'; ctx.fillRect(10, 10, 20, 20); });
T('clipRoundRect', (ctx) => { ctx.save(); ctx.beginPath(); ctx.roundRect(40, 20, 60, 40, 10); ctx.clip(); ctx.fillStyle = '#ff0000'; ctx.fillRect(0, 0, W, H); ctx.restore(); });
T('saveRestoreStyle', (ctx) => { ctx.fillStyle = '#ff0000'; ctx.save(); ctx.fillStyle = '#0000ff'; ctx.fillRect(20, 20, 30, 30); ctx.restore(); ctx.fillRect(70, 20, 30, 30); });
T('rgbaFill', (ctx) => { ctx.fillStyle = 'rgba(0,0,0,0.45)'; ctx.fillRect(20, 20, 80, 40); });
T('fillTextPlain', (ctx) => { ctx.font = '24px sans-serif'; ctx.fillStyle = '#000000'; ctx.textBaseline = 'top'; ctx.fillText('ABC', 10, 10); });
T('fillTextBold', (ctx) => { ctx.font = 'bold 24px sans-serif'; ctx.fillStyle = '#000000'; ctx.textBaseline = 'top'; ctx.fillText('ABC', 10, 10); });
T('fillTextQuoted', (ctx) => { ctx.font = '24px "Microsoft YaHei","PingFang SC",sans-serif'; ctx.fillStyle = '#000000'; ctx.textBaseline = 'top'; ctx.fillText('ABC', 10, 10); });
T('fillTextQuotedBold', (ctx) => { ctx.font = 'bold 24px "Microsoft YaHei","PingFang SC",sans-serif'; ctx.fillStyle = '#000000'; ctx.textBaseline = 'top'; ctx.fillText('ABC', 10, 10); });
T('fillTextInk', (ctx) => { ctx.font = '24px sans-serif'; ctx.fillStyle = '#111827'; ctx.textBaseline = 'top'; ctx.fillText('ABC', 10, 10); });
T('fillTextBlue', (ctx) => { ctx.font = '24px sans-serif'; ctx.fillStyle = '#2563eb'; ctx.textBaseline = 'top'; ctx.fillText('ABC', 10, 10); });
T('fillTextChinese', (ctx) => { ctx.font = '24px sans-serif'; ctx.fillStyle = '#000000'; ctx.textBaseline = 'top'; ctx.fillText('段1', 10, 10); });
T('fillTextChineseQuoted', (ctx) => { ctx.font = '24px "Microsoft YaHei","PingFang SC",sans-serif'; ctx.fillStyle = '#000000'; ctx.textBaseline = 'top'; ctx.fillText('段1', 10, 10); });
T('fillTextCenter', (ctx) => { ctx.font = '24px sans-serif'; ctx.fillStyle = '#000000'; ctx.textBaseline = 'top'; ctx.textAlign = 'center'; ctx.fillText('ABC', 80, 10); });
T('fillTextRight', (ctx) => { ctx.font = '24px sans-serif'; ctx.fillStyle = '#000000'; ctx.textBaseline = 'top'; ctx.textAlign = 'right'; ctx.fillText('ABC', 150, 10); });
T('fillTextAlphabetic', (ctx) => { ctx.font = '24px sans-serif'; ctx.fillStyle = '#000000'; ctx.fillText('ABC', 10, 40); });
T('fillTextShadowColorAlpha', (ctx) => { ctx.font = '24px sans-serif'; ctx.fillStyle = '#2563eb'; ctx.textBaseline = 'top'; ctx.fillText('段1', 10, 10); });
</script>
<script>
(function () {
  const grid = document.getElementById('grid');
  const out = { ua: navigator.userAgent, tests: {}, measures: {} };
  const cv = document.createElement('canvas'); cv.width = W; cv.height = H;
  grid.appendChild(cv);
  const ctx = cv.getContext('2d');
  function near(p, r, g, b, tol) { return Math.abs(p[0]-r)<=tol && Math.abs(p[1]-g)<=tol && Math.abs(p[2]-b)<=tol; }
  function stats() {
    const d = ctx.getImageData(0, 0, W, H).data;
    const at = (x, y) => { const i = (y * W + x) * 4; return [d[i], d[i+1], d[i+2], d[i+3]]; };
    let n = 0, red = 0, blue = 0, dark = 0, x0 = 1e9, y0 = 1e9, x1 = -1, y1 = -1;
    let tl = 0, tr = 0, bl = 0, br = 0;
    for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
      const p = at(x, y);
      const white = p[0] > 244 && p[1] > 244 && p[2] > 244;
      if (!white) {
        n++;
        if (x < x0) x0 = x; if (x > x1) x1 = x;
        if (y < y0) y0 = y; if (y > y1) y1 = y;
        if (x < 8 && y < 8) tl++;
        if (x >= W - 8 && y < 8) tr++;
        if (x < 8 && y >= H - 8) bl++;
        if (x >= W - 8 && y >= H - 8) br++;
      }
      if (p[0] > 200 && p[1] < 60 && p[2] < 60) red++;
      if (p[2] > 200 && p[0] < 60 && p[1] < 60) blue++;
      if (p[0] < 120 && p[1] < 120 && p[2] < 120) dark++;
    }
    return { n, red, blue, dark, bbox: x1 < 0 ? null : [x0, y0, x1, y1],
             corners: [tl, tr, bl, br], center: at(80, 40).slice(0, 3),
             c20: at(25, 25).slice(0, 3), c40: at(80, 25).slice(0, 3) };
  }
  for (const [name, fn] of TESTS) {
    try {
      clear(ctx);
      ctx.save();
      fn(ctx);
      ctx.restore();
      out.tests[name] = stats();
    } catch (e) {
      out.tests[name] = { error: String(e) };
    }
  }
  // measureText
  const mcv = document.createElement('canvas'); mcv.width = 10; mcv.height = 10;
  const mctx = mcv.getContext('2d');
  for (const f of ['24px sans-serif', 'bold 24px sans-serif',
                   '24px "Microsoft YaHei","PingFang SC",sans-serif']) {
    try {
      mctx.font = f;
      out.measures[f] = {
        ABC: mctx.measureText('ABC').width,
        duan1: mctx.measureText('段1').width,
        i: mctx.measureText('i').width,
        W: mctx.measureText('W').width,
      };
    } catch (e) { out.measures[f] = { error: String(e) }; }
  }
  out.ctx = {
    roundRect: typeof ctx.roundRect,
    ellipse: typeof ctx.ellipse,
    arcTo: typeof ctx.arcTo,
    filter: typeof ctx.filter,
  };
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
    got = cpx.dump_dom(url, timeout_ms=60000, prof_prefix="cprobe")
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
