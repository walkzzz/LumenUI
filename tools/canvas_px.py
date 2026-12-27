# -*- coding: utf-8 -*-
"""canvas 侧的真像素采集（M2-AD）。

为什么需要它：Pillow 侧 P1–P83 是像素级判据，canvas 侧只有 P82（判定表 + 字宽）。
M2-AC 的变异 MAC-8（`edge` 恒 true）在那种判据下必然 SURVIVED —— 判定没变、页面不报错，
画面已经错了（D87）。这条工具把「画在 canvas 上的真像素」变成可判的量。

三个口径决定（规格卡 §2）：
1. 像素用 `getImageData` 取，**不用截图**：同一块绘制缓冲，坐标就是绘制坐标，
   没有 DPR / hinting / 写盘时序三重不确定。
2. **一次 chrome 抓九屏**：每档启一次 chrome 约 1–2 s，九次就 15 s；九屏放一页只启一次。
3. 统计与 Pillow 侧 `glyph_box`/`mid_blue`/`primary_in`/`sel_in`/`nonwhite_ratio` **同构**，
   容差只给主色与选中色（抗锯齿会产生中间色），蓝/非白两式完全一致。

失败必须显式：找不到 chrome、`#px` 是 PENDING、JSON 解析不了，都返回 `ok=false` + 原因。
判据会把 `ok=false` 读成「不可测」（退 3、点名），不许被读成「没有像素问题」。
"""
import json
import os
import random
import shutil
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROBE = os.path.join(ROOT, ".csiv", "_mad_probe.html")

CHROME_CANDIDATES = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    shutil.which("chrome") or "",
    shutil.which("google-chrome") or "",
    shutil.which("chromium") or "",
]

# 八档 + 真语料。tag 与 check_paint 的 narrow_paint tag 一一对应（P88 靠它对表）。
CASES = [
    ("w360n3", 360, 3), ("w360n8", 360, 8), ("w360n16", 360, 16), ("w360n32", 360, 32),
    ("w96n3", 96, 3), ("w96n8", 96, 8), ("w96n16", 96, 16), ("w96n32", 96, 32),
]

JS = r"""
function statsFor(cv, boxes) {
  const ctx = cv.getContext('2d');
  const W = cv.width, H = cv.height;
  const d = ctx.getImageData(0, 0, W, H).data;
  const at = (x, y) => { const i = (y * W + x) * 4; return [d[i], d[i + 1], d[i + 2]]; };
  const isBlue = (p) => (p[2] - p[0]) > 80;                      // 与 Pillow band_text 同式
  const isInk = (p) => !(p[0] > 244 && p[1] > 244 && p[2] > 244);
  const isPrim = (p) => Math.abs(p[0] - 37) < 40 && Math.abs(p[1] - 99) < 40 && Math.abs(p[2] - 235) < 40;
  const isSel = (p) => Math.abs(p[0] - 79) < 40 && Math.abs(p[1] - 70) < 40 && Math.abs(p[2] - 229) < 40;
  const maxX = Math.max.apply(null, boxes.map((b) => b.x + b.w));
  const sc = W / Math.max(1, maxX);                              // S = 2（lumen_canvas 顶部常量），但不写死
  const bar = boxes.find((b) => b.kind === 'Tabs');
  const segs = bar ? boxes.filter((b) => b.parent === bar.id) : [];
  const per = segs.map((b) => {
    const x0 = Math.round(b.x * sc), x1 = Math.round((b.x + b.w) * sc);
    const y0 = Math.round(b.y * sc), y1 = Math.round((b.y + b.h) * sc);
    let sn = 0, ink = 0, prim = 0, sel = 0, glyph = 0, mid = 0;
    const xs = [];
    for (let y = y0; y < y1; y++) {
      for (let x = x0; x < x1; x++) {
        const p = at(x, y); sn++;
        if (isInk(p)) ink++;
        if (isPrim(p)) prim++;
        if (isSel(p)) sel++;
        // 字形区（与 Pillow glyph_box 同式）：去掉左右 3px、上下 8px
        if (x >= (b.x + 3) * sc && x < (b.x + b.w - 3) * sc
            && y >= (b.y + 8) * sc && y < (b.y + b.h - 8) * sc && isBlue(p)) {
          glyph++; xs.push(x);
        }
        // 中部 40% 列（与 Pillow mid_blue 同式）
        if (x >= (b.x + b.w * 0.3) * sc && x < (b.x + b.w * 0.7) * sc
            && y >= (b.y + 4) * sc && y < (b.y + b.h - 4) * sc && isBlue(p)) mid++;
      }
    }
    const span = xs.length ? (Math.max.apply(null, xs) - Math.min.apply(null, xs) + 1) / sc : 0;
    return {
      id: b.id, w: b.w, sel: !!b.sel,
      glyphN: glyph, glyphSpan: +span.toFixed(1), midBlue: mid,
      primN: prim, selN: sel, nonwhite: +(ink / Math.max(1, sn)).toFixed(3),
    };
  });
  return { W: W, H: H, per: per };
}
"""


def _chrome():
    """找浏览器。`LUMEN_CHROME` 优先（M2-AE）：

    - `none` / `off` / `0`：**强制判为不可测**。没有这条注入，「不可测」那个分支
      在这台机器上永远走不到，它就是一段没跑过的代码——而它恰好是唯一能防住
      「工具坏了却显示全绿」的东西（D89）。
    - 其它非空值：当作可执行文件路径（CI 上 chrome 常不在 Program Files）。
    - 不设 / 空：按内置候选列表找（原行为）。
    """
    env = (os.environ.get("LUMEN_CHROME") or "").strip()
    if env.lower() in ("none", "off", "0"):
        return None
    if env:
        return env if os.path.exists(env) else None
    for p in CHROME_CANDIDATES:
        if p and os.path.exists(p):
            return p
    return None


def _build_html():
    cases = json.dumps([[t, w, n] for t, w, n in CASES], ensure_ascii=False)
    return """<!DOCTYPE html><html><head><meta charset="utf-8"><style>
body{margin:0;background:#fff;font:12px system-ui}#grid{display:flex;flex-wrap:wrap;gap:8px}
canvas{background:#fff;outline:1px solid #eee}</style></head><body>
<div id="grid"></div><div id="stats"></div><pre id="px">PENDING</pre>
<script src="../assets/render/lumen_api.js"></script>
<script src="../assets/render/lumen_canvas.js"></script>
<script>
%s
(function () {
  const CASES = %s;
  const mk = (width, n) => ['Column { id: "root", padding: 0, spacing: 0, width: ' + width + ' }',
    'Tabs { id: "bar", parent_id: "root", active: 0 }']
    .concat(Array.from({ length: n }, (_, i) =>
      'Button { id: "s' + i + '", parent_id: "bar", label: "段' + (i + 1) + '", variant: Ghost }'))
    .join('\\n');
  const screens = CASES.map(([tag, w, n]) => {
    const r = JSON.parse(window.lumen_render(mk(w, n)));
    return { tag: tag, screen: 'MAD ' + tag, boxes: r.boxes };
  });
  const corpus = JSON.parse(window.lumen_corpus());
  const t9 = corpus.find((c) => c.name === '09_tabs');
  if (t9) screens.push({ tag: 't09', screen: 'MAD t09', boxes: JSON.parse(window.lumen_render(t9.source)).boxes });
  window.LumenCanvas.mount(screens, 'grid', 'stats');
  const cvs = document.querySelectorAll('#grid canvas');
  const out = { ok: true, screens: {} };
  for (let i = 0; i < screens.length; i++) {
    const cv = cvs[i];
    if (!cv) { out.ok = false; out.why = 'canvas 数量不足：' + cvs.length + '/' + screens.length; break; }
    try {
      out.screens[screens[i].tag] = statsFor(cv, screens[i].boxes);
    } catch (e) {
      out.ok = false; out.why = 'statsFor 失败 @' + screens[i].tag + '：' + e;
      break;
    }
  }
  document.getElementById('px').textContent = JSON.stringify(out);
})();
</script></body></html>
""" % (JS, cases)


def collect(timeout_ms=25000):
    """返回 {ok, screens:{tag:{W,H,per:[…]}}, why}。任何一步失败都显式 ok=false。"""
    chrome = _chrome()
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

    prof = os.path.join(os.environ.get("TEMP", "."), "mad_%d" % random.randint(1, 10 ** 7))
    url = "file:///" + PROBE.replace("\\", "/")
    try:
        r = subprocess.run([chrome, "--headless=new", "--disable-gpu", "--hide-scrollbars",
                            "--force-device-scale-factor=1", "--window-size=1400,900",
                            "--virtual-time-budget=20000", "--user-data-dir=" + prof,
                            "--dump-dom", url],
                           capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=timeout_ms / 1000.0)
    except subprocess.TimeoutExpired:
        return {"ok": False, "why": f"chrome 超时（{timeout_ms} ms）", "screens": {}}
    finally:
        shutil.rmtree(prof, ignore_errors=True)

    dom = r.stdout or ""
    i = dom.find('<pre id="px">')
    if i < 0:
        return {"ok": False, "why": "dump-dom 里没有 #px（chrome rc=%d）" % r.returncode,
                "screens": {}}
    j = dom.find("</pre>", i)
    body = dom[i + len('<pre id="px">'):j].strip()
    if body == "PENDING" or not body:
        return {"ok": False, "why": "探针页没跑完（#px 仍是 PENDING）", "screens": {}}
    try:
        obj = json.loads(body)
    except Exception as e:
        return {"ok": False, "why": "统计 JSON 解析失败：" + repr(e), "screens": {}}
    obj.setdefault("screens", {})
    miss = [t for t, _, _ in CASES if t not in obj["screens"]]
    if miss:
        return {"ok": False, "why": "缺屏：" + ",".join(miss), "screens": obj["screens"]}
    return obj


if __name__ == "__main__":
    res = collect()
    print(json.dumps({k: (v if k != "screens" else
                          {t: {"W": s["W"], "n": len(s["per"]),
                               "per": [{"id": p["id"], "w": p["w"], "sel": p["sel"],
                                        "mid": p["midBlue"], "glyph": p["glyphN"],
                                        "prim": p["primN"], "selN": p["selN"],
                                        "nw": p["nonwhite"]} for p in s["per"][:3]]}
                           for t, s in v.items()}) for k, v in res.items()},
                     ensure_ascii=False, indent=1))
