#!/usr/bin/env bash
# M2-P 覆盖率两段 + merge + 变更 diff（沿用 M2-N/M2-O 手法）
set -u
cd /d/forMoonbit365/LumenUI/probe/lumen-moon || exit 1
rm -f _build/moonbit_coverage_*.txt
moon test --enable-coverage > /dev/null 2>&1
echo "lib test rc=$?"
moon coverage report -f cobertura -o /d/forMoonbit365/LumenUI/.csiv/cov_lib.xml 2>&1 | tail -2
rm -f _build/moonbit_coverage_*.txt
moon test -p walkzzz/lumen-moon/cmd/api --enable-coverage > /dev/null 2>&1
echo "api test rc=$?"
moon coverage report -f cobertura -o /d/forMoonbit365/LumenUI/.csiv/cov_api.xml 2>&1 | tail -2
cd /d/forMoonbit365/LumenUI || exit 1
python tools/merge_coverage.py -o .csiv/coverage.xml .csiv/cov_lib.xml .csiv/cov_api.xml
# M2-P 的改动面：库（frac_of/Box.frac/with_values）、契约、schema、门禁脚本、两侧绘制
git add -A -N > /dev/null 2>&1
git diff HEAD -- probe/ tools/ schema/ assets/render/lumen_canvas.js > .csiv/changes_m2p.diff
wc -l .csiv/changes_m2p.diff
