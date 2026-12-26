// Playground（M1-B/C/D）：一次 lumen_render 拿几何；点击走 lumen_dispatch，
// 由 MoonBit 决定「谁处理、执行什么、状态变成什么、新几何是什么」，页面只画。
(function () {
  const ta = document.getElementById('src');
  const diag = document.getElementById('diag');
  const grid = document.getElementById('grid');
  const stats = document.getElementById('stats');
  const btn = (id) => document.getElementById(id);

  if (typeof window.lumen_render !== 'function' || typeof window.lumen_dispatch !== 'function') {
    diag.textContent = 'lumen_api.js 未加载或版本过旧：缺 lumen_render / lumen_dispatch';
    return;
  }
  const ver = window.lumen_version();
  const corpus = JSON.parse(window.lumen_corpus());
  let idx = 0;
  let state = '';

  function paint(r, ms) {
    const head = r.mounted === null
      ? `API ${r.version || ver} · dispatch 回包（几何来自执行后重排，不重复跑闸门）`
      : `API ${r.version || ver} · 闸门 mounted ${r.mounted} · rejected ${r.rejected} · deferred ${r.deferred}`;
    const lines = [head];
    for (const d of r.diags || []) lines.push(`  [${d.code}] 行 ${d.line} ${d.msg}`);
    diag.textContent = lines.join('\n');
    diag.className = r.rejected > 0 ? 'bad' : '';

    grid.innerHTML = '';
    if (!r.boxes.length) {
      stats.textContent = `0 盒：没有可布局的根。MoonBit 用时 ${ms.toFixed(1)}ms`;
      return;
    }
    const m = window.LumenCanvas.mount([{ screen: corpus[idx].name, boxes: r.boxes }], 'grid', 'stats');
    stats.textContent += ` · ${ms.toFixed(1)}ms · 越界 ${m.over} · state=${state || '(空)'}`;
    document.title = `Lumen Playground · ${r.boxes.length} 盒 · API ${ver}`;
  }

  function render() {
    state = '';
    const t0 = performance.now();
    const r = JSON.parse(window.lumen_render(ta.value));
    paint(r, performance.now() - t0);
  }

  function tap(x, y) {
    const t0 = performance.now();
    const d = JSON.parse(window.lumen_dispatch(ta.value, state, x, y));
    const ms = performance.now() - t0;
    state = d.state;
    const line = d.hit
      ? `[tap ${x},${y}] 命中 ${d.id} → 处理者 ${d.handler || '无'} · 动作 ${d.action || '无'} · 执行 ${d.handled ? '是' : '否'} · 状态 ${d.state || '(空)'}`
      : `[tap ${x},${y}] 没命中任何盒 · 状态不变`;
    const r = { version: ver, mounted: null, rejected: null, deferred: null, diags: [], boxes: d.boxes };
    paint(r, ms);
    diag.textContent += `\n${line}`;
    window.__LAST_DISPATCH = d;
    return d;
  }

  document.getElementById('grid').addEventListener('click', (ev) => {
    const c = document.querySelector('#grid canvas');
    if (!c) return;
    const rect = c.getBoundingClientRect();
    tap(
      Math.round((ev.clientX - rect.left) / rect.width * c.width),
      Math.round((ev.clientY - rect.top) / rect.height * c.height),
    );
  });

  function show(i) {
    idx = (i + corpus.length) % corpus.length;
    ta.value = corpus[idx].source;
    render();
  }

  btn('run').addEventListener('click', render);
  btn('prev').addEventListener('click', () => show(idx - 1));
  btn('next').addEventListener('click', () => show(idx + 1));
  btn('reset').addEventListener('click', () => show(idx));

  const h = decodeURIComponent(location.hash.slice(1));
  const hit = h ? corpus.findIndex((c) => c.name === h) : -1;
  show(hit >= 0 ? hit : 0);

  // play.html?tap=236,83 用脚本复现一次点击（无头截图也留得下证据）
  const q = new URLSearchParams(location.search).get('tap');
  if (q) {
    const [x, y] = q.split(',').map(Number);
    tap(x, y);
  }
  window.__PLAY = { render, show, tap, version: ver };
})();

