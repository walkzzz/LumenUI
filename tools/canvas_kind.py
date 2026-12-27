# -*- coding: utf-8 -*-
"""canvas 侧「逐 kind」真像素采集（M2-AG，收 D90）。

D90 的形状（`audit_kind.py` 实测）：11 屏真语料只覆盖 13 个 kind，其中
Image 5 / ListTile 18 / Divider 5 / Dialog+mask 1 在 Pillow 侧都有像素判据，
而 canvas 侧**一条都没有**——`canvas_px.py` 只采 Tabs 段。

与 `canvas_px.py` 的分工：
- `canvas_px`：构造 8 档窄段 + 09_tabs，专供 P84–P89（Tabs 的兄弟判据）。
- 本文件：**真语料 11 屏原样画一遍**，按 kind 取局部读数，供 P90–P97。

一个关键前置（本段测出来的）：**采样区必须真的属于这个盒**。
`clip` 之外没有像素；`vis=false` 的盒在视口外，直接按盒矩形取样会读到邻居或页面背景
（f5/f6 的 `row2` 就是这么读出 0.019/0.037 的假数）。所以每个盒都返回 `cov`
（有效采样面积 / 盒面积），判据只认 `cov >= 0.9` 的样本——这与 D16「命中矩形要按 clip 求交」
是同一个道理，只是这次落在**观测侧**。

失败显式：找不到 chrome / `#px` 是 PENDING / JSON 解析不了 / 缺屏，都 `ok=false` + 原因，
`unmeasurable=true` 表示「这一次没能观测」（沿用 M2-AE 的三态口径）。
"""
import json
import os
import random
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import canvas_px  # noqa: E402  只借它的 _chrome()（LUMEN_CHROME 注入口径必须与 P84–P89 一致）

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROBE = os.path.join(ROOT, ".csiv", "_kind_probe.html")

# 要采的 kind。Column/Row/Stack/Text 没有「可判的图形量」（它们的差异由盒表与文字判据承担），
# TextField 的掩码点/值由 Pillow 侧 13a–13c 与 check_api 承担，都不在本批。
KINDS = ["Image", "ListTile", "Divider", "Dialog", "ScrollView"]

JS = r"""
function clipRectOf(b, byId) {
  let r = { x0: 0, y0: 0, x1: 1e9, y1: 1e9 };
  let cid = b.clip;
  const seen = {};
  while (cid && byId[cid] && !seen[cid]) {
    seen[cid] = 1;
    const c = byId[cid];
    r.x0 = Math.max(r.x0, c.x); r.y0 = Math.max(r.y0, c.y);
    r.x1 = Math.min(r.x1, c.x + c.w); r.y1 = Math.min(r.y1, c.y + c.h);
    cid = c.clip;
  }
  return r;
}

function kindStats(cv, boxes) {
  const ctx = cv.getContext('2d');
  const W = cv.width, H = cv.height;
  const d = ctx.getImageData(0, 0, W, H).data;
  const at = (x, y) => { const i = (y * W + x) * 4; return [d[i], d[i + 1], d[i + 2]]; };
  const isInk = (p) => !(p[0] > 244 && p[1] > 244 && p[2] > 244);
  const maxX = Math.max.apply(null, boxes.map((b) => b.x + b.w));
  const sc = W / Math.max(1, maxX);
  const byId = {};
  boxes.forEach((b) => { byId[b.id] = b; });

  // 盒的有效采样区：盒矩形 ∩ 祖先裁剪 ∩ 画布
  const rectOf = (b) => {
    const cr = clipRectOf(b, byId);
    const x0 = Math.max(b.x, cr.x0), y0 = Math.max(b.y, cr.y0);
    const x1 = Math.min(b.x + b.w, cr.x1), y1 = Math.min(b.y + b.h, cr.y1);
    return { x0, y0, x1, y1 };
  };
  const cover = (b) => {
    const r = rectOf(b);
    const bw = Math.max(1, (r.x1 - r.x0) * (r.y1 - r.y0));
    return +(bw / Math.max(1, b.w * b.h)).toFixed(3);
  };
  // 在「有效区 ∩ 传入子区」上统计非白占比；同时返有效像素数
  const inkIn = (b, sx0, sy0, sx1, sy1) => {
    const r = rectOf(b);
    let ax0 = Math.max(r.x0, sx0), ay0 = Math.max(r.y0, sy0);
    let ax1 = Math.min(r.x1, sx1), ay1 = Math.min(r.y1, sy1);
    let px0 = Math.max(0, Math.round(ax0 * sc)), py0 = Math.max(0, Math.round(ay0 * sc));
    let px1 = Math.min(W, Math.round(ax1 * sc)), py1 = Math.min(H, Math.round(ay1 * sc));
    if (px1 <= px0 || py1 <= py0) return { r: null, n: 0 };
    let n = 0, k = 0;
    for (let y = py0; y < py1; y++) for (let x = px0; x < px1; x++) { n++; if (isInk(at(x, y))) k++; }
    return { r: n ? +(k / n).toFixed(3) : null, n: n };
  };
  const avgIn = (sx0, sy0, sx1, sy1) => {
    const px0 = Math.max(0, Math.round(sx0 * sc)), py0 = Math.max(0, Math.round(sy0 * sc));
    const px1 = Math.min(W, Math.round(sx1 * sc)), py1 = Math.min(H, Math.round(sy1 * sc));
    if (px1 <= px0 || py1 <= py0) return null;
    let n = 0, r = 0, g = 0, b2 = 0;
    for (let y = py0; y < py1; y++) for (let x = px0; x < px1; x++) {
      const p = at(x, y); n++; r += p[0]; g += p[1]; b2 += p[2];
    }
    return n ? [Math.round(r / n), Math.round(g / n), Math.round(b2 / n)] : null;
  };

  const per = [];
  boxes.forEach((b) => {
    if (KINDS.indexOf(b.kind) < 0) return;
    const r = rectOf(b);
    const o = {
      id: b.id, kind: b.kind, w: b.w, h: b.h, vis: !!b.vis, clip: b.clip || '',
      radius: b.radius, fit: b.fit, sub: b.sub, tr: b.tr, sec: !!b.sec,
      cov: cover(b),
      ink: inkIn(b, r.x0, r.y0, r.x1, r.y1).r,
    };
    if (b.kind === 'Image') {
      const k = 5;                                  // 角格 5 逻辑像素见方
      const c = (x, y) => inkIn(b, x, y, x + k, y + k).r;
      o.tl = c(r.x0, r.y0); o.tr = c(r.x1 - k, r.y0);
      o.bl = c(r.x0, r.y1 - k); o.br = c(r.x1 - k, r.y1 - k);
      const cx = (r.x0 + r.x1) / 2, cy = (r.y0 + r.y1) / 2, k2 = 6;
      o.center = inkIn(b, cx - k2 / 2, cy - k2 / 2, cx + k2 / 2, cy + k2 / 2).r;
      o.centerAvg = avgIn(cx - k2 / 2, cy - k2 / 2, cx + k2 / 2, cy + k2 / 2);
    }
    if (b.kind === 'ListTile') {
      const ym = (r.y0 + r.y1) / 2;
      o.row1 = inkIn(b, r.x0 + 8, r.y0 + 4, r.x1 - 4, ym).r;
      o.row2 = inkIn(b, r.x0 + 8, ym, r.x1 - 4, r.y1 - 4).r;
      o.trArea = inkIn(b, r.x1 - b.w * 0.28, r.y0 + 4, r.x1 - 2, r.y1 - 4).r;
    }
    if (b.kind === 'Dialog') {
      o.innerAvg = avgIn(r.x0 + 8, r.y0 + 8, r.x1 - 8, r.y1 - 8);
      o.outerAvg = avgIn(0, 0, W / sc, Math.max(1, r.y0 - 2));
    }
    per.push(o);
  });

  const whole = inkIn({ x: 0, y: 0, w: W / sc, h: H / sc, clip: '' }, 0, 0, W / sc, H / sc);
  return { W: W, H: H, sc: sc, n: boxes.length, screenInk: whole.r,
           screenAvg: avgIn(0, 0, W / sc, H / sc), per: per };
}
"""

HTML = """<!DOCTYPE html><html><head><meta charset="utf-8"><style>
body{margin:0;background:#fff}#grid{display:flex;flex-wrap:wrap;gap:8px}
canvas{outline:1px solid #eee}</style></head><body>
<div id="grid"></div><div id="kind_stats"></div><pre id="px">PENDING</pre>
<script src="../assets/render/lumen_api.js"></script>
<script src="../assets/render/lumen_canvas.js"></script>
<script>
const KINDS = %s;
%s
(function () {
  const corpus = JSON.parse(window.lumen_corpus());
  const screens = corpus.map((c) => ({
    tag: c.name, screen: 'KIND ' + c.name,
    boxes: JSON.parse(window.lumen_render(c.source)).boxes,
  }));
  window.LumenCanvas.mount(screens, 'grid', 'kind_stats');
  const cvs = document.querySelectorAll('#grid canvas');
  const out = { ok: true, screens: {} };
  for (let i = 0; i < screens.length; i++) {
    const cv = cvs[i];
    if (!cv) { out.ok = false; out.why = 'canvas 数量不足：' + cvs.length + '/' + screens.length; break; }
    try { out.screens[screens[i].tag] = kindStats(cv, screens[i].boxes); }
    catch (e) { out.ok = false; out.why = 'kindStats 失败 @' + screens[i].tag + '：' + e; break; }
  }
  document.getElementById('px').textContent = JSON.stringify(out);
})();
</script></body></html>
"""


def _build_html():
    return HTML % (json.dumps(KINDS, ensure_ascii=False), JS)


def collect(timeout_ms=30000):
    """返回 {ok, screens:{name:{W,H,sc,screenInk,screenAvg,per:[…]}}, why, unmeasurable}。"""
    chrome = canvas_px._chrome()
    if not chrome:
        env = (os.environ.get("LUMEN_CHROME") or "").strip()
        why = "chrome-missing：找不到 Chrome/Chromium"
        if env:
            why += "（LUMEN_CHROME=%s）" % env
        return {"ok": False, "why": why, "screens": {}, "unmeasurable": True}
    try:
        os.makedirs(os.path.dirname(PROBE), exist_ok=True)
        with open(PROBE, "w", encoding="utf-8", newline="\n") as f:
            f.write(_build_html())
    except Exception as e:
        return {"ok": False, "why": "探针页写不出来：" + repr(e), "screens": {}}

    prof = os.path.join(os.environ.get("TEMP", "."), "kind_%d" % random.randint(1, 10 ** 7))
    url = "file:///" + PROBE.replace("\\", "/")
    try:
        r = subprocess.run([chrome, "--headless=new", "--disable-gpu", "--hide-scrollbars",
                            "--force-device-scale-factor=1", "--window-size=1400,900",
                            "--virtual-time-budget=20000", "--user-data-dir=" + prof,
                            "--dump-dom", url],
                           capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=timeout_ms / 1000.0)
    except subprocess.TimeoutExpired:
        return {"ok": False, "why": "chrome 超时（%d ms）" % timeout_ms, "screens": {}}
    finally:
        shutil.rmtree(prof, ignore_errors=True)

    dom = r.stdout or ""
    i = dom.find('<pre id="px">')
    if i < 0:
        return {"ok": False, "why": "dump-dom 里没有 #px（chrome rc=%d）" % r.returncode,
                "screens": {}}
    j = dom.find("</pre>", i)
    body = dom[i + len('<pre id="px">'):j].strip()
    if body in ("PENDING", ""):
        return {"ok": False, "why": "探针页没跑完（#px 仍是 PENDING）", "screens": {}}
    try:
        obj = json.loads(body)
    except Exception as e:
        return {"ok": False, "why": "统计 JSON 解析失败：" + repr(e), "screens": {}}
    obj.setdefault("screens", {})
    if len(obj["screens"]) < 11:
        return {"ok": False, "why": "缺屏：只拿到 %d/11" % len(obj["screens"]),
                "screens": obj["screens"]}
    return obj


if __name__ == "__main__":
    res = collect()
    if not res.get("ok"):
        print("FAIL", res.get("why"))
        sys.exit(3)
    for tag, s in res["screens"].items():
        print("== %s  %dx%d  sc=%s  整屏ink=%s 整屏avg=%s"
              % (tag, s["W"], s["H"], s["sc"], s["screenInk"], s["screenAvg"]))
        for p in s["per"]:
            print("   %-10s %-10s cov=%-5s ink=%-5s %s"
                  % (p["id"], p["kind"], p["cov"], p["ink"],
                     {k: v for k, v in p.items()
                      if k in ("radius", "fit", "tl", "tr", "bl", "br", "center",
                               "row1", "row2", "trArea", "innerAvg", "outerAvg", "tr", "sub")}))
