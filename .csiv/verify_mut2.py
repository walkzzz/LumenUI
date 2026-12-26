import io, re, shutil, subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MB = ROOT / "probe" / "lumen-moon"
EVENT = MB / "event.mbt"

orig = io.open(EVENT, encoding="utf-8").read()
m = re.search(r"if\s+blocker\s*!=\s*\"\"", orig)
assert m, "找不到 blocker 守卫"
mut = orig[:m.start()] + "if false" + orig[m.end():]
io.open(EVENT, "w", encoding="utf-8", newline="\n").write(mut)

try:
    subprocess.run(["moon", "build", "--target", "js", "--release"], cwd=str(MB),
                   capture_output=True)
    shutil.copyfile(MB / "_build/js/release/build/cmd/api/api.js",
                    ROOT / "assets/render/lumen_api.js")
    r = subprocess.run(["node", "tools/check_api.mjs"], cwd=str(ROOT),
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    print("### MUT-2 下 check_api 的 18 段与 RESULT")
    for line in (r.stdout or "").splitlines():
        if any(k in line for k in ("18a", "18b", "18c", "18d", "18e")) or line.startswith("RESULT"):
            print(" ", line.strip()[:170])
    print("rc =", r.returncode)
finally:
    io.open(EVENT, "w", encoding="utf-8", newline="\n").write(orig)
