# 观测侧：`--dump-dom` 的 HTML 实体未还原，导致 `&` `<` `>` 静默漏测

**阶段**：M2-AH（pre-release）
**严重度**：minor（观测侧，不产生错误结论，但让「95 项全测」变成「92 项 + 3 项以为测了」）
**状态**：已修（同一轮内）

## 怎么发现的

生成逐字符字宽表时，第一跑报「表项 92 / 可打印 ASCII 95；缺测 24」——
缺测列表里反复出现 `&` `<` 三个字符的所有字号。

## 根因

`tools/canvas_kind.py` / `.csiv/exp_adv.py` 都靠 `chrome --dump-dom` 取探针页里
`<pre id="px">` 的 JSON 文本。`--dump-dom` 输出的是**HTML 序列化**结果，
`&` `<` `>` `"` 会被写成 `&amp;` `&lt;` `&gt;` `&quot;`。

于是 JSON 里的键 `"&"` 到了 DOM 里变成 `"&amp;"`，`json.loads` 照常成功（键名合法），
只是**查 `&` 永远查不到**。不报错、不告警，只是表里少三个字符。

## 修法

两处解析都先 `html.unescape(body)` 再 `json.loads`：

- `tools/canvas_kind.py`：`from html import unescape as html_unescape`，
  `obj = json.loads(html_unescape(body))`
- `.csiv/exp_adv.py`：同形（局部 `import html as _html`）

## 证据

修前：`表项 92 / 可打印 ASCII 95；缺测 24`（`&` `<` `>` 各 8 个字号）。
修后：`表项 95 / 可打印 ASCII 95；缺测 0`，且 `P100 两侧字宽表逐项同源（95 项 vs 95 项；差异 无）`。

## 教训

**「解析成功」不等于「取到了」**。JSON 解析对键名是盲的——键错了它照样返回一个合法对象，
少的那三个字符只会表现成「查表回落」。这类缺口只有在**有明确的期望条目数**时才暴露，
所以字宽表生成器里写了 `表项 N / 95` 与三条断言（空格最窄、数字在 0.55–0.62、W ≥ 1.0）。
若只打印「生成成功」，这个坑会一直留到某天有人写 `A&B` 才发现。
