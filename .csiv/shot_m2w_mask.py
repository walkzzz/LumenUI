# -*- coding: utf-8 -*-
"""只重截 mask_accept.png：上一版窗口 1500 高留了大片空白，收到 1100。"""
import os, random, shutil, subprocess
from PIL import Image

ROOT = r"D:\forMoonbit365\LumenUI"
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"

html = ".csiv/mask_accept.html"
png = "assets/render/mask_accept.png"
w, h = 1250, 1100

out = os.path.join(os.environ["TEMP"], "shot_%d.png" % random.randint(1, 10**6))
prof = os.path.join(os.environ["TEMP"], "chr_%d" % random.randint(1, 10**6))
url = "file:///" + os.path.join(ROOT, html).replace("\\", "/")
subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars",
                "--force-device-scale-factor=2", "--window-size=%d,%d" % (w, h),
                "--virtual-time-budget=30000", "--user-data-dir=" + prof,
                "--screenshot=" + out, url], capture_output=True)
if not os.path.exists(out):
    raise SystemExit("截图失败")
shutil.copyfile(out, os.path.join(ROOT, png))
im = Image.open(os.path.join(ROOT, png))
print(png, im.size)
