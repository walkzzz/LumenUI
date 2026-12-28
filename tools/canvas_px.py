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
  // M2-AZ：后置层（overlayTabs）两色的窄容差判定。fillRect 落在整数设备像素上，无抗锯齿，
  // 所以 ±8 足够容下取整误差、又不会把抗锯齿的文字/边框混进来。
  const isPrim8 = (p) => Math.abs(p[0] - 37) <= 8 && Math.abs(p[1] - 99) <= 8 && Math.abs(p[2] - 235) <= 8;
  const isMuted8 = (p) => Math.abs(p[0] - 229) <= 8 && Math.abs(p[1] - 231) <= 8 && Math.abs(p[2] - 235) <= 8;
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
  // M2-AZ（收 D79）：Tabs 后置层（overlayTabs）的真像素读数——
  // 1) 指示条：底部 2 逻辑像素带里 PRIMARY 像素的数量、横向范围、压在选中的那段上多少/段外多少；
  // 2) 分隔线：每个段边界 (k.x, bar.y+8..bar.y+bar.h-4) 的 1 逻辑像素竖带里 MUTED 覆盖率，
  //    以及顶部 0..8 带里有没有漏出去的 MUTED（线不该从盒顶就开始）。
  let overlay = null;
  if (bar && segs.length > 0) {
    const sel = segs.filter((s) => s.sel)[0] || null;
    const py0 = Math.max(0, Math.round((bar.y + bar.h - 2) * sc));
    const py1 = Math.min(H, Math.round((bar.y + bar.h) * sc));
    const bx0 = Math.max(0, Math.round(bar.x * sc));
    const bx1 = Math.min(W, Math.round((bar.x + bar.w) * sc));
    let indN = 0, underSel = 0, underOther = 0, ix0 = 1e9, ix1 = -1, iy0 = 1e9, iy1 = -1;
    for (let y = py0; y < py1; y++) {
      for (let x = bx0; x < bx1; x++) {
        if (!isPrim8(at(x, y))) continue;
        indN++;
        if (sel && x >= Math.round(sel.x * sc) && x < Math.round((sel.x + sel.w) * sc)) underSel++;
        else underOther++;
        if (x < ix0) ix0 = x;
        if (x > ix1) ix1 = x;
        if (y < iy0) iy0 = y;
        if (y > iy1) iy1 = y;
      }
    }
    let bandMuted = 0;
    for (let y = py0; y < py1; y++) for (let x = bx0; x < bx1; x++) if (isMuted8(at(x, y))) bandMuted++;
    const divs = [];
    const dy0 = Math.max(0, Math.round((bar.y + 8) * sc));
    const dy1 = Math.min(H, Math.round((bar.y + bar.h - 4) * sc));
    const ay0 = Math.max(0, Math.round(bar.y * sc));
    const ay1 = Math.max(0, Math.round((bar.y + 8) * sc));
    for (let i = 1; i < segs.length; i++) {
      const k = segs[i];
      const dx0 = Math.round(k.x * sc), dx1 = Math.round((k.x + 1) * sc);
      let n = 0, tot = 0, above = 0;
      for (let y = dy0; y < dy1; y++) for (let x = dx0; x < dx1; x++) { tot++; if (isMuted8(at(x, y))) n++; }
      for (let y = ay0; y < ay1; y++) for (let x = dx0; x < dx1; x++) if (isMuted8(at(x, y))) above++;
      divs.push({ id: k.id, x: k.x, w: k.w, skipped: k.w < 4, n: n, tot: tot,
                  frac: tot ? +(n / tot).toFixed(3) : 0, above: above });
    }
    const selPxW = sel ? Math.round((sel.x + sel.w) * sc) - Math.round(sel.x * sc) : 0;
    overlay = {
      barId: bar.id, barX: bar.x, barY: bar.y, barW: bar.w, barH: bar.h,
      selId: sel ? sel.id : null, selX: sel ? sel.x : null, selW: sel ? sel.w : null,
      indN: indN, underSel: underSel, underOther: underOther,
      expect: selPxW * (py1 - py0), bandMuted: bandMuted,
      x0: ix1 < 0 ? null : +(ix0 / sc).toFixed(2),
      x1: ix1 < 0 ? null : +((ix1 + 1) / sc).toFixed(2),
      y0: iy1 < 0 ? null : +(iy0 / sc).toFixed(2),
      y1: iy1 < 0 ? null : +((iy1 + 1) / sc).toFixed(2),
      divs: divs,
    };
  }
  return { W: W, H: H, per: per, overlay: overlay };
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
  if (t9) {
    const r9 = JSON.parse(window.lumen_render(t9.source));
    screens.push({ tag: 't09', screen: 'MAD t09', boxes: r9.boxes });
    // M2-AZ：t09 的 active=0（第一段选中，sel=tab_a），「指示条永远画第一段」在这屏上不可分辨。
    // 用真交互点第二段（tab_b）拿 sel=tab_b 的盒表：真实屏、真实 dispatch，不造第 13 屏语料。
    const b2 = r9.boxes.filter((b) => b.id === 'tab_b')[0];
    if (b2 && typeof window.lumen_dispatch === 'function') {
      const dr = JSON.parse(window.lumen_dispatch(t9.source, r9.state || '',
        b2.x + Math.round(b2.w / 2), b2.y + Math.round(b2.h / 2)));
      screens.push({ tag: 't09b', screen: 'MAD t09b', boxes: dr.boxes });
    }
  }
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
    # M2-AZ：t09b 是「点第二段后」的盒表；缺了它，指示条跟随 sel 就不可判（不是静默跳过）。
    if "t09" in obj["screens"] and "t09b" not in obj["screens"]:
        return {"ok": False, "why": "缺屏：t09b（点 tab_b 后没拿到盒表：dispatch 未选中或探针没跑完）",
                "screens": obj["screens"]}
    return obj


if __name__ == "__main__":
    res = collect()
    print(json.dumps({k: (v if k != "screens" else
                          {t: {"W": s["W"], "n": len(s["per"]),
                               "per": [{"id": p["id"], "w": p["w"], "sel": p["sel"],
                                        "mid": p["midBlue"], "glyph": p["glyphN"],
                                        "prim": p["primN"], "selN": p["selN"],
                                        "nw": p["nonwhite"]} for p in s["per"][:3]],
                               "overlay": s.get("overlay")}
                           for t, s in v.items()}) for k, v in res.items()},
                     ensure_ascii=False, indent=1))
