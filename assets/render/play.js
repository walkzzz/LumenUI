// Playground（M1-B）：一次 lumen_render 拿齐几何+诊断+版本。
// 这条路径是「一段 DSL 文本 → 一屏」的最小闭环：输入什么就算什么，没有预生成结果。
(function () {
  const ta = document.getElementById('src');
  const diag = document.getElementById('diag');
  const grid = document.getElementById('grid');
  const stats = document.getElementById('stats');
  const btn = (id) => document.getElementById(id);

  if (typeof window.lumen_render !== 'function') {
    diag.textContent = 'lumen_api.js 未加载：window.lumen_render 不存在';
    return;
  }
  const ver = window.lumen_version();
  const corpus = JSON.parse(window.lumen_corpus());
  let idx = 0;

  function show(i) {
    idx = (i + corpus.length) % corpus.length;
    ta.value = corpus[idx].source;
    render();
  }

  function render() {
    const src = ta.value;
    const t0 = performance.now();
    const r = JSON.parse(window.lumen_render(src));
    const ms = performance.now() - t0;

    const lines = [
      `API ${r.version} · 闸门 mounted ${r.mounted} · rejected ${r.rejected} · deferred ${r.deferred}`,
    ];
    for (const d of r.diags) lines.push(`  [${d.code}] 行 ${d.line} ${d.msg}`);
    diag.textContent = lines.join('\n');
    diag.className = r.rejected > 0 ? 'bad' : '';

    grid.innerHTML = '';
    if (!r.boxes.length) {
      stats.textContent = `0 盒：所有行都被闸门拒绝，没有可布局的根。MoonBit 用时 ${ms.toFixed(1)}ms`;
      document.title = 'Lumen Playground · 0 盒';
      return;
    }
    const m = window.LumenCanvas.mount([{ screen: corpus[idx].name, boxes: r.boxes }], 'grid', 'stats');
    stats.textContent += ` · 一次调用 ${ms.toFixed(1)}ms · 越界 ${m.over}`;
    document.title = `Lumen Playground · ${r.boxes.length} 盒 · API ${r.version}`;
  }

  btn('run').addEventListener('click', render);
  btn('prev').addEventListener('click', () => show(idx - 1));
  btn('next').addEventListener('click', () => show(idx + 1));
  btn('reset').addEventListener('click', () => show(idx));

  // M1-C：点一下就问 MoonBit 命中了哪个盒（含冒泡链），页面自己不算几何。
  const cv = document.querySelector('#grid canvas');
  function onClick(ev) {
    if (!cv) return;
    const rect = cv.getBoundingClientRect();
    const x = Math.round((ev.clientX - rect.left) / rect.width * cv.width);
    const y = Math.round((ev.clientY - rect.top) / rect.height * cv.height);
    const h = JSON.parse(window.lumen_hittest(ta.value, x, y));
    const line = h.hit
      ? `命中 ${h.id}（${h.kind}, depth ${h.depth}）· 冒泡链 ${h.path.join(' → ')}`
      : `(${x},${y}) 没命中任何盒 · 冒泡链为空`;
    diag.textContent += `\n[click ${x},${y}] ${line}`;
    window.__LAST_HIT = h;
  }
  document.getElementById('grid').addEventListener('click', onClick);

  // 支持 play.html#07_error 直接打开某一屏（截图取证与分享都用得上）
  const h = decodeURIComponent(location.hash.slice(1));
  const hit = h ? corpus.findIndex((c) => c.name === h) : -1;
  show(hit >= 0 ? hit : 0);

  // 支持 play.html?hit=200,80 用脚本复现一次点击（无头截图也留得下证据）
  const q = new URLSearchParams(location.search).get('hit');
  if (q) {
    const [x, y] = q.split(',').map(Number);
    const r = JSON.parse(window.lumen_hittest(ta.value, x, y));
    diag.textContent += r.hit
      ? `\n[click ${x},${y}] 命中 ${r.id}（${r.kind}, depth ${r.depth}）· 冒泡链 ${r.path.join(' → ')}`
      : `\n[click ${x},${y}] 没命中任何盒 · 冒泡链为空`;
  }
  window.__PLAY = { render, show, version: ver };
})();
