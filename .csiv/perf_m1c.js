// M1-C 性能对照：单趟（lumen_render）vs 旧式两趟（lumen_check + lumen_layout 各解析一遍）。
const fs = require('fs');
const vm = require('vm');
vm.runInThisContext(fs.readFileSync('probe/lumen-moon/_build/js/release/build/cmd/api/api.js', 'utf8'));
const corpus = JSON.parse(globalThis.lumen_corpus());

function bench(fn, rounds) {
  fn(); // 预热
  const t0 = process.hrtime.bigint();
  for (let i = 0; i < rounds; i++) fn();
  return Number(process.hrtime.bigint() - t0) / 1e6 / rounds;
}

const one = bench(() => { for (const c of corpus) globalThis.lumen_render(c.source); }, 40);
const two = bench(() => {
  for (const c of corpus) { globalThis.lumen_check(c.source); globalThis.lumen_layout(c.source); }
}, 40);
const hit = bench(() => { for (const c of corpus) globalThis.lumen_hittest(c.source, 100, 60); }, 40);

console.log(`单趟 lumen_render  8 屏: ${one.toFixed(2)} ms/轮`);
console.log(`两趟 check+layout  8 屏: ${two.toFixed(2)} ms/轮`);
console.log(`省下: ${(two - one).toFixed(2)} ms/轮 (${((1 - one / two) * 100).toFixed(1)}%)`);
console.log(`lumen_hittest      8 屏: ${hit.toFixed(2)} ms/轮`);
