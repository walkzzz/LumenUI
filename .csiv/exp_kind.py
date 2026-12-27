# -*- coding: utf-8 -*-
"""M2-AG 起点实验（只读）：11 屏真语料里「canvas 到底怎么画的」——按 kind 取局部像素读数。

为什么要先量：D90 的原话是「其余 30 个 kind 无像素判据」，但 11 屏真语料只覆盖 13 个 kind，
而且其中大半没有可判的视觉差异（Column/Row/Stack/Divider）。真正需要判据的是
「Pillow 侧已经有像素判据、canvas 侧一条都没有」的 kind：Image / ListTile / Dialog(mask) / TextField。

本脚本只读数、不下判定。阈值必须从这些读数里长出来，不能拍。
"""
import json
import os
import random
import shutil
import subprocess
import sys

ROOT = r"D:\forMoonbit365\LumenUI"
PROBE = os.path.join(ROOT, ".csiv", "_kind_probe.html")
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"

JS = r"""
function kindStats(cv, boxes) {
  const ctx = cv.getContext('2d');
  const W = cv.width, H = cv.height;
  const d = ctx.getImageData(0, 0, W, H).data;
  const at = (x, y) => { const i = (y * W + x) * 4; return [d[i], d[i + 1], d[i + 2]]; };
  const isInk = (p) => !(p[0] > 244 && p[1] > 244 && p[2] > 244);
  const maxX = Math.max.apply(null, boxes.map((b) => b.x + b.w));
  const sc = W / Math.max(1, maxX);

  const areaInk = (x0, y0, x1, y1) => {
    x0 = Math.max(0, Math.round(x0)); y0 = Math.max(0, Math.round(y0));
    x1 = Math.min(W, Math.round(x1)); y1 = Math.min(H, Math.round(y1));
    let n = 0, k = 0;
    for (let y = y0; y < y1; y++) for (let x = x0; x < x1; x++) { n++; if (isInk(at(x, y))) k++; }
    return n ? k / n : 0;
  };
  const avg = (x0, y0, x1, y1) => {
    x0 = Math.max(0, Math.round(x0)); y0 = Math.max(0, Math.round(y0));
    x1 = Math.min(W, Math.round(x1)); y1 = Math.min(H, Math.round(y1));
    let n = 0, r = 0, g = 0, b = 0;
    for (let y = y0; y < y1; y++) for (let x = x0; x < x1; x++) {
      const p = at(x, y); n++; r += p[0]; g += p[1]; b += p[2];
    }
    return n ? [Math.round(r / n), Math.round(g / n), Math.round(b / n)] : [0, 0, 0];
  };

  const want = boxes.filter((b) => ['Image', 'ListTile', 'Dialog', 'TextField', 'Divider', 'ScrollView'].indexOf(b.kind) >= 0);
  const per = want.map((b) => {
    const x0 = b.x * sc, y0 = b.y * sc, x1 = (b.x + b.w) * sc, y1 = (b.y + b.h) * sc;
    const out = {
      id: b.id, kind: b.kind, w: b.w, h: b.h, radius: b.radius, fit: b.fit,
      sub: b.sub, tr: b.tr, sec: !!b.sec,
      ink: +areaInk(x0, y0, x1, y1).toFixed(3),
      avg: avg(x0, y0, x1, y1),
    };
    if (b.kind === 'Image') {
      const k = 5 * sc;                                   // 角格 5 逻辑像素见方
      out.tl = +areaInk(x0 + 1, y0 + 1, x0 + 1 + k, y0 + 1 + k).toFixed(3);
      out.tr = +areaInk(x1 - 1 - k, y0 + 1, x1 - 1, y0 + 1 + k).toFixed(3);
      out.bl = +areaInk(x0 + 1, y1 - 1 - k, x0 + 1 + k, y1 - 1).toFixed(3);
      out.br = +areaInk(x1 - 1 - k, y1 - 1 - k, x1 - 1, y1 - 1).toFixed(3);
      const cx = (x0 + x1) / 2, cy = (y0 + y1) / 2, k2 = 6 * sc;
      out.center = +areaInk(cx - k2 / 2, cy - k2 / 2, cx + k2 / 2, cy + k2 / 2).toFixed(3);
      out.centerAvg = avg(cx - k2 / 2, cy - k2 / 2, cx + k2 / 2, cy + k2 / 2);
    }
    if (b.kind === 'ListTile') {
      const ym = (y0 + y1) / 2;
      out.row1 = +areaInk(x0 + 8 * sc, y0 + 4 * sc, x1 - 4 * sc, ym).toFixed(3);
      out.row2 = +areaInk(x0 + 8 * sc, ym, x1 - 4 * sc, y1 - 4 * sc).toFixed(3);
      out.trArea = +areaInk(x1 - b.w * 0.28 * sc, y0 + 4 * sc, x1 - 2 * sc, y1 - 4 * sc).toFixed(3);
    }
    if (b.kind === 'Dialog') {
      out.innerAvg = avg(x0 + 8 * sc, y0 + 8 * sc, x1 - 8 * sc, y1 - 8 * sc);
      out.aboveAvg = avg(0, 0, W, Math.max(1, y0 - 2));
      out.aboveInk = +areaInk(0, 0, W, Math.max(1, y0 - 2)).toFixed(3);
      out.belowInk = +areaInk(0, y1 + 2, W, H).toFixed(3);
    }
    return out;
  });
  return { W: W, H: H, n: boxes.length, per: per };
}
"""

HTML = """<!DOCTYPE html><html><head><meta charset="utf-8"><style>
body{margin:0;background:#fff}#grid{display:flex;flex-wrap:wrap;gap:8px}
canvas{outline:1px solid #eee}</style></head><body>
<div id="grid"></div><div id="none_stats"></div><pre id="px">PENDING</pre>
<script src="../assets/render/lumen_api.js"></script>
<script src="../assets/render/lumen_canvas.js"></script>
<script>
%s
(function(){
  const corpus = JSON.parse(window.lumen_corpus());
  const screens = corpus.map((c) => ({
    tag: c.name, screen: 'KIND ' + c.name,
    boxes: JSON.parse(window.lumen_render(c.source)).boxes,
  }));
  window.LumenCanvas.mount(screens, 'grid', 'none_stats');
  const cvs = document.querySelectorAll('#grid canvas');
  const out = { ok: true, screens: {} };
  for (let i = 0; i < screens.length; i++) {
    try { out.screens[screens[i].tag] = kindStats(cvs[i], screens[i].boxes); }
    catch (e) { out.ok = false; out.why = 'kindStats 失败 @' + screens[i].tag + '：' + e; break; }
  }
  document.getElementById('px').textContent = JSON.stringify(out);
})();
</script></body></html>
""" % JS


def main():
    os.makedirs(os.path.dirname(PROBE), exist_ok=True)
    with open(PROBE, "w", encoding="utf-8", newline="\n") as f:
        f.write(HTML)
    prof = os.path.join(os.environ.get("TEMP", "."), "kind_%d" % random.randint(1, 10 ** 7))
    url = "file:///" + PROBE.replace("\\", "/")
    try:
        r = subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars",
                            "--force-device-scale-factor=1", "--window-size=1400,900",
                            "--virtual-time-budget=20000", "--user-data-dir=" + prof,
                            "--dump-dom", url],
                           capture_output=True, text=True, encoding="utf-8", errors="replace",
                           timeout=40)
    finally:
        shutil.rmtree(prof, ignore_errors=True)
    dom = r.stdout or ""
    i = dom.find('<pre id="px">')
    if i < 0:
        print("NO #px  rc=%d" % r.returncode)
        return 3
    j = dom.find("</pre>", i)
    body = dom[i + len('<pre id="px">'):j].strip()
    if body in ("PENDING", ""):
        print("PENDING（页面没跑完）")
        return 3
    obj = json.loads(body)
    json.dump(obj, open(os.path.join(ROOT, ".csiv", "exp_kind.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    if not obj.get("ok"):
        print("FAIL", obj.get("why"))
        return 3
    for tag, s in obj["screens"].items():
        print("== %s  (%dx%d, %d 盒)" % (tag, s["W"], s["H"], s["n"]))
        for p in s["per"]:
            extra = ""
            if p["kind"] == "Image":
                extra = " tl=%s tr=%s bl=%s br=%s center=%s centerAvg=%s" % (
                    p["tl"], p["tr"], p["bl"], p["br"], p["center"], p["centerAvg"])
            elif p["kind"] == "ListTile":
                extra = " row1=%s row2=%s trArea=%s sub=%r tr=%r" % (
                    p["row1"], p["row2"], p["trArea"], p["sub"], p["tr"])
            elif p["kind"] == "Dialog":
                extra = " inner=%s above=%s aboveInk=%s belowInk=%s" % (
                    p["innerAvg"], p["aboveAvg"], p["aboveInk"], p["belowInk"])
            print("   %-10s %-10s r=%-3s fit=%-5s ink=%-5s avg=%s%s"
                  % (p["id"], p["kind"], p["radius"], p["fit"], p["ink"], p["avg"], extra))
    return 0


if __name__ == "__main__":
    sys.exit(main())
