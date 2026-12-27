# -*- coding: utf-8 -*-
"""M2-AC 验收图：tabs4_accept（八格）+ 11 屏全景重截（1.31.0）。"""
import os
import random
import shutil
import subprocess

ROOT = r"D:\forMoonbit365\LumenUI"
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"

jobs = [
    (".csiv/tabs4_accept.html", "assets/render/tabs4_accept.png", 1360, 1500),
    ("assets/render/live.html", "assets/render/canvas_live.png", 1200, 1800),
]

for html, png, w, h in jobs:
    out = os.path.join(os.environ["TEMP"], "shot_%d.png" % random.randint(1, 10 ** 6))
    prof = os.path.join(os.environ["TEMP"], "chr_%d" % random.randint(1, 10 ** 6))
    url = "file:///" + os.path.join(ROOT, html).replace("\\", "/")
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars",
                    "--force-device-scale-factor=2", "--window-size=%d,%d" % (w, h),
                    "--virtual-time-budget=30000", "--user-data-dir=" + prof,
                    "--screenshot=" + out, url], capture_output=True)
    if not os.path.exists(out):
        raise SystemExit("截图失败：" + png)
    shutil.copyfile(out, os.path.join(ROOT, png))
    from PIL import Image
    print(png, Image.open(os.path.join(ROOT, png)).size)
