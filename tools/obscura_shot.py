# -*- coding: utf-8 -*-
"""把工作区里的本地 HTML 截图成 PNG（虚拟渲染，不需要开前端窗口）。

默认走 Chrome；设置 LUMEN_BROWSER=podman 时在 Podman 容器里用 Obscura 截图
（run → cp /lumen_shot.png → rm），宿主机只拿到 PNG，不在前端渲染。

用法：
  python tools\\obscura_shot.py <html> <out.png> [width height]
例：
  set LUMEN_BROWSER=podman
  python tools\\obscura_shot.py assets\\render\\live.html assets\\render\\live_podman.png 1400 900
"""
import importlib.util
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    if len(sys.argv) < 3:
        print("usage: python tools\\obscura_shot.py <html> <out.png> [width height]")
        return 2
    html_path = sys.argv[1]
    if not os.path.isabs(html_path):
        html_path = os.path.join(ROOT, html_path)
    out = sys.argv[2]
    if not os.path.isabs(out):
        out = os.path.join(ROOT, out)
    width = int(sys.argv[3]) if len(sys.argv) > 3 else 1600
    height = int(sys.argv[4]) if len(sys.argv) > 4 else 900
    if not os.path.exists(html_path):
        print("FAIL html not found:", html_path)
        return 2
    spec = importlib.util.spec_from_file_location("canvas_px", os.path.join(ROOT, "tools", "canvas_px.py"))
    cpx = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cpx)
    url = "file:///" + os.path.abspath(html_path).replace("\\", "/")
    res = cpx.run_screenshot(url, out, width=width, height=height, timeout_ms=60000)
    print("via=%s ok=%s rc=%s bytes=%s why=%s" % (
        res.get("kind"), res.get("ok"), res.get("rc"), res.get("bytes"), res.get("why")))
    return 0 if res.get("ok") else 3


if __name__ == "__main__":
    sys.exit(main())
