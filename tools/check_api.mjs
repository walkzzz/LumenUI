// M1-A 门禁：验证 `cmd/api` 的 js 导出是真调用面，而不是「跑一遍就完」。
// 三件事必须成立：
//   1. lumen_corpus() 能给出 8 屏原文；
//   2. lumen_layout(src) 的结果与 native 后端落的 layout_*.json 逐字段一致（不是「看着差不多」）；
//   3. lumen_check 对坏源码必须报出 rejected>0（否则闸门形同虚设）。
import { readFileSync, readdirSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';
import vm from 'node:vm';

const here = dirname(fileURLToPath(import.meta.url));
const root = join(here, '..');
const apiPath = join(root, 'probe', 'lumen-moon', '_build', 'js', 'release', 'build', 'cmd', 'api', 'api.js');
const renderDir = join(root, 'assets', 'render');

// 产物是 iife 格式（format=iife，导出挂 globalThis），所以不能用 import()：
// 在 node 里按「普通脚本」执行它，然后从 globalThis 取函数——这与浏览器的加载方式一致。
vm.runInThisContext(readFileSync(apiPath, 'utf8'), { filename: apiPath });
const { lumen_corpus, lumen_layout, lumen_check } = globalThis;
if (typeof lumen_corpus !== 'function' || typeof lumen_layout !== 'function' || typeof lumen_check !== 'function') {
  console.log('FAIL api.js 没有导出 lumen_corpus/lumen_layout/lumen_check（检查 moon.pkg 的 exports 或 format）');
  process.exit(3);
}
console.log('PASS 导出符号齐全（iife → globalThis）');

let fail = 0;
const ok = (m) => console.log('PASS ' + m);
const bad = (m) => { fail++; console.log('FAIL ' + m); };

// 1) 语料
const corpus = JSON.parse(lumen_corpus());
corpus.length === 8 ? ok(`corpus 8 屏`) : bad(`corpus 期望 8 屏，实得 ${corpus.length}`);

// 2) 逐屏与 native 落盘结果对齐
const nativeFiles = readdirSync(renderDir).filter((f) => /^layout_\d+_.*\.json$/.test(f)).sort();
let boxesTotal = 0;
for (const f of nativeFiles) {
  const native = JSON.parse(readFileSync(join(renderDir, f), 'utf8'));
  const hit = corpus.find((c) => c.name === native.screen || f.includes(c.name));
  if (!hit) { bad(`${f}: 语料里找不到对应屏`); continue; }
  const got = JSON.parse(lumen_layout(hit.source));
  boxesTotal += got.length;
  const same = got.length === native.boxes.length && got.every((b, i) => {
    const n = native.boxes[i];
    return b.id === n.id && b.kind === n.kind && b.x === n.x && b.y === n.y &&
           b.w === n.w && b.h === n.h && b.depth === n.depth && b.label === n.label;
  });
  same ? ok(`${native.screen}: ${got.length} 盒与 native 逐字段一致`)
       : bad(`${native.screen}: js 与 native 不一致（js ${got.length} 盒 / native ${native.boxes.length} 盒）`);
}
console.log(`TOTAL 屏=${nativeFiles.length} 盒=${boxesTotal}`);

// 3) 坏源码必须被闸门拦住（用真正会红的两类：未知组件 E1c、括号不闭合 E0）
const unknownType = JSON.parse(lumen_check('Frobnicate { id: "x", parent_id: "root" }'));
unknownType.rejected > 0 && unknownType.diags.some((d) => d.code === 'E1c')
  ? ok(`未知组件被拒（E1c）`)
  : bad(`未知组件没有被拒：${JSON.stringify(unknownType)}`);

const unterminated = JSON.parse(lumen_check('Text { id: "x", parent_id: "root"'));
unterminated.rejected > 0 && unterminated.diags.some((d) => d.code === 'E0')
  ? ok(`括号不闭合被拒（E0）`)
  : bad(`不闭合源码没有被拒：${JSON.stringify(unterminated)}`);

const good1 = JSON.parse(lumen_check(corpus[0].source));
good1.rejected === 0 ? ok(`好源码零拒绝（mounted=${good1.mounted}）`)
                     : bad(`好源码被误拒（rejected=${good1.rejected}）`);

// 4) 逐行闸门统计必须对上 P8 的口径（62/63）
let lines = 0, passed = 0, failed = 0;
for (const c of corpus) {
  for (const line of c.source.split('\n')) {
    if (!line) continue;
    lines++;
    const r = JSON.parse(lumen_check(line));
    r.rejected === 0 ? passed++ : failed++;
  }
}
(lines === 63 && passed === 62 && failed === 1)
  ? ok(`逐行闸门 62/63（行数 ${lines}）与 P8 一致`)
  : bad(`逐行闸门期望 62/63 共 63 行，实得 ${passed}/${lines} 行通过`);

console.log(fail === 0 ? 'RESULT OK' : `RESULT FAIL errors=${fail}`);
process.exit(fail === 0 ? 0 : 2);
