#!/usr/bin/env bash
set -u
cd /d/forMoonbit365/LumenUI/probe/lumen-moon
rm -f _build/moonbit_coverage_*.txt
moon test --enable-coverage > /dev/null 2>&1
echo "lib test rc=$?"
moon coverage report -f cobertura -o /d/forMoonbit365/LumenUI/.csiv/cov_lib.xml 2>&1 | tail -2
rm -f _build/moonbit_coverage_*.txt
moon test -p walkzzz/lumen-moon/cmd/api --enable-coverage > /dev/null 2>&1
echo "api test rc=$?"
moon coverage report -f cobertura -o /d/forMoonbit365/LumenUI/.csiv/cov_api.xml 2>&1 | tail -2
cd /d/forMoonbit365/LumenUI
python tools/merge_coverage.py -o .csiv/coverage.xml .csiv/cov_lib.xml .csiv/cov_api.xml
git diff HEAD -- probe/ tools/ docs/ > .csiv/changes_m2d.diff
wc -l .csiv/changes_m2d.diff
git status --porcelain | head -30
