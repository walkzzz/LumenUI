// 在线路径（M1-B）：一次调用 lumen_render 拿齐「版本 + 几何 + 诊断」。
// 页面不再两次跨界，也不再猜输出；版本号直接显示在统计行，肉眼可核。
(function () {
  const mount = () => {
    const stats = document.getElementById('stats');
    if (typeof window.lumen_render !== 'function') {
      stats.textContent = 'lumen_api.js 没有加载成功：window.lumen_render 不存在（检查产物是否已构建并拷入）';
      return;
    }
    const ver = window.lumen_version();
    const t0 = performance.now();
    const corpus = JSON.parse(window.lumen_corpus());
    const docs = corpus.map((c) => {
      const r = JSON.parse(window.lumen_render(c.source));
      return { screen: c.name, boxes: r.boxes, rejected: r.rejected };
    });
    const layoutMs = performance.now() - t0;

    const r = window.LumenCanvas.mount(docs);
    const b = window.LumenCanvas.bench(docs, 200);
    const line = b.quantized
      ? `绘制 200 次共 ${b.total.toFixed(1)}ms（低于时钟精度，不可当帧率）`
      : `绘制 200 次共 ${b.total.toFixed(1)}ms ≈ ${b.perScreen.toFixed(3)}ms/屏（未含上屏合成）`;
    const rejected = docs.reduce((a, d) => a + d.rejected, 0);
    stats.textContent +=
      ` · API ${ver} · 布局来源 MoonBit(lumen_render 一次调用)` +
      ` · 现算 ${docs.length} 屏 ${layoutMs.toFixed(1)}ms（拒绝行 ${rejected}）` +
      ` · 绘制 Canvas2D · 越界 ${r.over} · ${line}`;
    document.title = `Lumen LIVE ${r.screens} 屏 · API ${ver} · 越界 ${r.over}`;

    // M1-C：命中测试接上——点哪一屏就问哪一屏，几何与命中同源（都是 MoonBit 算的）。
    document.querySelectorAll('canvas').forEach((cv, i) => {
      cv.addEventListener('click', (ev) => {
        const rect = cv.getBoundingClientRect();
        const x = Math.round((ev.clientX - rect.left) / rect.width * cv.width);
        const y = Math.round((ev.clientY - rect.top) / rect.height * cv.height);
        const h = JSON.parse(window.lumen_hittest(corpus[i].source, x, y));
        stats.dataset.hit = h.id;
        stats.textContent = stats.textContent.replace(/ · 命中 .*$/, '') +
          (h.hit ? ` · 命中 ${h.id}（${h.kind}）冒泡 ${h.path.join('→')}` : ` · 命中 无（${x},${y}）`);
      });
    });
  };
  mount();
})();

