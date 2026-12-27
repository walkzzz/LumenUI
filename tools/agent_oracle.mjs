#!/usr/bin/env node
// M2-AO：判据侧的「直调」oracle——绕过 MCP 面，直接调 MoonBit 产物。
//
// 为什么要有它：A3 要判「MCP 返回的盒表与直调一致」。如果 oracle 也走 MCP，
// 那就是拿自己跟自己比（两个都错也全绿）。所以这里**只** vm 加载 api.js，
// 与 MCP server 共享同一份产物、但不共享任何代码路径。
//
// 用法：
//   node tools/agent_oracle.mjs layout <index>      语料第 index 屏的盒 id 序列
//   node tools/agent_oracle.mjs md    <file>        lumen_markdown(文件内容)
//   node tools/agent_oracle.mjs mm    <file>        lumen_mermaid(文件内容)
//   node tools/agent_oracle.mjs chart <file>        lumen_chart(文件内容)
import vm from 'node:vm';
import { readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const here = dirname(fileURLToPath(import.meta.url));
const root = join(here, '..');
const apiPath = join(root, 'probe', 'lumen-moon', '_build', 'js', 'release', 'build', 'cmd', 'api', 'api.js');
vm.runInThisContext(readFileSync(apiPath, 'utf8'), { filename: apiPath });

const [cmd, arg] = process.argv.slice(2);
const out = (o) => process.stdout.write(JSON.stringify(o) + '\n');

if (cmd === 'layout') {
  const corpus = JSON.parse(globalThis.lumen_corpus());
  const i = Number(arg || 0);
  const s = corpus[i];
  const r = JSON.parse(globalThis.lumen_layout(s.source));
  // lumen_layout 返回的是**盒数组本身**（不是 {boxes}）；lumen_render 才是 {boxes, diags}。
  // 两种都接住，免得换实现时这里先炸。
  const boxes = Array.isArray(r) ? r : (r.boxes || []);
  out({ name: s.name, n: boxes.length, ids: boxes.map((b) => b.id) });
} else if (cmd === 'src') {
  const corpus = JSON.parse(globalThis.lumen_corpus());
  out({ name: corpus[Number(arg || 0)].name, source: corpus[Number(arg || 0)].source });
} else if (cmd === 'md') {
  out(JSON.parse(globalThis.lumen_markdown(readFileSync(arg, 'utf8'))));
} else if (cmd === 'mm') {
  out(JSON.parse(globalThis.lumen_mermaid(readFileSync(arg, 'utf8'))));
} else if (cmd === 'chart') {
  out(JSON.parse(globalThis.lumen_chart(readFileSync(arg, 'utf8'))));
} else {
  process.stderr.write('未知命令：' + cmd + '\n');
  process.exit(2);
}
