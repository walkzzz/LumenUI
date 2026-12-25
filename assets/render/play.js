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

  // 支持 play.html#07_error 直接打开某一屏（截图取证与分享都用得上）
  const h = decodeURIComponent(location.hash.slice(1));
  const hit = h ? corpus.findIndex((c) => c.name === h) : -1;
  show(hit >= 0 ? hit : 0);
  window.__PLAY = { render, show, version: ver };
})();
