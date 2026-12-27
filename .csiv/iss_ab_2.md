# D82 `mut_ab.py` v1 把「编译失败」记成 SURVIVED

## 事实

`mut_ab.py` v1 的判定只看 `moon test` 输出里的 `FAILED` 行：

```
red = RE_FAIL.findall(p.stdout + p.stderr)
verdict = "CAUGHT" if hit else ("RED-OTHER" if names else "SURVIVED")
```

编译不过时 `moon test` 根本没有 `Total tests:` 行，也没有 `FAILED` 行 → `names` 为空 →
判 `SURVIVED`（= 判据太弱）。第一轮 13 条里有 3 条 SURVIVED，其中 AB-11 就是这类假阴性。

## 修法（v2）

先看有没有 `Total tests:` 行：

```
total = re.search(r"Total tests: (\d+), passed: (\d+), failed: (\d+)", out)
if total is None: verdict = "BUILD-ERR"
```

BUILD-ERR 不算 CAUGHT，并打印前 4 行编译错误。

## 沉淀

- 变异脚本必须把「没跑到断言」与「断言通过」分开——这是 SKILL 定律 12③「工具上限不是结论」的
  同一个病：`skipped` / `checked: 0` 都要记「没看」，不是「通过」。
- 本段复跑：`cd .csiv && python mut_ab.py` → 15/15 CAUGHT（无 BUILD-ERR、无 SURVIVED）。
