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
import re
import shutil
import subprocess
import sys
from html import unescape as html_unescape

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROBE = os.path.join(ROOT, ".csiv", "_mad_probe.html")

CHROME_CANDIDATES = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    shutil.which("chrome") or "",
    shutil.which("google-chrome") or "",
    shutil.which("chromium") or "",
]

# M2-BH：Podman 容器里的 Obscura（官方镜像，自带渲染引擎；可用 LUMEN_OBSCURA_IMAGE 覆盖）。
# 固定 digest（0.3.0 实测构建，见 docs/问题-M2-BH-Obscura兼容性.md）：别跟 latest 滚动标签。
DEFAULT_OBSCURA_IMAGE = "docker.io/h4ckf0r0day/obscura@sha256:0bf9859454d2895c07b89dae9ed7fc87aabe56ab3571d3c6b2ba045f2628583d"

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


_OFF = ("none", "off", "0")


def _envstr(env, key):
    return str(env.get(key) or "").strip()


def _resolve_chrome(env, exists, which):
    """Chrome 后端（M2-AE 旧口径，M2-BH 原样保留）。"""
    cenv = _envstr(env, "LUMEN_CHROME")
    if cenv.lower() in _OFF:
        return {"kind": "chrome", "exe": None, "source": "LUMEN_CHROME",
                "why": "chrome-missing：找不到 Chrome/Chromium（LUMEN_CHROME=%s）" % cenv}
    if cenv:
        if exists(cenv):
            return {"kind": "chrome", "exe": cenv, "source": "LUMEN_CHROME", "why": ""}
        return {"kind": "chrome", "exe": None, "source": "LUMEN_CHROME",
                "why": "chrome-missing：找不到 Chrome/Chromium（LUMEN_CHROME=%s）" % cenv}
    for p in CHROME_CANDIDATES:
        if p and exists(p):
            return {"kind": "chrome", "exe": p, "source": "candidate", "why": ""}
    for p in (which("chrome"), which("google-chrome"), which("chromium")):
        if p and exists(p):
            return {"kind": "chrome", "exe": p, "source": "PATH", "why": ""}
    return {"kind": "chrome", "exe": None, "source": "candidate",
            "why": "chrome-missing：找不到 Chrome/Chromium"}


def _resolve_podman(env, exists, which):
    """Podman 容器后端（M2-BH）：在容器里跑 Obscura，不在宿主机前端渲染。"""
    penv = _envstr(env, "LUMEN_PODMAN")
    if penv.lower() in _OFF:
        return {"kind": "podman", "exe": None, "source": "LUMEN_PODMAN",
                "why": "podman-missing：LUMEN_PODMAN=%s（显式指定不可用）" % penv}
    if penv:
        if exists(penv):
            exe = penv
        else:
            return {"kind": "podman", "exe": None, "source": "LUMEN_PODMAN",
                    "why": "podman-missing：LUMEN_PODMAN=%s 不存在" % penv}
    else:
        exe = which("podman") or which("podman.exe")
        if not exe or not exists(exe):
            return {"kind": "podman", "exe": None, "source": "PATH",
                    "why": "podman-missing：找不到 podman（装 Podman Desktop/CLI 或设 LUMEN_PODMAN=podman.exe；不回落 Chrome）"}
    image = _envstr(env, "LUMEN_OBSCURA_IMAGE") or DEFAULT_OBSCURA_IMAGE
    return {"kind": "podman", "exe": exe, "source": "LUMEN_PODMAN" if penv else "PATH",
            "image": image, "why": ""}


def podman_host_root(env=None, root=None, platform=None):
    """宿主机工作区在 Podman 虚拟机里的源路径（Windows 默认 D:/x → /mnt/d/x）。

    Podman Desktop/Windows 的卷是从 Podman Machine（WSL2）挂的，不是从 Windows 客户端；
    可用 LUMEN_PODMAN_SRC 显式覆盖（例如 Podman 要求 D:/... 或自定义挂载点）。
    """
    env = os.environ if env is None else env
    override = _envstr(env, "LUMEN_PODMAN_SRC")
    if override:
        return override
    root = ROOT if root is None else root
    platform = sys.platform if platform is None else platform
    if str(platform).lower().startswith("win"):
        p = str(root).replace("\\", "/")
        m = re.match(r"^([A-Za-z]):/(.*)$", p)
        if m:
            return "/mnt/%s/%s" % (m.group(1).lower(), m.group(2))
    return str(root)


def container_url(url, root=None):
    """把宿主机的 file:///D:/<ROOT>/... 映射成容器里的 file:///work/...。"""
    root = ROOT if root is None else root
    u = (url or "").replace("\\", "/")
    r = str(root).replace("\\", "/").rstrip("/")
    if u.lower().startswith("file:///") and u[8:].lower().startswith(r.lower()):
        rel = u[8 + len(r):]
        if not rel.startswith("/"):
            rel = "/" + rel
        return "file:///work" + rel
    return u


def resolve_browser(env=None, exists=None, which=None):
    """解析无头浏览器后端（M2-BH）。返回 {kind, exe, source, why[, image]}。

    默认仍是 Chrome（既有门禁一行不变）；Obscura / Podman 只能被显式选中：
    1. `LUMEN_BROWSER=none|off|0` → 强制不可测；
    2. `LUMEN_BROWSER=chrome` → 只看 Chrome（忽略 LUMEN_OBSCURA）；
    3. `LUMEN_BROWSER=obscura` → 只看 Obscura（原生 exe）；
    4. `LUMEN_BROWSER=podman` → 在 Podman 容器里跑 Obscura（镜像默认 DEFAULT_OBSCURA_IMAGE）；
    5. `LUMEN_BROWSER` 未设且 `LUMEN_OBSCURA` 非空（非 none/off/0）→ 原生 Obscura；
    6. 其余 → Chrome（旧行为：LUMEN_CHROME 或内置候选）。
    Obscura 路径：`LUMEN_OBSCURA` 优先，否则 PATH 里的 obscura / obscura.exe。
    Podman 路径：`LUMEN_PODMAN` 优先，否则 PATH 里的 podman / podman.exe。
    """
    env = os.environ if env is None else env
    exists = os.path.exists if exists is None else exists
    which = shutil.which if which is None else which
    sel = _envstr(env, "LUMEN_BROWSER").lower()
    if sel in _OFF:
        return {"kind": "none", "exe": None, "source": "LUMEN_BROWSER",
                "why": "browser-disabled：LUMEN_BROWSER=%s（强制不可测）" % sel}
    if sel not in ("", "chrome", "obscura", "podman"):
        return {"kind": "invalid", "exe": None, "source": "LUMEN_BROWSER",
                "why": "browser-invalid：LUMEN_BROWSER=%s（只认 chrome / obscura / podman / none）" % sel}
    if sel == "podman":
        return _resolve_podman(env, exists, which)
    obs = _envstr(env, "LUMEN_OBSCURA")
    want_obscura = sel == "obscura" or (sel == "" and bool(obs) and obs.lower() not in _OFF)
    if want_obscura:
        if obs and obs.lower() not in _OFF:
            if exists(obs):
                return {"kind": "obscura", "exe": obs, "source": "LUMEN_OBSCURA", "why": ""}
            return {"kind": "obscura", "exe": None, "source": "LUMEN_OBSCURA",
                    "why": "obscura-missing：LUMEN_OBSCURA=%s 不存在" % obs}
        if obs.lower() in _OFF:
            return {"kind": "obscura", "exe": None, "source": "LUMEN_OBSCURA",
                    "why": "obscura-missing：LUMEN_OBSCURA=%s（显式指定不可用）" % obs}
        p = which("obscura") or which("obscura.exe")
        if p and exists(p):
            return {"kind": "obscura", "exe": p, "source": "PATH", "why": ""}
        return {"kind": "obscura", "exe": None, "source": "PATH",
                "why": "obscura-missing：找不到 obscura（设 LUMEN_OBSCURA=obscura.exe 路径，或把安装目录加入 PATH）"}
    return _resolve_chrome(env, exists, which)


def _chrome():
    """旧接口（M2-AE）：只解析 Chrome，保留给老脚本；新代码用 resolve_browser()。"""
    return _resolve_chrome(os.environ, os.path.exists, shutil.which)["exe"]


def _podman_prefix(browser, env=None, root=None, screenshot=False, name=None, extra_opts=None):
    exe = browser.get("exe") or "podman"
    image = browser.get("image") or DEFAULT_OBSCURA_IMAGE
    src = podman_host_root(env=env, root=root)
    argv = [exe, "run", "--network=none", "--cap-drop=all",
            "--security-opt", "no-new-privileges"]
    if screenshot:
        argv += ["--name", name, "--user", "0:0"]
    else:
        argv += ["--rm", "--read-only", "--tmpfs", "/tmp:rw,size=64m"]
    if extra_opts:
        argv += list(extra_opts)
    argv += ["-v", src + ":/work:ro"]
    font_src = _envstr(env if env is not None else os.environ, "LUMEN_PODMAN_FONT_SRC")
    if font_src:
        argv += ["-v", font_src + ":/fonts:ro"]
    argv += [image]
    return argv


def podman_dom_argv(browser, url, timeout_ms=25000, root=None, env=None):
    secs = max(1, int((int(timeout_ms) + 999) // 1000))
    cu = container_url(url, root=root)
    argv = _podman_prefix(browser, env=env, root=root, screenshot=False)
    argv += ["fetch", cu, "--dump", "html", "--quiet", "--timeout", str(secs)]
    wait = _envstr(env if env is not None else os.environ, "LUMEN_OBSCURA_WAIT")
    if wait:
        argv += ["--wait", wait]
    return argv


def podman_shot_argv(browser, url, out, width=1600, height=1680, timeout_ms=60000,
                     name="lumen-shot", root=None, env=None, cpath="/lumen_shot.png"):
    secs = max(1, int((int(timeout_ms) + 999) // 1000))
    cu = container_url(url, root=root)
    extra_opts = ["--env", "OBSCURA_SHOT_W=%d" % int(width),
                  "--env", "OBSCURA_SHOT_H=%d" % int(height)]
    argv = _podman_prefix(browser, env=env, root=root, screenshot=True, name=name,
                          extra_opts=extra_opts)
    argv += ["fetch", cu, "--screenshot", cpath, "--quiet", "--timeout", str(secs)]
    return argv, {}


def dom_argv(browser, url, timeout_ms=25000, prof=None):
    """DOM 采集命令行：Chrome `--dump-dom` / 原生 Obscura / Podman 容器里的 Obscura。"""
    exe = browser.get("exe")
    if browser.get("kind") == "podman":
        return podman_dom_argv(browser, url, timeout_ms)
    if browser.get("kind") == "obscura":
        secs = max(1, int((int(timeout_ms) + 999) // 1000))
        argv = [exe, "fetch", url, "--dump", "html", "--quiet", "--timeout", str(secs)]
        wait = _envstr(os.environ, "LUMEN_OBSCURA_WAIT")
        if wait:
            argv += ["--wait", wait]
        return argv
    argv = [exe, "--headless=new", "--disable-gpu", "--hide-scrollbars",
            "--force-device-scale-factor=1", "--window-size=1400,900",
            "--virtual-time-budget=20000"]
    if prof:
        argv.append("--user-data-dir=" + prof)
    argv += ["--dump-dom", url]
    return argv


def shot_argv(browser, url, out, width=1600, height=1680, timeout_ms=60000):
    """截图命令行 + 额外环境变量。Chrome 用 --window-size/--screenshot=；
    Obscura 用 fetch --screenshot 且视口由 OBSCURA_SHOT_W/H 指定（默认 1280×720）。"""
    exe = browser.get("exe")
    if browser.get("kind") == "podman":
        name = "lumen-shot-%d" % random.randint(1, 10 ** 7)
        return podman_shot_argv(browser, url, out, width, height, timeout_ms, name=name)
    if browser.get("kind") == "obscura":
        secs = max(1, int((int(timeout_ms) + 999) // 1000))
        argv = [exe, "fetch", url, "--screenshot", out, "--quiet", "--timeout", str(secs)]
        extra = {"OBSCURA_SHOT_W": str(int(width)), "OBSCURA_SHOT_H": str(int(height))}
        return argv, extra
    argv = [exe, "--headless=new", "--disable-gpu", "--hide-scrollbars",
            "--force-device-scale-factor=1", "--window-size=%d,%d" % (int(width), int(height)),
            "--virtual-time-budget=3000", "--screenshot=" + out, url]
    return argv, {}


_PX_RE = re.compile(r'<pre[^>]*\bid\s*=\s*["\']px["\'][^>]*>(.*?)</pre>', re.S | re.I)


def extract_px(dom):
    """从浏览器导出的 HTML 里取 <pre id="px"> 并解析 JSON。返回 (obj, err)。

    Chrome --dump-dom 与 Obscura --dump html 都是 HTML 序列化：先 html.unescape 再解析（M2-AH）。
    err ∈ no-px / pending / json:<原因>；obj 为 None 时表示没拿到合法读数。
    """
    m = _PX_RE.search(dom or "")
    if not m:
        return None, "no-px"
    body = html_unescape(m.group(1)).strip()
    if not body or body == "PENDING":
        return None, "pending"
    try:
        obj = json.loads(body)
    except Exception as e:
        return None, "json:" + repr(e)
    if not isinstance(obj, dict):
        return None, "json:not-object"
    return obj, ""


def dump_dom(url, timeout_ms=25000, prof_prefix="mad", env=None, run=None):
    """跑一次无头浏览器拿脚本执行后的 HTML。返回 {ok, dom, rc, kind, exe, why[, unmeasurable]}。"""
    run = run or subprocess.run
    env_map = os.environ if env is None else env
    br = resolve_browser(env=env_map)
    if not br.get("exe"):
        return {"ok": False, "dom": "", "rc": -1, "kind": br.get("kind") or "",
                "exe": None, "why": br.get("why") or "browser-missing", "unmeasurable": True}
    prof = os.path.join(str(env_map.get("TEMP", ".")), "%s_%d" % (prof_prefix, random.randint(1, 10 ** 7)))
    argv = dom_argv(br, url, timeout_ms, prof)
    try:
        r = run(argv, capture_output=True, text=True, encoding="utf-8",
                errors="replace", timeout=timeout_ms / 1000.0)
    except subprocess.TimeoutExpired as e:
        err = getattr(e, "stderr", "") or ""
        if isinstance(err, bytes):
            err = err.decode("utf-8", "replace")
        err = err.strip()
        return {"ok": False, "dom": "", "rc": -1, "kind": br["kind"], "exe": br["exe"],
                "why": "%s 超时（%d ms）%s" % (br["kind"], timeout_ms,
                                              ("：" + err[-160:]) if err else "")}
    except OSError as e:
        return {"ok": False, "dom": "", "rc": -1, "kind": br["kind"], "exe": br["exe"],
                "why": "%s 启动失败：%r" % (br["kind"], e)}
    finally:
        if br.get("kind") == "chrome":
            shutil.rmtree(prof, ignore_errors=True)
    dom = getattr(r, "stdout", "") or ""
    rc = getattr(r, "returncode", 0)
    if not dom.strip() and rc != 0:
        err = (getattr(r, "stderr", "") or "").strip()
        why = "%s 退出码 %d%s" % (br["kind"], rc, ("：" + err[-160:]) if err else "")
        return {"ok": False, "dom": "", "rc": rc, "kind": br["kind"], "exe": br["exe"], "why": why}
    return {"ok": True, "dom": dom, "rc": rc, "kind": br["kind"], "exe": br["exe"], "why": ""}


def _run_podman_screenshot(br, url, out, width, height, timeout_ms, run, env_map):
    """容器截图：run 写容器内 /lumen_shot.png → podman cp 拷出 → podman rm -f。

    为什么不直接挂载输出目录：Podman Desktop/Windows 的默认 Windows 盘挂载可能是只读的；
    写容器可写层再 cp 出来不依赖宿主机目录可写权限。容器以 --user 0:0 运行（rootless 下
    仍是宿主普通用户），--network=none + 工作区只读 + cap-drop=all。
    """
    name = "lumen-shot-%d" % random.randint(1, 10 ** 7)
    cpath = "/lumen_shot.png"
    argv, _ = podman_shot_argv(br, url, out, width, height, timeout_ms, name=name,
                               env=env_map, cpath=cpath)
    try:
        r = run(argv, capture_output=True, text=True, encoding="utf-8",
                errors="replace", timeout=timeout_ms / 1000.0)
        rc = getattr(r, "returncode", 0)
        err = (getattr(r, "stderr", "") or "").strip()
        if rc != 0:
            why = "podman 截图失败（rc=%d%s）" % (rc, ("：" + err[-160:]) if err else "")
            return {"ok": False, "kind": "podman", "rc": rc, "why": why, "bytes": 0}
        try:
            cp = run([br["exe"], "cp", name + ":" + cpath, out],
                     capture_output=True, text=True, encoding="utf-8", errors="replace",
                     timeout=30)
        except Exception as e:
            return {"ok": False, "kind": "podman", "rc": -1,
                    "why": "podman cp 启动失败：%r" % e, "bytes": 0}
        crc = getattr(cp, "returncode", 0)
        cerr = (getattr(cp, "stderr", "") or "").strip()
        if crc != 0:
            why = "podman cp 失败（rc=%d%s）" % (crc, ("：" + cerr[-160:]) if cerr else "")
            return {"ok": False, "kind": "podman", "rc": crc, "why": why, "bytes": 0}
    except subprocess.TimeoutExpired as e:
        err = getattr(e, "stderr", "") or ""
        if isinstance(err, bytes):
            err = err.decode("utf-8", "replace")
        err = err.strip()
        return {"ok": False, "kind": "podman", "rc": -1,
                "why": "podman 截图超时（%d ms）%s" % (timeout_ms,
                                                    ("：" + err[-160:]) if err else ""),
                "bytes": 0}
    except OSError as e:
        return {"ok": False, "kind": "podman", "rc": -1,
                "why": "podman 启动失败：%r" % e, "bytes": 0}
    finally:
        try:
            run([br["exe"], "rm", "-f", name], capture_output=True, text=True,
                encoding="utf-8", errors="replace", timeout=30)
        except Exception:
            pass
    try:
        size = os.path.getsize(out) if os.path.exists(out) else 0
    except OSError:
        size = 0
    if size <= 0:
        return {"ok": False, "kind": "podman", "rc": 0,
                "why": "podman 截图未写出 PNG", "bytes": 0}
    return {"ok": True, "kind": "podman", "rc": 0, "why": "", "bytes": size}


def run_screenshot(url, out, width=1600, height=1680, timeout_ms=60000, env=None, run=None):
    """按当前后端截一张 PNG。返回 {ok, kind, rc, why, bytes}。"""
    run = run or subprocess.run
    env_map = dict(os.environ if env is None else env)
    br = resolve_browser(env=env_map)
    if not br.get("exe"):
        return {"ok": False, "kind": br.get("kind") or "", "rc": -1,
                "why": br.get("why") or "browser-missing", "bytes": 0}
    if br.get("kind") == "podman":
        return _run_podman_screenshot(br, url, out, width, height, timeout_ms, run=run, env_map=env_map)
    argv, extra = shot_argv(br, url, out, width, height, timeout_ms)
    run_env = dict(env_map)
    run_env.update(extra)
    try:
        r = run(argv, capture_output=True, text=True, encoding="utf-8",
                errors="replace", timeout=timeout_ms / 1000.0, env=run_env)
    except subprocess.TimeoutExpired as e:
        err = getattr(e, "stderr", "") or ""
        if isinstance(err, bytes):
            err = err.decode("utf-8", "replace")
        err = err.strip()
        return {"ok": False, "kind": br["kind"], "rc": -1,
                "why": "%s 截图超时（%d ms）%s" % (br["kind"], timeout_ms,
                                              ("：" + err[-160:]) if err else ""),
                "bytes": 0}
    except OSError as e:
        return {"ok": False, "kind": br["kind"], "rc": -1,
                "why": "%s 启动失败：%r" % (br["kind"], e), "bytes": 0}
    rc = getattr(r, "returncode", 0)
    try:
        size = os.path.getsize(out) if os.path.exists(out) else 0
    except OSError:
        size = 0
    if rc != 0 or size <= 0:
        err = (getattr(r, "stderr", "") or "").strip()
        why = "%s 截图失败（rc=%d，png=%dB%s）" % (
            br["kind"], rc, size, ("：" + err[-160:]) if err else "")
        return {"ok": False, "kind": br["kind"], "rc": rc, "why": why, "bytes": size}
    return {"ok": True, "kind": br["kind"], "rc": rc, "why": "", "bytes": size}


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
  const out = { ok: true, screens: {}, caps: (window.LumenCanvas && window.LumenCanvas.compat !== undefined) ? { compat: !!window.LumenCanvas.compat, text: window.LumenCanvas.textOk !== false } : null };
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
    """返回 {ok, screens:{tag:{W,H,per:[…]}}, why, via}。任何一步失败都显式 ok=false。"""
    try:
        os.makedirs(os.path.dirname(PROBE), exist_ok=True)
        with open(PROBE, "w", encoding="utf-8", newline="\n") as f:
            f.write(_build_html())
    except Exception as e:
        return {"ok": False, "why": "探针页写不出来：" + repr(e), "screens": {}}

    url = "file:///" + PROBE.replace("\\", "/")
    got = dump_dom(url, timeout_ms=timeout_ms, prof_prefix="mad")
    if not got.get("ok"):
        out = {"ok": False, "why": got.get("why") or "浏览器没跑起来", "screens": {},
               "via": got.get("kind") or ""}
        if got.get("unmeasurable"):
            out["unmeasurable"] = True
        return out
    dom = got.get("dom") or ""
    rc = got.get("rc", 0)
    kind = got.get("kind") or "chrome"
    obj, perr = extract_px(dom)
    if obj is None:
        if perr == "pending":
            return {"ok": False, "why": "探针页没跑完（#px 仍是 PENDING）", "screens": {}, "via": kind}
        if perr == "no-px":
            where = ("dump-dom 里没有 #px（chrome rc=%d）" % rc if kind == "chrome"
                     else "obscura --dump html 里没有 #px（obscura rc=%d）" % rc)
            return {"ok": False, "why": where, "screens": {}, "via": kind}
        return {"ok": False, "why": "统计 JSON 解析失败：" + perr[5:], "screens": {}, "via": kind}
    # M2-BH：探针页自己报错（例如缺 canvas getImageData / mount 失败）必须显式 ok=false；
    # 不能只靠「缺屏」间接发现——若屏齐但 ok=false 被放过，就是拿坏读数当证据。
    if obj.get("ok") is False:
        return {"ok": False, "why": "探针页报错：" + str(obj.get("why") or "未知"),
                "screens": obj.get("screens") or {}, "via": kind}
    obj.setdefault("screens", {})
    miss = [t for t, _, _ in CASES if t not in obj["screens"]]
    if miss:
        return {"ok": False, "why": "缺屏：" + ",".join(miss), "screens": obj["screens"], "via": kind}
    # M2-AZ：t09b 是「点第二段后」的盒表；缺了它，指示条跟随 sel 就不可判（不是静默跳过）。
    if "t09" in obj["screens"] and "t09b" not in obj["screens"]:
        return {"ok": False, "why": "缺屏：t09b（点 tab_b 后没拿到盒表：dispatch 未选中或探针没跑完）",
                "screens": obj["screens"], "via": kind}
    # M2-BH B1：成功路径显式置 ok=True（探针页的 ok 不透传）。若去掉上面那道显式判（见 mut_bh 的 BH-4），
    # obj 会带着探针自己的 ok=false 返回；反过来若只依赖 obj 的 ok，这道判据也是摆设——
    # 置 True 之后「挡 ok=false」就是唯一防线，O7 才真的钉得住。
    obj["ok"] = True
    obj["via"] = kind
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
