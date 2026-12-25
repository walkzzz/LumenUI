// 离线路径（M0-C）：布局由 MoonBit js 后端在 node 里预算好，写在 screens.js；
// 页面只用 LumenCanvas 按盒表作画。页面内运行 MoonBit 的版本见 live.html。
const r = window.LumenCanvas.mount(window.LUMEN_SCREENS || []);
document.getElementById('stats').textContent +=
  ` · 布局来源 MoonBit(js, node 预算) · 绘制 Canvas2D · 越界 ${r.over}`;
