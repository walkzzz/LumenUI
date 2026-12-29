# -*- coding: utf-8 -*-
"""第 12 道门禁：无头渲染后端适配自检（M2-BH，O1–O12；含 Podman 容器虚拟渲染）。

为什么需要它：`canvas_px` / `canvas_kind` 的像素采集原来写死 Chrome（`--dump-dom`），
M2-BH 把「浏览器」抽成可注入后端（默认仍是 Chrome）。这条适配链有三处最容易假绿：
  1. 没装 Obscura 时悄悄退回 Chrome，或者根本没走 Obscura 的 `fetch --dump html`；
  2. Obscura 渲染出的 HTML 实体没还原 / `#px` 没取到，却把空读数当正常；
  3. 探针页自己报错（例如缺 canvas getImageData）返回 `ok=false`，采集器只靠缺屏间接发现，
     甚至屏齐但 ok=false 被放过——拿坏读数当证据。

本机没有 Obscura 二进制、也没有 Podman（2026-12 查证：Obscura v0.2.9，见 docs/规格卡-M2-BH-obscura.md），
所以 O1–O12 全部用**注入的 env / 假进程 / 假输出**钉住适配器的决策与解析；真实容器渲染走
`run_m2bh_podman_setup.bat` + `run_m2bh_podman_live.bat`（装好后跑 check_paint，缺能力必须是 SKIP 不是绿）。
"""
import importlib.util
import json
import os
import shutil
import sys
import tempfile
from contextlib import contextmanager
from html import escape as html_escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


@contextmanager
def env_patch(**kv):
    old = {}
    for k, v in kv.items():
        old[k] = os.environ.get(k)
        if v is None:
            os.environ.pop(k, None)
        else:
            os.environ[k] = v
    try:
        yield
    finally:
        for k, v in old.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v


class FakeProc:
    def __init__(self, stdout="", stderr="", returncode=0):
        self.stdout = stdout
        self.stderr = stderr
        self.returncode = returncode


def _dom(payload):
    body = html_escape(json.dumps(payload, ensure_ascii=False), quote=False)
    return '<!DOCTYPE html><html><body><pre id="px">' + body + "</pre></body></html>"


def _payload(tags, ok=True, why=None):
    obj = {"ok": ok, "screens": {t: {"W": 10, "H": 10, "per": [], "overlay": None} for t in tags}}
    if why:
        obj["why"] = why
    return obj


def main():
    checks = []
    cpx = load("canvas_px", ROOT / "tools" / "canvas_px.py")
    ck = load("canvas_kind", ROOT / "tools" / "canvas_kind.py")

    # ---- O1 默认仍是 Chrome + 显式选择口径 ----
    ex = lambda p: p in ("C:/chrome.exe", "C:/obscura.exe")
    br = cpx.resolve_browser(env={"LUMEN_CHROME": "C:/chrome.exe"}, exists=ex, which=lambda n: None)
    br_obs = cpx.resolve_browser(env={"LUMEN_OBSCURA": "C:/obscura.exe"}, exists=ex, which=lambda n: None)
    br_chr = cpx.resolve_browser(
        env={"LUMEN_BROWSER": "chrome", "LUMEN_OBSCURA": "C:/obscura.exe", "LUMEN_CHROME": "C:/chrome.exe"},
        exists=ex, which=lambda n: None)
    br_none = cpx.resolve_browser(
        env={"LUMEN_BROWSER": "none", "LUMEN_CHROME": "C:/chrome.exe"}, exists=ex, which=lambda n: None)
    br_bad = cpx.resolve_browser(env={"LUMEN_BROWSER": "safari"}, exists=ex, which=lambda n: None)
    br_cnone = cpx.resolve_browser(env={"LUMEN_CHROME": "none"}, exists=ex, which=lambda n: None)
    o1 = (br["kind"] == "chrome" and br["exe"] == "C:/chrome.exe"
          and br_obs["kind"] == "obscura" and br_obs["exe"] == "C:/obscura.exe"
          and br_chr["kind"] == "chrome" and br_chr["exe"] == "C:/chrome.exe"
          and br_none["exe"] is None and "browser-disabled" in br_none["why"]
          and br_bad["kind"] == "invalid" and br_bad["exe"] is None and "browser-invalid" in br_bad["why"]
          and br_cnone["kind"] == "chrome" and br_cnone["exe"] is None and "chrome-missing" in br_cnone["why"])
    checks.append(("O1 默认仍走 Chrome；LUMEN_OBSCURA=路径 显式选 Obscura；BROWSER=chrome/none/拼错 与旧 LUMEN_CHROME=none 口径", o1))

    # ---- O2 Obscura 缺失 / PATH 命中 ----
    br_miss = cpx.resolve_browser(
        env={"LUMEN_BROWSER": "obscura", "LUMEN_OBSCURA": "none", "LUMEN_CHROME": "C:/chrome.exe"},
        exists=ex, which=lambda n: None)
    br_path = cpx.resolve_browser(
        env={"LUMEN_BROWSER": "obscura", "LUMEN_CHROME": "C:/chrome.exe"},
        exists=lambda p: p in ("C:/chrome.exe", "C:/bin/obscura.exe"),
        which=lambda n: "C:/bin/obscura.exe" if n in ("obscura", "obscura.exe") else None)
    br_absent = cpx.resolve_browser(env={"LUMEN_BROWSER": "obscura"}, exists=ex, which=lambda n: None)
    br_badpath = cpx.resolve_browser(
        env={"LUMEN_OBSCURA": "C:/nope/obscura.exe"}, exists=ex, which=lambda n: None)
    o2 = (br_miss["kind"] == "obscura" and br_miss["exe"] is None and "obscura-missing" in br_miss["why"]
          and br_path["kind"] == "obscura" and br_path["exe"] == "C:/bin/obscura.exe"
          and br_absent["kind"] == "obscura" and br_absent["exe"] is None and "obscura-missing" in br_absent["why"]
          and br_badpath["kind"] == "obscura" and br_badpath["exe"] is None and "obscura-missing" in br_badpath["why"])
    checks.append(("O2 Obscura 缺失 / 显式 none / 错误路径 → obscura-missing（不回落 Chrome）；PATH 命中则可执行", o2))

    # ---- O3 DOM 采集参数 ----
    url = "file:///D:/x/.csiv/_mad_probe.html"
    bo = {"kind": "obscura", "exe": "C:/tools/obscura.exe"}
    bc = {"kind": "chrome", "exe": "C:/chrome.exe"}
    ao = cpx.dom_argv(bo, url, 25000)
    ac = cpx.dom_argv(bc, url, 25000, "C:/Temp/p1")
    o3 = (ao == ["C:/tools/obscura.exe", "fetch", url, "--dump", "html", "--quiet", "--timeout", "25"]
          and all(x not in ao for x in ("--headless=new", "--dump-dom", "--virtual-time-budget=20000"))
          and ac[0] == "C:/chrome.exe" and "--headless=new" in ac and "--dump-dom" in ac
          and "--window-size=1400,900" in ac and "--user-data-dir=C:/Temp/p1" in ac and ac[-1] == url)
    checks.append(("O3 DOM 采集参数：Obscura = fetch URL --dump html --quiet --timeout 25；Chrome 旧参数逐项不变", o3))

    # ---- O4 截图参数 ----
    out_png = "C:/Temp/bar16.png"
    so, eo = cpx.shot_argv(bo, url, out_png, 1600, 1680, 60000)
    sc, ec = cpx.shot_argv(bc, url, out_png, 1600, 1680, 60000)
    o4 = (so == ["C:/tools/obscura.exe", "fetch", url, "--screenshot", out_png, "--quiet", "--timeout", "60"]
          and eo == {"OBSCURA_SHOT_W": "1600", "OBSCURA_SHOT_H": "1680"}
          and ec == {} and "--window-size=1600,1680" in sc and "--screenshot=" + out_png in sc
          and sc[-1] == url and "--virtual-time-budget=3000" in sc)
    checks.append(("O4 截图参数：Obscura = fetch URL --screenshot --quiet --timeout 60 + OBSCURA_SHOT_W/H=1600×1680；Chrome 旧参数不变", o4))

    # ---- O5 #px 解析（两种 HTML 同构 + 实体还原 + 显式错误）----
    sample = {"ok": True, "screens": {"x": {"label": 'A&B <x> "q"'}}, "why": ""}
    body = html_escape(json.dumps(sample, ensure_ascii=False), quote=False)
    dom_chrome = '<html><body><div>log</div><pre id="px">' + body + "</pre></body></html>"
    dom_obscura = "<!DOCTYPE html><html><body><pre class=\"p\" id='px' data-x=\"1\">" + body + "</pre></body></html>"
    p1, e1 = cpx.extract_px(dom_chrome)
    p2, e2 = cpx.extract_px(dom_obscura)
    p3, e3 = cpx.extract_px('<pre id="px">PENDING</pre>')
    p4, e4 = cpx.extract_px("<html>no px</html>")
    p5, e5 = cpx.extract_px('<pre id="px">{bad</pre>')
    o5 = (e1 == "" and p1 is not None and p1["screens"]["x"]["label"] == 'A&B <x> "q"'
          and e2 == "" and p2 == p1
          and p3 is None and e3 == "pending"
          and p4 is None and e4 == "no-px"
          and p5 is None and e5.startswith("json:"))
    checks.append(("O5 #px 解析：Chrome/Obscura 两种 HTML 同构；HTML 实体还原（A&B <x>）；PENDING/缺 #px/坏 JSON 显式报错", o5))

    orig_run = cpx.subprocess.run

    # ---- O6 canvas_px 经 Obscura 适配器 ----
    tags = [t for t, _, _ in cpx.CASES] + ["t09", "t09b"]
    fake_dom = _dom(_payload(tags))
    calls = []

    def fake_run(argv, **kw):
        calls.append((list(argv), dict(kw)))
        return FakeProc(stdout=fake_dom)

    o6 = False
    detail6 = ""
    try:
        cpx.subprocess.run = fake_run
        with env_patch(LUMEN_BROWSER=None, LUMEN_CHROME=None, LUMEN_OBSCURA=sys.executable):
            res = cpx.collect()
        want_tail = ["--dump", "html", "--quiet", "--timeout", "25"]
        got_tail = calls[0][0][-len(want_tail):] if calls else []
        o6 = (bool(res.get("ok")) and res.get("via") == "obscura"
              and sorted((res.get("screens") or {}).keys()) == sorted(tags)
              and bool(calls) and calls[0][0][1:2] == ["fetch"] and got_tail == want_tail)
        detail6 = "calls=%d via=%s ok=%s" % (len(calls), res.get("via"), res.get("ok"))
    finally:
        cpx.subprocess.run = orig_run
    checks.append(("O6 collect 经 Obscura 适配器：真走 fetch URL --dump html；十屏齐（8 档 + t09 + t09b）且 via=obscura（%s）" % detail6, o6))

    # ---- O7 缺口不假绿：探针 ok=false / 缺二进制 ----
    bad_dom = _dom(_payload(tags, ok=False, why="statsFor 失败 @w360n3：getImageData is not a function"))
    calls_bad = []

    def fake_bad(argv, **kw):
        calls_bad.append(list(argv))
        return FakeProc(stdout=bad_dom)

    try:
        cpx.subprocess.run = fake_bad
        with env_patch(LUMEN_BROWSER=None, LUMEN_CHROME=None, LUMEN_OBSCURA=sys.executable):
            r_bad = cpx.collect()
        cpx.subprocess.run = orig_run
        with env_patch(LUMEN_BROWSER="obscura", LUMEN_OBSCURA="none", LUMEN_CHROME="C:/chrome.exe"):
            r_miss = cpx.collect()
    finally:
        cpx.subprocess.run = orig_run
    o7 = ((r_bad.get("ok") is False) and ("getImageData" in str(r_bad.get("why")))
          and len(calls_bad) == 1
          and r_miss.get("ok") is False and r_miss.get("unmeasurable") is True
          and "obscura-missing" in str(r_miss.get("why")))
    checks.append(("O7 缺口不假绿：探针十屏齐但 ok=false → collect ok=false 且带原因（getImageData）；缺 Obscura 二进制不启子进程、unmeasurable=true", o7))

    # ---- O8 canvas_kind 走同一适配器 ----
    kind_tags = ["s%d" % i for i in range(11)]
    kdom = _dom({"ok": True, "screens": {t: {"W": 10, "H": 10, "sc": 1, "per": []} for t in kind_tags}})
    kcalls = []

    def kfake(argv, **kw):
        kcalls.append(list(argv))
        return FakeProc(stdout=kdom)

    o8 = False
    kdetail = ""
    try:
        cpx.subprocess.run = kfake
        with env_patch(LUMEN_BROWSER=None, LUMEN_CHROME=None, LUMEN_OBSCURA=sys.executable):
            kres = ck.collect()
        o8 = (bool(kres.get("ok")) and kres.get("via") == "obscura"
              and len(kres.get("screens") or {}) == 11
              and bool(kcalls) and kcalls[0][1:2] == ["fetch"]
              and kcalls[0][-5:] == ["--dump", "html", "--quiet", "--timeout", "30"])
        kdetail = "via=%s ok=%s screens=%d" % (kres.get("via"), kres.get("ok"), len(kres.get("screens") or {}))
    finally:
        cpx.subprocess.run = orig_run
    checks.append(("O8 canvas_kind 走同一适配器：fetch URL --dump html --timeout 30；11 屏齐且 via=obscura（%s）" % kdetail, o8))

    # ---- O9 截图走 Obscura + 未写 PNG 显式失败 ----
    tmp = tempfile.mkdtemp(prefix="lumen_obscura_")
    out = os.path.join(tmp, "shot.png")
    scalls = []

    def sfake(argv, **kw):
        scalls.append((list(argv), dict(kw)))
        for i, a in enumerate(argv):
            if a == "--screenshot" and i + 1 < len(argv):
                with open(argv[i + 1], "wb") as f:
                    f.write(b"\x89PNG\r\n\x1a\nfake")
        return FakeProc()

    def sfake_missing(argv, **kw):
        scalls.append((list(argv), dict(kw)))
        return FakeProc()

    try:
        with env_patch(LUMEN_BROWSER=None, LUMEN_CHROME=None, LUMEN_OBSCURA=sys.executable):
            sres = cpx.run_screenshot("file:///D:/x/bar16.html", out, 1600, 1680, 60000, run=sfake)
            sres2 = cpx.run_screenshot("file:///D:/x/bar16.html", out + ".none", 1600, 1680, 60000,
                                       run=sfake_missing)
        argv1, kw1 = scalls[0]
        env1 = kw1.get("env") or {}
        o9 = (bool(sres.get("ok")) and sres.get("kind") == "obscura" and sres.get("bytes") > 0
              and argv1 == [sys.executable, "fetch", "file:///D:/x/bar16.html", "--screenshot", out,
                            "--quiet", "--timeout", "60"]
              and env1.get("OBSCURA_SHOT_W") == "1600" and env1.get("OBSCURA_SHOT_H") == "1680"
              and sres2.get("ok") is False and "截图失败" in str(sres2.get("why")))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    checks.append(("O9 截图经 Obscura：fetch URL --screenshot OUT --quiet --timeout 60 + OBSCURA_SHOT_W/H；未写出 PNG 显式 ok=false", o9))

    # ---- O10 Podman 后端解析 ----
    podman_exe = "C:/Program Files/RedHat/Podman/podman.exe"
    br_pod = cpx.resolve_browser(
        env={"LUMEN_BROWSER": "podman", "LUMEN_PODMAN": podman_exe},
        exists=lambda p: p == podman_exe, which=lambda n: None)
    br_pod_img = cpx.resolve_browser(
        env={"LUMEN_BROWSER": "podman", "LUMEN_PODMAN": podman_exe,
             "LUMEN_OBSCURA_IMAGE": "docker.io/x/obscura:1"},
        exists=lambda p: p == podman_exe, which=lambda n: None)
    br_pod_miss = cpx.resolve_browser(
        env={"LUMEN_BROWSER": "podman", "LUMEN_PODMAN": "none", "LUMEN_CHROME": "C:/chrome.exe"},
        exists=ex, which=lambda n: None)
    br_pod_absent = cpx.resolve_browser(
        env={"LUMEN_BROWSER": "podman"}, exists=ex, which=lambda n: None)
    o10 = (br_pod["kind"] == "podman" and br_pod["exe"] == podman_exe
           and br_pod["image"] == cpx.DEFAULT_OBSCURA_IMAGE
           and br_pod_img["image"] == "docker.io/x/obscura:1"
           and br_pod_miss["kind"] == "podman" and br_pod_miss["exe"] is None
           and "podman-missing" in br_pod_miss["why"]
           and br_pod_absent["kind"] == "podman" and br_pod_absent["exe"] is None
           and "podman-missing" in br_pod_absent["why"])
    checks.append(("O10 Podman 后端解析：LUMEN_BROWSER=podman + LUMEN_PODMAN 可执行 + 镜像默认/可覆盖；缺 podman 或 none → podman-missing（不回落 Chrome）", o10))

    # ---- O11 Podman 命令行（隔离 + 只读挂载 + file:///work URL + 截图参数）----
    proot = "D:\\x\\LumenUI"
    penv = {"LUMEN_PODMAN_SRC": "/mnt/d/x/LumenUI"}
    bp = {"kind": "podman", "exe": "C:/podman.exe", "image": cpx.DEFAULT_OBSCURA_IMAGE}
    pdom = cpx.podman_dom_argv(bp, "file:///D:/x/LumenUI/.csiv/_mad_probe.html", 25000,
                               root=proot, env=penv)
    pshot, pshot_extra = cpx.podman_shot_argv(
        bp, "file:///D:/x/LumenUI/.csiv/bar16_accept.html", "C:/out.png", 1600, 1680, 60000,
        name="lumen-shot-test", root=proot, env=penv)
    want_pdom = [
        "C:/podman.exe", "run", "--network=none", "--cap-drop=all",
        "--security-opt", "no-new-privileges", "--rm", "--read-only",
        "--tmpfs", "/tmp:rw,size=64m", "-v", "/mnt/d/x/LumenUI:/work:ro",
        cpx.DEFAULT_OBSCURA_IMAGE, "fetch", "file:///work/.csiv/_mad_probe.html",
        "--dump", "html", "--quiet", "--timeout", "25"]
    want_pshot = [
        "C:/podman.exe", "run", "--network=none", "--cap-drop=all",
        "--security-opt", "no-new-privileges", "--name", "lumen-shot-test",
        "--user", "0:0", "--env", "OBSCURA_SHOT_W=1600", "--env", "OBSCURA_SHOT_H=1680",
        "-v", "/mnt/d/x/LumenUI:/work:ro", cpx.DEFAULT_OBSCURA_IMAGE,
        "fetch", "file:///work/.csiv/bar16_accept.html", "--screenshot",
        "/lumen_shot.png", "--quiet", "--timeout", "60"]
    pdom_font = cpx.podman_dom_argv(bp, "file:///D:/x/LumenUI/.csiv/_mad_probe.html", 25000,
                                    root=proot, env={"LUMEN_PODMAN_SRC": "/mnt/d/x/LumenUI",
                                                    "LUMEN_PODMAN_FONT_SRC": "/mnt/c/Windows/Fonts"})
    o11 = (cpx.podman_host_root(env={}, root=proot, platform="win32") == "/mnt/d/x/LumenUI"
           and pdom == want_pdom and pshot == want_pshot and pshot_extra == {}
           and all(x not in pdom for x in ("--headless=new", "--dump-dom"))
           and "-v" in pdom_font and "/mnt/c/Windows/Fonts:/fonts:ro" in pdom_font
           and pdom_font[-1] == "25")
    checks.append(("O11 Podman 命令行：--network=none --cap-drop=all --security-opt no-new-privileges --read-only --tmpfs /tmp -v <src>:/work:ro（可选 LUMEN_PODMAN_FONT_SRC → /fonts:ro）；URL 映射 file:///work/...；截图加 --name/--user 0:0/OBSCURA_SHOT_W/H 且无 --rm（供 cp）", o11))

    # ---- O12 Podman 截图路由（run → cp → rm）----
    pod_tmp = tempfile.mkdtemp(prefix="lumen_podman_")
    pod_out = os.path.join(pod_tmp, "bar16.png")
    pod_calls = []

    def podfake(argv, **kw):
        pod_calls.append(list(argv))
        op = argv[1] if len(argv) > 1 else ""
        if op == "cp":
            with open(argv[-1], "wb") as f:
                f.write(b"\x89PNG\r\n\x1a\npodman-fake")
            return FakeProc()
        return FakeProc()

    try:
        with env_patch(LUMEN_BROWSER="podman", LUMEN_PODMAN=sys.executable,
                       LUMEN_OBSCURA_IMAGE=None, LUMEN_OBSCURA=None, LUMEN_CHROME=None):
            pres = cpx.run_screenshot("file:///D:/x/LumenUI/.csiv/bar16_accept.html",
                                      pod_out, 1600, 1680, 60000, run=podfake)
        ops = [c[1] for c in pod_calls if len(c) > 1]
        cp_call = [c for c in pod_calls if len(c) > 1 and c[1] == "cp"]
        o12 = (bool(pres.get("ok")) and pres.get("kind") == "podman" and pres.get("bytes") > 0
               and ops[:1] == ["run"] and "cp" in ops and "rm" in ops
               and bool(cp_call) and cp_call[0][-2].endswith(":/lumen_shot.png")
               and cp_call[0][-1] == pod_out
               and "--rm" not in pod_calls[0] and "--name" in pod_calls[0]
               and "--network=none" in pod_calls[0]
               and any(a.startswith("OBSCURA_SHOT_W=") for a in pod_calls[0]))
    finally:
        shutil.rmtree(pod_tmp, ignore_errors=True)
    checks.append(("O12 Podman 截图路由：run（无 --rm、--name、--network=none、OBSCURA_SHOT_W/H）→ cp 容器 /lumen_shot.png 到宿主机 → rm -f；ok 且 bytes>0", o12))

    bad = [n for n, ok in checks if not ok]
    for n, ok in checks:
        print("[%s] %s" % ("PASS" if ok else "FAIL", n))
    print("TOTAL %d 项，红 %d，skip 0" % (len(checks), len(bad)))
    return 0 if not bad else 3


if __name__ == "__main__":
    sys.exit(main())
