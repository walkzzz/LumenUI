# D92：`度量.py` 的 `misplacedTimeInFoundAt` 名不副实

## 现象

`scripts/度量.py` 的 `derive_escape_rate()` 把「`found_phase` 为空、`found_at` 是合法时间戳」的条目
计进 `misplacedTimeInFoundAt`。本项目实测 19 条。

## 为什么是问题

`misplaced` 的字面意思是「把阶段标签塞进了 `found_at`」。而实际形态恰恰相反：
`found_at` 里是**规范的 ISO 时间戳**（126 条全部如此，一条都没错位），
这些条目缺的是 `found_phase`。真正该叫 `misplaced` 的形态（`found_at` 里写着 `pre-release`）本项目为 0 条。

名字与实际相反的直接代价：看到 `misplacedTimeInFoundAt: 19` 的人会去查「哪 19 条把阶段写错位了」，
而答案是「没有，是 19 条没写阶段」。M2-AF 的审计脚本第一版就是照这个名字去找错位条目的，白跑一趟。

## 建议

`misplacedTimeInFoundAt` → `unphased`（或 `missingPhaseWithTime`）。
字段名是下游脚本的读接口，改名要带一版兼容期（新旧字段同时输出）。

## 为什么不在 M2-AF 顺手改

改技能要单独一轮回归（`度量.py` 被 `成熟度.py` / `巡检.py` / 复盘脚本共用），
且与 D76 的实质（错标）无关。本项目侧已经在 `tools/check_phase.py` 的输出里统一用 `unphased` 措辞。
