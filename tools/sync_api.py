# -*- coding: utf-8 -*-
"""`assets/render/lumen_api.js` 的唯一拷贝入口，兼「两面是否同一份代码」的只读判据。

## 为什么要有它（D96）

同一份 MoonBit 源码在本仓里有两个 JS 面：

    A 面  probe/lumen-moon/_build/js/release/build/cmd/api/api.js   <- `moon build` 直接产物
          tools/check_api.mjs 读它
    B 面  assets/render/lumen_api.js                                <- A 面的**副本**
          tools/check_paint.py / tools/canvas_kind.py / assets/render/*.html 读它

「把 A 拷成 B」这一步原来散在三处各写一遍（gate.py 的 build_js_artifact、
.csiv/mut_mai.py 的 rebuild、设计概要 §14.2 的人工 Copy-Item），**没有任何判据
证明两面是同一份**。于是「改了 .mbt，只跑 check_paint」会对着旧副本判绿 ——
M2-AJ 起点实测就是这个形态：`_build` 不在场，assets 副本停在 14:53，
而 check_paint 的 107 项照样能全 PASS。

## 三种结论（与项目 skip 协议一致：不可测既不是失败，也不是通过）

    fresh     rc=0   两面字节一致
    stale     rc=3   两面都存在但内容不同 —— 点名两侧 sha256 / 字节 / mtime，并给修法
    no-build  rc=4   构建产物不存在 —— 本轮「没看」，别当「通过」

判据比的是**内容**（sha256），不比 mtime：拷贝会刷新 mtime，还原/检出会改回旧
mtime，两个时间戳都与「这份代码是不是新的」无关。MAJ-6 就是钉这一条的变异。
"""
import argparse
import hashlib
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "probe" / "lumen-moon" / "_build" / "js" / "release" / "build" / "cmd" / "api" / "api.js"
DST = ROOT / "assets" / "render" / "lumen_api.js"

FRESH, STALE, NO_BUILD = "fresh", "stale", "no-build"


def _sha(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _info(p: Path):
    if not p.exists():
        return None
    st = p.stat()
    return {"path": str(p), "bytes": st.st_size, "mtime": int(st.st_mtime), "sha256": _sha(p)}


def probe():
    """只读判定。返回 (status, detail)。"""
    src, dst = _info(SRC), _info(DST)
    if src is None:
        return NO_BUILD, {"src": None, "dst": dst}
    if dst is None:
        return STALE, {"src": src, "dst": None, "why": "assets 副本不存在"}
    if src["sha256"] == dst["sha256"]:
        return FRESH, {"src": src, "dst": dst}
    return STALE, {"src": src, "dst": dst, "why": "两侧 sha256 不同"}


def apply():
    """唯一拷贝实现：A 面 -> B 面。返回 (status, detail)。"""
    if not SRC.exists():
        return NO_BUILD, {"src": None, "dst": _info(DST)}
    DST.parent.mkdir(parents=True, exist_ok=True)
    before = _info(DST)
    shutil.copy2(SRC, DST)
    after = _info(DST)
    return FRESH, {"before": before, "after": after}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="lumen_api.js 副本同步 / 新鲜度判定")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--check", action="store_true", help="只比对，不写盘（默认）")
    g.add_argument("--apply", action="store_true", help="把构建产物拷成 assets 副本")
    ap.add_argument("--json", action="store_true", help="输出机器可读结果（供 check_paint / check_api 消费）")
    args = ap.parse_args(argv)

    status, detail = apply() if args.apply else probe()

    if args.json:
        print(json.dumps({"status": status, "op": "apply" if args.apply else "check",
                          "src": str(SRC), "dst": str(DST),
                          "detail": detail}, ensure_ascii=False))
    else:
        def tag(d, k="sha256"):
            return f"{d[k][:16]} {d['bytes']}B" if d else "不存在"
        if status == FRESH and args.apply:
            print(f"RESULT OK applied  {detail['after']['sha256'][:16]} {detail['after']['bytes']}B  -> {DST}")
        elif status == FRESH:
            print(f"RESULT OK {FRESH}  {detail['src']['sha256'][:16]} {detail['src']['bytes']}B  （两面同一份）")
        elif status == STALE:
            print(f"RESULT FAIL {STALE}  src={tag(detail.get('src'))}  dst={tag(detail.get('dst'))}")
            print(f"  原因：{detail.get('why')}")
            print("  修法：python tools/sync_api.py --apply   （或跑 python tools/gate.py，它的第一道会重建并拷贝）")
        else:
            print(f"RESULT SKIP {NO_BUILD}  缺少构建产物 {SRC}")
            print("  本轮没有观测到「两面是否同一份」——不算通过；先 `moon build --target js --release`")

    return {FRESH: 0, STALE: 3, NO_BUILD: 4}[status]


if __name__ == "__main__":
    sys.exit(main())
