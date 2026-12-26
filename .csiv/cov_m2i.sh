#!/usr/bin/env bash
# M2-H 覆盖率两段 + merge + 变更 diff（复用 M2-F 手法：库段与 api 段分开跑再合并）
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
# M2-H 的改动面：库、API 壳、契约、门禁脚本、绘制层
git diff HEAD -- probe/ tools/ schema/ assets/render/lumen_canvas.js > .csiv/changes_m2i.diff
wc -l .csiv/changes_m2i.diff
