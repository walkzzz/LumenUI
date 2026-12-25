#!/bin/bash
set -u
S="/c/Users/Administrator/AppData/Local/Doubao/User Data/Default/.doubao/agent_mode/workspace/.user_skills/controlled-sdd-tdd-cybernetics-engineering"
P="/d/forMoonbit365/LumenUI"
export CSIV_FOUND_AT=pre-release

# 1) 记账：moon test 默认不收集 foreign_library 包测试，造成「全绿但漏测」
python3 "$S/scripts/记录问题.py" "$P" major M1-A \
  "moon test 默认不收集 foreign_library 包的测试，cmd/api 的 A01-A04 静默漏跑" \
  "probe/lumen-moon/cmd/api/moon.pkg" \
  "实测：cmd/api 声明 pkgtype(kind: foreign_library) 后，默认 moon test 报 'Total tests: 42, passed: 42'，而 cmd/api 内 4 个用例从未执行（需 moon test -p walkzzz/lumen-moon/cmd/api 才收集）。后果有二：①「全绿」掩盖未测；② 变更覆盖率 cΔ 只有 0.2143（api.mbt 新增行无覆盖）。补跑后 46/46，cΔ 升至 0.9048。"
python3 "$S/scripts/关闭问题.py" "$P" --match "静默漏跑" \
  --resolution "新增门禁 tools/check_tests.py：默认包集 0 失败且用例数≥48 基线、cmd/api 必须能被 -p 跑起且≥4、含测试的包全部登记；正反双向验证（临时摘掉 api_wbtest.mbt 时 rc=2，恢复后 rc=0）。覆盖率流程固化为「moon test --enable-coverage + moon test -p cmd/api --enable-coverage」，见 .csiv/cov_m1a3.sh"

# 2) 文档：把这条陷阱与 cΔ 数字写进规格卡与判据
cat >> "docs/规格卡-M1-A-导出函数.md" <<'MD'

## 九、测试收集陷阱（本轮最重要的发现之一）

`cmd/api` 声明 `pkgtype(kind: "foreign_library")` 后，**默认 `moon test` 不收集它的测试**：

```
$ moon test
Total tests: 42, passed: 42, failed: 0      ← 当时对外报的"全绿"
$ moon test -p walkzzz/lumen-moon/cmd/api
Total tests: 4, passed: 4, failed: 0        ← A01–A04 其实从没跑过
```

这条陷阱有两层伤害：
1. **「全绿」掩盖了未测**：A01–A04 断言的是导出函数的契约（JSON 盒数、错误码、语料换行转义），
   恰恰是最该测的地方，却是唯一没跑的地方；
2. **变更覆盖率被系统性低估**：`cΔ` 只有 **0.2143**，因为 `api.mbt` 的新增行一条都没被执行。
   补跑后同一变更集升到 **0.9048**（38/42 可判语句），跨过 0.6 阈值——这说明此前的低分
   不是「代码没测」，而是「测试没跑」。

处置（定律 7：只修代码 = 白修）→ 门禁 `tools\check_tests.py`：

| 规则 | 判定 |
|---|---|
| 默认包集 | 0 失败，且用例数 ≥ 46（低于基线即报「用例被删或包被漏收集」） |
| `cmd/api` | 必须能被 `-p` 跑起且 ≥ 4 个用例 |
| 登记完整性 | 仓库内所有含 `*_test.mbt`/`*_wbtest.mbt` 的包都必须在检查表里（排除 `.mooncakes` 与 `_build`） |

正反双向实测：正常 `rc=0`；临时把 `api_wbtest.mbt` 改名后
`FAIL 默认包集只有 42 个用例，低于基线 46` + `FAIL cmd/api 只有 0 个用例`，`rc=2`。

覆盖率口径也随之固化（`.csiv/cov_m1a3.sh`）：
`moon test --enable-coverage` + `moon test -p walkzzz/lumen-moon/cmd/api --enable-coverage`
→ `moon coverage report -f cobertura -o .csiv/coverage.xml`（`-o` 不能省，否则 stdout 为空）。
变更集用 `git diff <上一提交>..HEAD` 固定，避免「已提交所以 diff 为空、cΔ 不可测」。
MD

cat >> "docs/准出判据.md" <<'MD'

| E11 | 测试必须真跑 | `python tools\check_tests.py` 输出 `rc=0` 且用例数 ≥46 | 反向验证：摘掉 `api_wbtest.mbt` 须 `rc=2` |
MD

echo "---- 台账 ----"
python3 - <<'PY'
import json, collections
d = json.load(open('D:/forMoonbit365/LumenUI/.csiv/issues.json'))
items = d['issues'] if isinstance(d, dict) else d
print('total', len(items), dict(collections.Counter(i.get('status') for i in items)))
for i in items:
    if i.get('status') != 'closed':
        print('OPEN', i.get('severity'), i.get('stage'), (i.get('summary') or '')[:56])
PY
