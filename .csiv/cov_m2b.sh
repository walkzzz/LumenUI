set -u
cd /d/forMoonbit365/LumenUI/probe/lumen-moon
# 关键：每段之前先清掉旧计数文件，否则 counter length mismatch 会被静默吞掉（E23）
rm -f _build/moonbit_coverage_*.txt
moon test --enable-coverage > /dev/null 2>&1
echo "lib test rc=$?"
moon coverage report -f cobertura -o /d/forMoonbit365/LumenUI/.csiv/cov_lib.xml 2>&1 | tail -3
rm -f _build/moonbit_coverage_*.txt
moon test -p walkzzz/lumen-moon/cmd/api --enable-coverage > /dev/null 2>&1
echo "api test rc=$?"
moon coverage report -f cobertura -o /d/forMoonbit365/LumenUI/.csiv/cov_api.xml 2>&1 | tail -3
cd /d/forMoonbit365/LumenUI
python3 tools/merge_coverage.py -o .csiv/coverage.xml .csiv/cov_lib.xml .csiv/cov_api.xml
