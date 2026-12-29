# -*- coding: utf-8 -*-
"""验证 Obscura serve --font-dir /fonts --allow-file-access + CDP 路线（复核建议的方案 C 小成本验证）。

步骤：准备 .csiv/_fonts（从 C:/Windows/Fonts 复制 msyh.ttc / msyhbd.ttc，仅本机运行时用，不进版本库）
→ podman run -d obscura serve --font-dir /work/.csiv/_fonts --allow-file-access（发布 127.0.0.1:随机端口，带 32+ 字节 token）
→ 等 /json/version 就绪 → node tools/obscura_cdp_probe.mjs 打开探针页取 #px
→ 再打开真实的 .csiv/_mad_probe.html 读 Canvas 像素统计（看真实中文/几何是否恢复）→ 清理容器。
"""
import importlib.util
import json
import os
import shutil
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONTDIR = os.path.join(ROOT, ".csiv", "_fonts")
PROBE = os.path.join(ROOT, ".csiv", "_canvas_serve_probe.html")
IMAGE = os.environ.get("LUMEN_OBSCURA_IMAGE") or "docker.io/h4ckf0r0day/obscura@sha256:0bf9859454d2895c07b89dae9ed7fc87aabe56ab3571d3c6b2ba045f2628583d"
TOKEN = "lumen-m2bh-serve-probe-token-0123456789"

HTML = r"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
body{margin:0;background:#fff;font:12px sans-serif}#grid{display:flex;flex-wrap:wrap;gap:4px}
canvas{background:#fff;outline:1px solid #ddd}</style></head><body>
<div id="grid"></div><pre id="px">PENDING</pre>
<script>
const W = 220, H = 100;
function stats(ctx) {
  const d = ctx.getImageData(0, 0, W, H).data;
  let n = 0, x0 = 1e9, y0 = 1e9, x1 = -1, y1 = -1;
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
    const i = (y * W + x) * 4;
    if (!(d[i] > 244 && d[i+1] > 244 && d[i+2] > 244)) {
      n++;
      if (x < x0) x0 = x; if (x > x1) x1 = x;
      if (y < y0) y0 = y; if (y > y1) y1 = y;
    }
  }
  return { n, bbox: x1 < 0 ? null : [x0, y0, x1, y1] };
}
function run(ctx, name, font, str, opts) {
  opts = opts || {};
  ctx.fillStyle = '#ffffff'; ctx.fillRect(0, 0, W, H);
  ctx.save();
  ctx.font = font; ctx.fillStyle = '#000000';
  ctx.textBaseline = opts.baseline || 'alphabetic';
  ctx.textAlign = opts.align || 'left';
  let mt = null;
  try { mt = ctx.measureText(str).width; } catch (e) { mt = 'ERR:' + e; }
  ctx.fillText(str, opts.x || 10, opts.y || 60);
  ctx.restore();
  const st = stats(ctx);
  return { name, font, str, measure: mt, n: st.n, bbox: st.bbox };
}
(function () {
  const out = { fonts: {}, tests: [], errors: [] };
  try { out.fonts.checkYaHei = document.fonts.check('24px "Microsoft YaHei"', '段1中文ABC'); } catch (e) {}
  const cv = document.createElement('canvas'); cv.width = W; cv.height = H;
  document.getElementById('grid').appendChild(cv);
  const ctx = cv.getContext('2d');
  const FY = '24px "Microsoft YaHei","PingFang SC",sans-serif';
  const FYB = 'bold 24px "Microsoft YaHei","PingFang SC",sans-serif';
  const tests = [
    ['sans24_cn', '24px sans-serif', '段1中文', {}],
    ['F_ABC', FY, 'ABC', {}],
    ['F_cn', FY, '段1中文', {}],
    ['FB_cn', FYB, '段1中文', {}],
    ['F_cn_center', FY, '段1中文', { align: 'center', x: 110 }],
    ['F_cn_right', FY, '段1中文', { align: 'right', x: 210 }],
    ['F_cn_top', FY, '段1中文', { baseline: 'top', y: 20 }],
    ['F32_cn', '32px "Microsoft YaHei","PingFang SC",sans-serif', '段1中文', {}],
    ['SimHei_ABC', '24px SimHei', 'ABC', {}],
    ['SimHei_cn', '24px SimHei', '段1中文', {}],
    ['SimHei32_cn', '32px SimHei', '段1中文', {}],
    ['SimHei_bold_cn', 'bold 24px SimHei', '段1中文', {}],
    ['YaHei_cn', '24px Microsoft YaHei', '段1中文', {}],
  ];
  for (const [name, font, str, opts] of tests) {
    try { out.tests.push(run(ctx, name, font, str, opts)); }
    catch (e) { out.tests.push({ name, error: String(e) }); }
  }
  document.getElementById('px').textContent = JSON.stringify(out);
})();
</script></body></html>
"""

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


def free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


def http_get(port, path, timeout=2.0):
    # Obscura serve 会校验 Host（DNS rebinding 防护）：容器内监听 9222，
    # 发布到宿主随机端口后必须把 Host 改回容器内权威 127.0.0.1:9222，否则 403。
    req = urllib.request.Request("http://127.0.0.1:%d%s" % (port, path),
                                 headers={"Authorization": "Bearer " + TOKEN,
                                          "Host": "127.0.0.1:9222"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        try:
            body = e.read().decode("utf-8", "replace")
        except Exception:
            body = ""
        raise RuntimeError("HTTP %d: %s" % (e.code, body[:300]))


def main():
    os.makedirs(FONTDIR, exist_ok=True)
    copied = []
    for name in ("msyh.ttc", "msyhbd.ttc"):
        src = os.path.join("C:/Windows/Fonts", name)
        dst = os.path.join(FONTDIR, name)
        if os.path.exists(src) and (not os.path.exists(dst) or os.path.getsize(dst) != os.path.getsize(src)):
            shutil.copyfile(src, dst)
            copied.append(name)
    with open(PROBE, "w", encoding="utf-8", newline="\n") as f:
        f.write(HTML)
    podman = find_podman()
    src_path = cpx.podman_host_root()
    port = free_port()
    name = "lumen-serve-%d" % port
    print("podman=%s image=%s port=%d src=%s fonts=%s" % (podman, IMAGE, port, src_path,
                                                          sorted(os.listdir(FONTDIR))))
    # image digest / version
    try:
        p = subprocess.run([podman, "image", "inspect", "--format", "{{.Digest}}", IMAGE],
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=20)
        print("IMAGE_DIGEST=%s" % ((p.stdout or p.stderr).strip()[:200]))
    except Exception as e:
        print("digest failed:", repr(e))
    cmd = [podman, "run", "-d", "--name", name,
           "-p", "127.0.0.1:%d:9222" % port,
           "-e", "OBSCURA_CDP_TOKEN=" + TOKEN,
           "--cap-drop=all", "--security-opt", "no-new-privileges",
           "-v", src_path + ":/work:ro", IMAGE,
           "serve", "--host", "0.0.0.0", "--port", "9222",
           "--allow-file-access", "--font-dir", "/work/.csiv/_fonts", "--quiet"]
    print(">>> " + " ".join(cmd))
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=60)
        if r.returncode != 0:
            print("podman run failed rc=%d: %s" % (r.returncode, ((r.stdout or "") + (r.stderr or ""))[-600:]))
            return 2
        print("container id:", (r.stdout or "").strip()[:20])
        ready = False
        last_err = ""
        tcp_ok = False
        for i in range(40):
            time.sleep(0.5)
            if not tcp_ok:
                try:
                    sk = socket.create_connection(("127.0.0.1", port), timeout=1)
                    sk.close()
                    tcp_ok = True
                    print("tcp port open after %.1fs" % ((i + 1) * 0.5))
                except Exception as e:
                    last_err = "tcp: " + repr(e)
            if tcp_ok:
                try:
                    st, body = http_get(port, "/json/version")
                    if st == 200:
                        ready = True
                        print("ready after %.1fs: %s" % ((i + 1) * 0.5, body[:200].replace("\n", " ")))
                        break
                    last_err = "http status %s: %s" % (st, body[:200])
                except Exception as e:
                    last_err = "http: " + repr(e)
                    # HTTP discovery may be unavailable; try /json/list once as well
                    try:
                        st, body = http_get(port, "/json/list")
                        if st == 200:
                            ready = True
                            print("ready(list) after %.1fs: %s" % ((i + 1) * 0.5, body[:200].replace("\n", " ")))
                            break
                    except Exception as e2:
                        last_err += " | list: " + repr(e2)
        if not ready:
            lg = subprocess.run([podman, "logs", name], capture_output=True, text=True,
                                encoding="utf-8", errors="replace", timeout=20)
            print("NOT READY after 20s; tcp_ok=%s last_err=%s logs:\n%s" % (
                tcp_ok, last_err[-400:], ((lg.stdout or "") + (lg.stderr or ""))[-800:]))
            return 3
        node = shutil.which("node") or "node"
        def run_cdp(url):
            p = subprocess.run([node, os.path.join(ROOT, "tools", "obscura_cdp_probe.mjs"),
                                str(port), TOKEN, url],
                               capture_output=True, text=True, encoding="utf-8",
                               errors="replace", timeout=90)
            return p.returncode, p.stdout or "", p.stderr or ""
        rc, out, err = run_cdp("file:///work/.csiv/_canvas_serve_probe.html")
        print("\n=== serve font probe rc=%d ===" % rc)
        if err.strip():
            print("STDERR:\n" + err.strip()[-2000:])
        if out.strip() and rc != 0:
            print("STDOUT:\n" + out[:800])
        if rc == 0:
            try:
                obj = json.loads(out)
                print("fonts:", obj.get("fonts"))
                for t in obj.get("tests") or []:
                    print("  %-12s n=%-5s bbox=%-22s measure=%s" % (
                        t.get("name"), t.get("n"), t.get("bbox"), t.get("measure")))
            except Exception as e:
                print("parse error:", repr(e), out[:1000])
        else:
            print(out[:800])
        mad = os.path.join(ROOT, ".csiv", "_mad_probe.html")
        if os.path.exists(mad):
            rc2, out2, err2 = run_cdp("file:///work/.csiv/_mad_probe.html")
            print("\n=== serve _mad_probe.html rc=%d ===" % rc2)
            if err2.strip():
                print("STDERR:\n" + err2.strip()[-2000:])
            if out2.strip() and rc2 != 0:
                print("STDOUT:\n" + out2[:800])
            if rc2 == 0:
                try:
                    m = json.loads(out2)
                    print("mad ok=%s screens=%d why=%s" % (
                        m.get("ok"), len(m.get("screens") or {}), str(m.get("why"))[:120]))
                    sc = m.get("screens") or {}
                    for tag in ("w360n3", "w96n8", "w96n32", "t09", "t09b"):
                        s = sc.get(tag)
                        if s:
                            per = s.get("per") or []
                            print("  %s: W=%s per=%s" % (tag, s.get("W"),
                                  [(p.get("id"), p.get("midBlue"), p.get("primN"), p.get("selN"),
                                    p.get("glyphSpan")) for p in per[:3]]))
                except Exception as e:
                    print("mad parse error:", repr(e), out2[:600])
            else:
                print(out2[:400])
        return 0
    finally:
        try:
            subprocess.run([podman, "rm", "-f", name], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=30)
        except Exception:
            pass


if __name__ == "__main__":
    sys.exit(main())
