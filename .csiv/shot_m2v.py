# -*- coding: utf-8 -*-
"""重截 M2-V 验收图 + 11 屏全景（1.24.0）。"""
import os
import random
import shutil
import subprocess

ROOT = r"D:\forMoonbit365\LumenUI"
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"

jobs = [
    # (html, png, 宽, 高)
    (".csiv/palette_accept.html", "assets/render/palette_accept.png", 1290, 1700),
    ("assets/render/live.html", "assets/render/canvas_live.png", 1200, 1800),
]

for html, png, w, h in jobs:
    out = os.path.join(os.environ["TEMP"], "shot_%d.png" % random.randint(1, 10**6))
    prof = os.path.join(os.environ["TEMP"], "chr_%d" % random.randint(1, 10**6))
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
