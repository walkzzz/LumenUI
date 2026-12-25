// 在线路径（M0-D）：MoonBit 代码在本页面内运行，布局现算。
// moon_live.js 是 cmd/web 的 js 产物；它加载时会执行 main()，把每屏一行打到 console.log。
// 这里在它之前劫持 console.log 收行，之后交给 LumenCanvas 画。
(function () {
  const mount = () => {
    const docs = (window.__LUMEN_LINES || [])
      .filter(l => typeof l === 'string' && l.startsWith('SCREEN|'))
      .map(l => {
        const [, screen, n, payload] = l.split('|');
        return { screen, nodes: Number(n), boxes: JSON.parse(payload) };
      });
    if (!docs.length) {
      document.getElementById('stats').textContent =
        'MoonBit 没有产出任何行——检查 moon_live.js 是否加载成功（应为 cmd/web 的 js 产物）。';
      document.title = 'Lumen LIVE 失败';
      return;
    }
    const r = window.LumenCanvas.mount(docs);
    const b = window.LumenCanvas.bench(docs, 200);
    // 只报「绘制调用」的 CPU 时间：不含光栅化上屏与合成，故不换算成 fps（换算会骗人）
    const line = b.quantized
      ? `绘制 200 次共 ${b.total.toFixed(1)}ms（低于时钟精度，不可当帧率）`
      : `绘制 200 次共 ${b.total.toFixed(1)}ms ≈ ${b.perScreen.toFixed(3)}ms/屏（未含上屏合成）`;
    document.getElementById('stats').textContent +=
      ` · 布局来源 MoonBit(js 产物在页面内运行) · 绘制 Canvas2D · 越界 ${r.over} · ${line}`;
    document.title = `Lumen LIVE ${r.screens} 屏 · 越界 ${r.over} · ${b.perScreen.toFixed(2)}ms/屏`;
  };
  mount();
})();
