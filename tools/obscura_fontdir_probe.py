# -*- coding: utf-8 -*-
"""Obscura fetch 是否支持 --font-dir（并测试加载容器内 /fonts 后的中文 Canvas 文字）。"""
import importlib.util
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROBE = os.path.join(ROOT, ".csiv", "_canvas_probe2.html")
IMAGE = os.environ.get("LUMEN_OBSCURA_IMAGE") or "docker.io/h4ckf0r0day/obscura@sha256:0bf9859454d2895c07b89dae9ed7fc87aabe56ab3571d3c6b2ba045f2628583d"

spec = importlib.util.spec_from_file_location("canvas_px", os.path.join(ROOT, "tools", "canvas_px.py"))
cpx = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cpx)


def find_podman():
    for cand in [
        os.environ.get("LUMEN_PODMAN") or "",
        r"C:\Users\Administrator\AppData\Local\Programs\Podman\podman.exe",
        r"C:\Program Files\RedHat\Podman\podman.exe",
    ]:
        if cand and os.path.exists(cand):
            return cand
    return "podman"


def main():
    podman = find_podman()
    url = "file:///work/.csiv/_canvas_probe2.html"
    src = cpx.podman_host_root()
    base = [podman, "run", "--rm", "--network=none", "--cap-drop=all",
            "--security-opt", "no-new-privileges", "--read-only",
            "--tmpfs", "/tmp:rw,size=64m", "-v", src + ":/work:ro",
            "-v", "/mnt/c/Windows/Fonts:/fonts:ro", IMAGE]
    # 1) fetch --help
    try:
        h = subprocess.run(base[:1] + ["run", "--rm", IMAGE, "fetch", "--help"],
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
        print("=== fetch --help rc=%d ===" % h.returncode)
        txt = (h.stdout or "") + (h.stderr or "")
        for ln in txt.splitlines():
            if any(k in ln.lower() for k in ("font", "wait", "dump", "timeout")):
                print("  " + ln[:180])
    except Exception as e:
        print("help failed:", repr(e))
    if not os.path.exists(PROBE):
        print("missing", PROBE, "— run run_m2bh_canvas_probe2.bat first")
        return 2
    variants = [
        ("fetch_after", ["fetch", url, "--dump", "html", "--quiet", "--timeout", "90",
                         "--wait", "2", "--font-dir", "/fonts"]),
        ("global_before", ["--font-dir", "/fonts", "fetch", url, "--dump", "html",
                           "--quiet", "--timeout", "90", "--wait", "2"]),
        ("fetch_before_url", ["fetch", "--font-dir", "/fonts", url, "--dump", "html",
                              "--quiet", "--timeout", "90", "--wait", "2"]),
    ]
    for name, args in variants:
        try:
            p = subprocess.run(base + args, capture_output=True, text=True, encoding="utf-8",
                               errors="replace", timeout=120)
        except Exception as e:
            print("\n=== %s EXC %r ===" % (name, e))
            continue
        dom = p.stdout or ""
        err = (p.stderr or "").strip()
        print("\n=== %s rc=%d dom=%dB stderr=%s ===" % (name, p.returncode, len(dom), err[-240:]))
        obj, perr = cpx.extract_px(dom)
        if obj is None:
            print("  parse:", perr)
            continue
        names = ("F_ABC", "F_cn", "FB_cn", "C_cn")
        by = {t.get("name"): t for t in (obj.get("tests") or [])}
        for k in names:
            t = by.get(k) or {}
            print("  %s: n=%s bbox=%s measure=%s" % (k, t.get("n"), t.get("bbox"), t.get("measure")))
    return 0


if __name__ == "__main__":
    sys.exit(main())
