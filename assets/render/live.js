// 在线路径（M1-A）：通过 MoonBit 的 iife 导出函数现算布局。
// 与 M0-D 的差别：不再劫持 console.log 去猜输出，而是直接调用
//   window.lumen_corpus() -> [{"name","source"}]
//   window.lumen_layout(source) -> 盒表 JSON
(function () {
  const mount = () => {
    if (typeof window.lumen_layout !== 'function') {
      document.getElementById('stats').textContent =
        'lumen_api.js 没有加载成功：window.lumen_layout 不存在（检查文件是否已构建并拷入）';
      return;
    }
    const t0 = performance.now();
    const corpus = JSON.parse(window.lumen_corpus());
    const docs = corpus.map((c) => ({
      screen: c.name,
      boxes: JSON.parse(window.lumen_layout(c.source)),
    }));
    const layoutMs = performance.now() - t0;

    const r = window.LumenCanvas.mount(docs);
    const b = window.LumenCanvas.bench(docs, 200);
    const line = b.quantized
      ? `绘制 200 次共 ${b.total.toFixed(1)}ms（低于时钟精度，不可当帧率）`
      : `绘制 200 次共 ${b.total.toFixed(1)}ms ≈ ${b.perScreen.toFixed(3)}ms/屏（未含上屏合成）`;
    document.getElementById('stats').textContent +=
      ` · 布局来源 MoonBit(iife 导出函数 lumen_layout) · MoonBit 现算 8 屏 ${layoutMs.toFixed(1)}ms` +
      ` · 绘制 Canvas2D · 越界 ${r.over} · ${line}`;
    document.title = `Lumen LIVE ${r.screens} 屏 · 越界 ${r.over} · 布局 ${layoutMs.toFixed(1)}ms`;
  };
  mount();
})();
