// Playground：把「一段 DSL 文本」交给 MoonBit，拿回盒表与诊断。
// 这条路径是 M1-A 的核心证明——页面不再依赖任何预生成结果，输入什么就算什么。
(function () {
  const ta = document.getElementById('src');
  const diag = document.getElementById('diag');
  const grid = document.getElementById('grid');
  const stats = document.getElementById('stats');
  const btn = (id) => document.getElementById(id);

  if (typeof window.lumen_layout !== 'function') {
    diag.textContent = 'lumen_api.js 未加载：window.lumen_layout 不存在';
    return;
  }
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
    const chk = JSON.parse(window.lumen_check(src));
    const boxes = JSON.parse(window.lumen_layout(src));
    const ms = performance.now() - t0;

    const lines = [`闸门 mounted ${chk.mounted} · rejected ${chk.rejected} · deferred ${chk.deferred}`];
    for (const d of chk.diags) lines.push(`  [${d.code}] 行 ${d.line} ${d.msg}`);
    diag.textContent = lines.join('\n');
    diag.className = chk.rejected > 0 ? 'bad' : '';

    grid.innerHTML = '';
    if (!boxes.length) {
      stats.textContent = `0 盒：所有行都被闸门拒绝，没有可布局的根。MoonBit 用时 ${ms.toFixed(1)}ms`;
      document.title = 'Lumen Playground · 0 盒';
      return;
    }
    const r = window.LumenCanvas.mount([{ screen: corpus[idx].name, boxes }], 'grid', 'stats');
    stats.textContent += ` · MoonBit ${ms.toFixed(1)}ms · 越界 ${r.over}`;
    document.title = `Lumen Playground · ${boxes.length} 盒 · ${ms.toFixed(1)}ms`;
  }

  btn('run').addEventListener('click', render);
  btn('prev').addEventListener('click', () => show(idx - 1));
  btn('next').addEventListener('click', () => show(idx + 1));
  btn('reset').addEventListener('click', () => show(idx));

  // 支持 play.html#07_error 直接打开某一屏（截图取证与分享都用得上）
  const h = decodeURIComponent(location.hash.slice(1));
  const hit = h ? corpus.findIndex((c) => c.name === h) : -1;
  show(hit >= 0 ? hit : 0);
  window.__PLAY = { render, show, state: () => ({ idx, boxes: grid.querySelectorAll('canvas').length }) };
})();
