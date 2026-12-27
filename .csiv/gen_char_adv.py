# -*- coding: utf-8 -*-
"""M2-AH：生成**逐字符字宽表** `tools/char_adv.json`（两侧共用的唯一一份事实）。

为什么不再用「半角 0.55、全角 1.0」两档：实测（`.csiv/exp_adv.py`）同一字号下
`i` 是 0.278em、`m` 是 0.937em、`W` 是 1.018em —— 一个系数不可能同时覆盖三者：
按 0.55 算，「500ml」的 `ml` 会被低估 30%（→ 判「装得下」而溢出）；
按 0.94 算，`l` 被高估 3.4 倍（→ 明明装得下却不画）。**只有逐字符表能同时对。**

口径：
  k(c) = max over sizes of ( max(advC, advP) / size )，向上取到 0.001
  tw(s, px) = ceil( Σ k(c) × px )
两端 advance 都取过，所以 `tw >= 任一端 advance` 恒成立（这是 P100/P101 的不变量）。
CJK（>= U+2E80）用 1.000：实测全角类 kMax 恰为 1.0000，等于与字号相等。
未收录的可打印 ASCII 一律按 0.620（保守），并计数报警——表漏了字要看得见。

用法：python .csiv/gen_char_adv.py [--write]
"""
import io
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "tools"))
import exp_adv  # noqa: E402

OUT = os.path.join(ROOT, "tools", "char_adv.json")


def build():
    chars = [chr(i) for i in range(32, 127)]
    got = exp_adv.adv_canvas(chars=chars)
    adv = {(c, sz): w for c, sz, w in got["rows"]}
    table, missing = {}, []
    for c in chars:
        ks = []
        for sz in exp_adv.SIZES:
            if (c, sz) not in adv:
                missing.append((c, sz))
                continue
            ac = adv[(c, sz)]
            ap = float(exp_adv.font(sz).getlength(c))
            ks.append(max(ac, ap) / sz)
        if not ks:
            continue
        table[c] = math.ceil(max(ks) * 1000) / 1000
    return got["FONT"], table, missing


def main():
    fontstr, table, missing = build()
    print("字体串：%s" % fontstr)
    print("表项 %d / 可打印 ASCII 95；缺测 %d" % (len(table), len(missing)))
    if missing:
        print("  缺测：%s" % (missing[:10],))
    ks = sorted(table.items(), key=lambda kv: -kv[1])
    print("最宽 5 项：%s" % (ks[:5],))
    print("最窄 5 项：%s" % (ks[-5:],))
    # 三条自检：全角不被 ASCII 覆盖、空格最窄、数字在 0.55~0.62
    assert " " in table and table[" "] < 0.4, table.get(" ")
    assert 0.55 <= table["0"] <= 0.62, table["0"]
    assert table["W"] >= 1.0 and table["i"] <= 0.35, (table["W"], table["i"])

    if "--write" in sys.argv:
        doc = {
            "_what": "canvas 与 Pillow 两侧共用的逐字符字宽表（M2-AH）。"
                     "k(c) = max over sizes of max(advC, advP)/size，向上取 0.001。"
                     "tabs_text_w / tabsTextW 都读这一份，P100 钉住两侧逐项相等。",
            "_font": fontstr,
            "_sizes": exp_adv.SIZES,
            "_fallback": {"cjk": 1.0, "other": 0.62},
            "k": table,
        }
        with io.open(OUT, "w", encoding="utf-8", newline="\n") as f:
            json.dump(doc, f, ensure_ascii=False, indent=1, sort_keys=True)
            f.write("\n")
        print("已写 %s（%d B）" % (OUT, os.path.getsize(OUT)))
        js = json.dumps(table, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        print("\nJS 字面量（%d B）：\n%s" % (len(js), js[:300] + ("…" if len(js) > 300 else "")))
    else:
        print("（未写盘；加 --write）")


if __name__ == "__main__":
    main()
