# -*- coding: utf-8 -*-
"""M2-AD 验收图：canvaspx_accept.html → assets/render/canvaspx_accept.png（2x）。"""
import os
import random
import shutil
import subprocess

ROOT = r"D:\forMoonbit365\LumenUI"
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"

JOBS = [(".csiv/canvaspx_accept.html", "assets/render/canvaspx_accept.png", 1560, 1180)]

for html, png, w, h in JOBS:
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
    shutil.rmtree(prof, ignore_errors=True)
    from PIL import Image
    print(png, Image.open(os.path.join(ROOT, png)).size)
