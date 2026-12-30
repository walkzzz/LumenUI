// Lumen Canvas 绘制工具（M0-C/M0-D 共用）：只做「几何 -> 像素」。
// 输入是 MoonBit 的盒表；本文件不含任何布局逻辑。
(function () {
  const S = 2;
  const INK = '#111827', MUTED = '#e5e7eb', LINE = '#cbd5e1',
        PRIMARY = '#2563eb', DANGER = '#dc2626', SECOND_BG = '#eef2ff',
        WHITE = '#ffffff', SEL = '#4f46e5',
        // M2-O：`tone4` 的四个颜色角色。**只有 ProgressBar / Badge 用这张表**——
        // 它们由用户的 `tone:` 驱动。Button 走的仍是 variant 分支里的颜色
        // （它的 danger 是更深的 #dc2626，大面积填充用）。
        // danger 取 #ef4444 是为了「引入 tone」不改任何既有像素：Badge 缺省就是这个红。
        TONE = { primary: PRIMARY, neutral: '#6b7280', warning: '#f59e0b', danger: '#ef4444' },
        // M2-J 禁用态：三种灰度，不看 tone
        DIS_BG = '#f1f5f9', DIS_INK = '#94a3b8', DIS_LINE = '#cbd5e1',
        // M2-R：次级文本（ListTile 的副行与尾随）。(107,114,128) 与 Pillow 侧同值。
        MUTED_INK = '#6b7280',
        // M2-W：`Dialog.mask` 的遮罩。色 = INK (17,24,39)，透明度 0.45 ——
        // Pillow 侧 `Image.blend(..., (17,24,39), 0.45)` 是同一件事的两个写法。
        // 0.45 不是审美：白底 (248,250,252) 混完约 (144,148,159)，与底色差 104，
        // 远大于 check_paint 的 NEAR_TOL=26，所以像素判据能精确判而不是 near 判。
        MASK_FILL = 'rgba(17,24,39,0.45)',
        // M2-AC：`Tabs` 段的窄段降级。三个阈值都是**逻辑像素**，必须与
        // `tools/paint_layout.py` 的同名常量逐值相同（check_paint 的 P82 逐组钉住判定表）。
        // 为什么按「文字自然宽」而不是拍的像素阈值：起点实测（`.csiv/exp_mac.py`）
        // 蓝像素跨度**恒为段宽的 2 倍**，八档无一例外——label 居中且不裁，两端各溢出半个字宽。
        TAB_PAD = 8,        // 两侧各 4px 呼吸位：textW <= w - TAB_PAD 才画字
        TAB_EDGE_MIN = 8,   // 比这更窄时圆角描边左右压在一起（整格染主色）→ 不画描边
        TAB_SEL_MIN = 12,   // 比这更窄时 3px 选中环吃满整格 → 不画环（选中仍由父盒指示条表达）
        // M2-AN：两种源语言（markdown / mermaid）的三新色。都不是审美，是层次差：
        // 代码块底 #f3f4f6 与正文墨 #111827 的 R 差 228（P119 判的就是「背景比字浅 20+」），
        // 节点描边 #94a3b8 与边线 #cbd5e1 差 48（边能穿过节点区而不与边框混淆）。
        CODE_BG = '#f3f4f6',
        CODE_INK = '#334155',
        NODE_LINE = '#94a3b8',
        // M2-AR：滚动条。与 `paint_layout.py` 的同名常量逐值相同（P128c/P129 两侧各判一次，E116）。
        // 为什么条宽/边距是常量而不是盒字段：它们不随任何数据变化。恒值字段永远不可能被
        // 「两侧不一致」这个事实钉住——能钉住它的是像素判据（读条的左缘 x）。
        BAR_INK = '#94a3b8',   // 与底色 (248,250,252) 差 ≈ 100，远大于 NEAR_TOL=26，可精确判
        BAR_PAD = 4,           // 距视口右内边 4：不贴边，与 Card 描边（#cbd5e1）留呼吸位
        // 三档宽度：要能靠像素彼此分开（3/4/6）。`rounded` **不做圆角**——
        // 圆角的栅格化在 canvas（抗锯齿）与 Pillow（无抗锯齿）上必然分叉，
        // 判据读不到稳定值（规格卡 §2 D5 与本条互为解释）。
        BAR_W = { auto: 4, thin: 3, rounded: 6 };
  // M2-BI：悬停环（第 39 字段 hv）。1 逻辑像素内描边，色 #94a3b8（与 Pillow 侧 HOVER_RING 同值）；
  // 画在焦点环之前——焦点环 2px INK 会盖住同一边的悬停环（有焦点时焦点环优先）。
  const HOVER_RING = '#94a3b8', HOVER_W = 1;
  // M2-BJ：按下环（第 40 字段 pr）。2 逻辑像素内描边，色 #475569（与 Pillow 侧 PRESS_RING 同值）；
  // 画在悬停环之后、焦点环之前——按下盖住悬停（更重），焦点 2px INK 盖住按下（有焦点时焦点优先）。
  const PRESS_RING = '#475569', PRESS_W = 2;
  const FONT = '"Microsoft YaHei","PingFang SC",sans-serif';

  // M2-BH：Obscura 0.3.0 的 Canvas2D 兼容层（特性检测隔离）。
  // 实测（docs/问题-M2-BH-Obscura兼容性.md）：roundRect / arcTo / ellipse 是空实现；textAlign /
  // textBaseline 被忽略；bold 前缀把字号减半；字号整体按 ~0.75× 渲染；容器里 Canvas2D 吃不到 CJK 字体。
  // COMPAT=true 时用 arc/lineTo 手写圆角路径、多边形近似椭圆；text() 做对齐/基线/字号/伪粗体补偿。
  // **这些补偿只服务截图 / 几何可用性，不进入 154 项像素计分**（文字面判据由 check_paint 逐条 SKIP + 原因）。
  // Chrome 分支保持原调用与像素输出逐字节不变。
  function _canvasProbe() {
    if (typeof document === 'undefined' || !document.createElement) return null;
    const c = document.createElement('canvas');
    c.width = 24; c.height = 24;
    const x = c.getContext && c.getContext('2d');
    return x || null;
  }
  function _hasInk(x) {
    try {
      const d = x.getImageData(0, 0, 24, 24).data;
      for (let i = 0; i < d.length; i += 4) {
        if (d[i] < 120 && d[i + 1] < 120 && d[i + 2] < 120) return true;
      }
    } catch (e) {}
    return false;
  }
  function _drawsRoundRect() {
    const x = _canvasProbe(); if (!x) return false;
    try {
      x.fillStyle = '#ffffff'; x.fillRect(0, 0, 24, 24);
      if (typeof x.roundRect !== 'function') return false;
      x.beginPath(); x.roundRect(4, 4, 16, 16, 4);
      x.fillStyle = '#000000'; x.fill();
      return _hasInk(x);
    } catch (e) { return false; }
  }
  function _drawsArcTo() {
    const x = _canvasProbe(); if (!x) return false;
    try {
      x.fillStyle = '#ffffff'; x.fillRect(0, 0, 24, 24);
      x.beginPath(); x.moveTo(8, 4); x.arcTo(20, 4, 20, 20, 4);
      x.arcTo(20, 20, 4, 20, 4); x.arcTo(4, 20, 4, 4, 4); x.arcTo(4, 4, 20, 4, 4);
      x.closePath(); x.fillStyle = '#000000'; x.fill();
      return _hasInk(x);
    } catch (e) { return false; }
  }
  function _drawsEllipse() {
    const x = _canvasProbe(); if (!x) return false;
    try {
      x.fillStyle = '#ffffff'; x.fillRect(0, 0, 24, 24);
      if (typeof x.ellipse !== 'function') return false;
      x.beginPath(); x.ellipse(12, 12, 8, 5, 0, 0, Math.PI * 2);
      x.fillStyle = '#000000'; x.fill();
      return _hasInk(x);
    } catch (e) { return false; }
  }
  function _textProbeOk() {
    if (typeof document === 'undefined' || !document.createElement) return true;
    try {
      const c = document.createElement('canvas');
      c.width = 120; c.height = 40;
      const x = c.getContext('2d');
      if (!x) return false;
      x.fillStyle = '#ffffff'; x.fillRect(0, 0, 120, 40);
      x.font = '20px sans-serif';
      x.fillStyle = '#000000';
      x.textBaseline = 'top';
      x.textAlign = 'center';
      x.fillText('HH', 60, 8);
      const d = x.getImageData(0, 0, 120, 40).data;
      let minX = 1e9, maxX = -1, minY = 1e9;
      for (let y = 0; y < 40; y++) for (let xx = 0; xx < 120; xx++) {
        const i = (y * 120 + xx) * 4;
        if (d[i] < 128 && d[i + 1] < 128 && d[i + 2] < 128) {
          if (xx < minX) minX = xx;
          if (xx > maxX) maxX = xx;
          if (y < minY) minY = y;
        }
      }
      if (maxX < 0) return false;
      const cx = (minX + maxX) / 2;
      return minY >= 8 && Math.abs(cx - 60) <= 6;
    } catch (e) { return false; }
  }
  const COMPAT = typeof document !== 'undefined' && document.createElement
    ? !(_drawsRoundRect() && _drawsArcTo() && _drawsEllipse())
    : false;
  const TEXT_OK = _textProbeOk();

  function rrPath(ctx, x, y, w, h, r) {
    r = Math.max(0, Math.min(r, w / 2, h / 2));
    ctx.beginPath();
    if (!COMPAT) {
      ctx.moveTo(x + r, y);
      ctx.arcTo(x + w, y, x + w, y + h, r);
      ctx.arcTo(x + w, y + h, x, y + h, r);
      ctx.arcTo(x, y + h, x, y, r);
      ctx.arcTo(x, y, x + w, y, r);
      ctx.closePath();
      return;
    }
    ctx.moveTo(x + r, y);
    ctx.lineTo(x + w - r, y);
    ctx.arc(x + w - r, y + r, r, -Math.PI / 2, 0, false);
    ctx.lineTo(x + w, y + h - r);
    ctx.arc(x + w - r, y + h - r, r, 0, Math.PI / 2, false);
    ctx.lineTo(x + r, y + h);
    ctx.arc(x + r, y + h - r, r, Math.PI / 2, Math.PI, false);
    ctx.lineTo(x, y + r);
    ctx.arc(x + r, y + r, r, Math.PI, Math.PI * 1.5, false);
    ctx.closePath();
  }

  function ellipsePath(ctx, cx, cy, rx, ry) {
    if (!COMPAT) {
      ctx.beginPath();
      ctx.ellipse(cx, cy, rx, ry, 0, 0, Math.PI * 2);
      return;
    }
    ctx.beginPath();
    const N = 48;
    for (let i = 0; i < N; i++) {
      const a = (i / N) * Math.PI * 2;
      const px = cx + Math.cos(a) * rx;
      const py = cy + Math.sin(a) * ry;
      if (i === 0) ctx.moveTo(px, py); else ctx.lineTo(px, py);
    }
    ctx.closePath();
  }

  function rr(ctx, x, y, w, h, r, fill, stroke) {
    rrPath(ctx, x, y, w, h, r);
    if (fill) { ctx.fillStyle = fill; ctx.fill(); }
    if (stroke) { ctx.strokeStyle = stroke; ctx.lineWidth = S; ctx.stroke(); }
  }

  // M2-S：`weight` 是盒字段 `wt`（0 = 没写）。渲染只有两档——浏览器那边只有 `bold`
  // 关键字可用，没有真正的可变字重；把 700 说成「比 600 更粗」是做不到的承诺（同 D27）。
  function text(ctx, str, x, y, px, color, align, weight) {
    if (!str) return;
    if (!COMPAT) {
      const bold = weight && weight >= 600 ? 'bold ' : '';
      ctx.font = `${bold}${px * S}px ${FONT}`;
      ctx.fillStyle = color;
      ctx.textBaseline = 'top';
      ctx.textAlign = align || 'left';
      ctx.fillText(str, x, y);
      return;
    }
    // M2-BH COMPAT（只服务截图 / 几何可用性，不进 154 计分）：
    // 字号 ×4/3 抵消 Obscura 的 0.75×；不用 bold（会减半），粗体用手动双描；
    // 对齐用 tabsTextW 手算；top 基线用 alphabetic 基线近似（by 基于原始字号，避免与 ×4/3 叠加）。
    const fs = Math.max(1, Math.round(px * S * (4 / 3)));
    ctx.font = fs + 'px ' + FONT;
    ctx.fillStyle = color;
    ctx.textBaseline = 'alphabetic';
    ctx.textAlign = 'left';
    const tw = tabsTextW(str, px) * S;
    let dx = x;
    if (align === 'center') dx = x - tw / 2;
    else if (align === 'right') dx = x - tw;
    const by = y + px * S * 0.95;
    ctx.fillText(str, dx, by);
    if (weight && weight >= 600) {
      ctx.fillText(str, dx + Math.max(1, Math.round(px * S * 0.06)), by);
    }
  }

  // M2-AC：段装得下字吗（逻辑像素）。**不截断、不缩放、不加省略号**——
  // 只有两种形态：画 / 不画。截断会画半个字，缩放造出第 N 种字号（E87），
  // 省略号需要「哪几个字」的规则而那条规则没有判据。
  function tabsFit(w, textW) {
    return textW <= w - TAB_PAD;
  }

  // M2-AC：量文字的**声明**宽度（逻辑像素）——按字宽表估，不用 `measureText`。
  // 为什么不用度量（D88 的教训）：两侧字体栈不同（Pillow `msyh.ttc` / 浏览器 `Microsoft YaHei`
  // + 系统回退），同一个「段1」一侧量 28、另一侧量 22——**判定表一样、输入不一样**，
  // 于是同一个 32px 段在一侧画字、另一侧不画，而 P82 比对判定函数抓不到这种分叉。
  // M2-AH：两档系数（全角 1.0 / 半角 0.55）换成**逐字符表**。实测同一字号 `i` 0.286em、
  // `m` 0.955em、`W` 1.018em——一个系数不可能同时覆盖三者：按 0.55 算「500ml」的 `ml`
  // 低估 30%（判装得下而溢出），按 0.94 算 `l` 高估 3.4 倍（装得下却不画）。
  // 表与 `tools/char_adv.json` 逐项相同（P100 比对），k 取两端 advance 的较大者，
  // 所以 `tabsTextW >= 任一端 advance` 恒成立。向上取整：宁可多留 1px。
  const CHAR_ADV = {" ":0.334,"!":0.334,"\"":0.462,"#":0.667,"$":0.616,"%":0.924,"&":0.889,"'":0.286,"(":0.358,")":0.358,"*":0.462,"+":0.77,",":0.25,"-":0.462,".":0.25,"/":0.462,"0":0.616,"1":0.616,"2":0.616,"3":0.616,"4":0.616,"5":0.616,"6":0.616,"7":0.616,"8":0.616,"9":0.616,":":0.25,";":0.25,"<":0.77,"=":0.77,">":0.77,"?":0.5,"@":1.063,"A":0.723,"B":0.667,"C":0.693,"D":0.786,"E":0.584,"F":0.563,"G":0.77,"H":0.792,"I":0.334,"J":0.429,"K":0.667,"L":0.539,"M":1.0,"N":0.847,"O":0.847,"P":0.643,"Q":0.847,"R":0.667,"S":0.616,"T":0.591,"U":0.77,"V":0.7,"W":1.018,"X":0.667,"Y":0.625,"Z":0.643,"[":0.358,"\\":0.438,"]":0.358,"^":0.77,"_":0.462,"`":0.334,"a":0.584,"b":0.667,"c":0.539,"d":0.667,"e":0.584,"f":0.385,"g":0.667,"h":0.643,"i":0.286,"j":0.286,"k":0.584,"l":0.286,"m":0.955,"n":0.643,"o":0.667,"p":0.667,"q":0.667,"r":0.417,"s":0.5,"t":0.389,"u":0.643,"v":0.55,"w":0.813,"x":0.539,"y":0.556,"z":0.5,"{":0.358,"|":0.308,"}":0.358,"~":0.77};
  const ADV_CJK = 1.0, ADV_OTHER = 0.62;
  function tabsTextW(s, px) {
    const p = px || 14;
    let n = 0;
    for (const ch of String(s || '')) {
      const k = CHAR_ADV[ch];
      n += (k === undefined ? (ch.codePointAt(0) >= 0x2E80 ? ADV_CJK : ADV_OTHER) : k) * p;
    }
    return Math.ceil(n - 1e-9);
  }

  function drawKind(ctx, b) {
    const x = b.x * S, y = b.y * S, w = b.w * S, h = b.h * S;
    const label = b.label || '';
    switch (b.kind) {
      case 'Column': case 'Row': case 'Stack': case 'ScrollView':
        return;
      case 'Card': {
        // M2-Y：`radius` 复用盒字段（`-1` = 没写 = 12；`0` 是合法的直角，E89）；
        // `elev` 是第 29 字段（`-1` = 没写 = 无阴影；`0` = 显式贴平，也是无阴影）。
        // 阴影**画在盒外**，所以不撑大盒、不推开兄弟、不参与命中（规格卡 §3.4）。
        // blur / offsetY / alpha 与契约第 44 条逐值相同；Pillow 侧机理不同（高斯模糊），
        // 因此判据只判存在/单调/边界，不判等值（**E95**）。
        const r0 = (typeof b.radius === 'number' && b.radius >= 0) ? b.radius : 12;
        const e0 = (typeof b.elev === 'number' && b.elev > 0) ? b.elev : 0;
        if (e0 > 0) {
          ctx.save();
          ctx.shadowColor = 'rgba(15,23,42,' + Math.min(0.30, 0.06 + e0 * 0.010) + ')';
          ctx.shadowBlur = e0 * 0.9 * S;
          ctx.shadowOffsetY = e0 * 0.35 * S;
          rr(ctx, x, y, w, h, r0 * S, WHITE, LINE);
          ctx.restore();
          return;
        }
        rr(ctx, x, y, w, h, r0 * S, WHITE, LINE);
        return;
      }
      case 'Dialog':
        rr(ctx, x, y, w, h, 16 * S, WHITE, LINE);
        ctx.lineWidth = 2 * S; ctx.stroke();
        text(ctx, label, x + 16 * S, y + 12 * S, 15, INK); return;
      case 'Text':
        // M2-S：`ink` 已是库侧解析好的 `#rrggbb`（E87），绘制层不认识 named 名；
        // 空串回落墨色。字重读 `wt`（0 = 没写 → 常规）。
        text(ctx, label, x, y + 2 * S, Math.min(b.size || 16, 32), b.ink || INK, null, b.wt);
        return;
      case 'Close':
        // M2-X：`Dialog.closable` 的合成叉。它是个**盒**（所以能命中、能画），
        // 绘制只做「盒心一个灰叉」：不画 hover、不画按下态——两侧都没有指针状态机，
        // 画一个假的 hover 等于承诺一个做不到的交互（同 M2-B 的「无动画」纪律）。
        // 字色与 ListTile 次级文本同值（MUTED_INK / Pillow 侧 (107,114,128)），
        // 因为叉是「可以离开」的次级动作，不该跟内容抢墨色。
        text(ctx, label || '×', x + w / 2, y + (h - (b.size || 16) * S) / 2,
          b.size || 16, MUTED_INK, 'center');
        return;
      case 'Button': {
        // M2-AC：`underTabsOf(b)` = 这个 Button 是某个 `Tabs` 的段。段可能被塞进 3~45px 的窄格，
        // 而 label 是居中的、画的时候不裁——所以「装不下」时只剩两种选择：溢出（糊一片）或不画。
        // 降级只在这里做：布局核不知道字体，也不该知道。
        const ut = underTabsOf(b);
        const fits = !ut || tabsFit(b.w, ut ? tabsTextW(label, 14) : 0);
        const edge = !ut || b.w >= TAB_EDGE_MIN;
        // M2-J：禁用优先于色调。`en == false` 时不再分 primary/danger——
        // 灰化要一眼看出「点不了」，而不是「点不了的危险按钮」。规则与 Pillow 替身同表。
        if (b.en === false) {
          if (edge) rr(ctx, x, y, w, h, 8 * S, DIS_BG, DIS_LINE);
          if (fits) text(ctx, label, x + w / 2, y + (h - 14 * S) / 2, 14, DIS_INK, 'center');
          return;
        }
        // M2-H：按 tone 取色（与 Pillow 替身同表）。声明侧的 variant 到这里已被库翻成绘制语汇。
        const tone = b.tone || 'primary';
        // M2-AI：`ld`（提交中）——**几何一个像素不动，只换盒内画什么**：不画 label，
        // 改画一条 3/4 弧（12 点起顺时针 270°，缺口在左上）。
        // 位置与 Pillow 替身逐行对应：`en === false` 之后（它已 return，所以禁用永远赢）、tone 分派之前。
        // 底色与同 tone 的普通按钮逐像素相同——变的是内容，不是外观类别。
        if (b.ld === true) {
          if (tone === 'danger') {
            rr(ctx, x, y, w, h, 8 * S, DANGER);
          } else if (tone === 'ghost') {
            if (edge) rr(ctx, x, y, w, h, 8 * S, null, PRIMARY);
          } else if (tone === 'secondary') {
            rr(ctx, x, y, w, h, 8 * S, SECOND_BG, PRIMARY);
          } else {
            rr(ctx, x, y, w, h, 8 * S, PRIMARY);
          }
          // 弧色必须与底色形成对比：深底白弧，浅底主色弧（ghost/secondary 是白/浅底）
          const arcC = (tone === 'primary' || tone === 'danger') ? WHITE : PRIMARY;
          const rr2 = Math.min(w, h) / 2 - 12 * S;
          if (rr2 > 2 * S) {
            ctx.save();
            ctx.beginPath();
            ctx.lineWidth = 2 * S;
            ctx.lineCap = 'butt';
            ctx.strokeStyle = arcC;
            // -π/2 是 12 点，顺次到 π（9 点）= 顺时针 270°；缺口落在左上。
            // 与 Pillow 的 `start=-90,end=180` 是同一个区间（Pillow 的 0 在 3 点、顺时针）。
            ctx.arc(x + w / 2, y + h / 2, rr2, -Math.PI / 2, Math.PI, false);
            ctx.stroke();
            ctx.restore();
          }
          return;
        }
        if (tone === 'danger') {
          rr(ctx, x, y, w, h, 8 * S, DANGER);
          if (fits) text(ctx, label, x + w / 2, y + (h - 14 * S) / 2, 14, WHITE, 'center');
        } else if (tone === 'ghost') {
          if (edge) rr(ctx, x, y, w, h, 8 * S, null, PRIMARY);
          if (fits) text(ctx, label, x + w / 2, y + (h - 14 * S) / 2, 14, PRIMARY, 'center');
        } else if (tone === 'secondary') {
          rr(ctx, x, y, w, h, 8 * S, SECOND_BG, PRIMARY);
          if (fits) text(ctx, label, x + w / 2, y + (h - 14 * S) / 2, 14, PRIMARY, 'center');
        } else {
          rr(ctx, x, y, w, h, 8 * S, PRIMARY);
          if (fits) text(ctx, label, x + w / 2, y + (h - 14 * S) / 2, 14, WHITE, 'center');
        }
        return;
      }
      case 'Image': {
        // M2-T：`fit` 只有两档可见差异——`contain` 缩进框内居中留白，其余（`cover`/`fill`）
        // 铺满。纯色占位块没有内容与宽高比，`cover` 与 `fill` 画出来逐像素相同，不假装能区分。
        // `radius`：`-1` 是「没写」（E89，`0` 是合法的直角），缺省 10；钳到 min(iw,ih)/2 是
        // 绘制层的边界纠正，盒里保留声明值。
        const fit = b.fit || 'cover';
        const r0 = (typeof b.radius === 'number' && b.radius >= 0) ? b.radius : 10;
        let ix = x, iy = y, iw = w, ih = h;
        if (fit === 'contain') {
          const s = Math.min(w, h);
          ix = x + (w - s) / 2; iy = y + (h - s) / 2; iw = s; ih = s;
        }
        rr(ctx, ix, iy, iw, ih, Math.min(r0 * S, Math.min(iw, ih) / 2), MUTED);
        text(ctx, 'IMG', ix + iw / 2, iy + (ih - 11 * S) / 2, 11, '#6b7280', 'center');
        return;
      }
      case 'Divider':
        // M2-BL：`Divider.color` 已由库折成 `ink`（#rrggbb）；没写时保持旧回退色 LINE。
        ctx.fillStyle = b.ink || LINE; ctx.fillRect(x, y, w, Math.max(1, h)); return;
      case 'ListTile': {
        // M2-R：两行（主行 + 副行）与右对齐尾随。高度 48/64 **已由布局核定**（`sub` 非空才 64），
        // 这里只跟随，不许自己加高——否则滚动视口、命中测试与像素三者各说各话（E85）。
        // 副行与尾随同一个灰（`MUTED_INK`）：它们是次级信息，不该跟主行抢墨色。
        ctx.fillStyle = WHITE; ctx.fillRect(x, y, w, h);
        ctx.fillStyle = MUTED; ctx.fillRect(x, y + h - S, w, S);
        const hasSub = !!b.sub;
        const ty = hasSub ? y + 8 * S : y + 7 * S;
        text(ctx, label, x + 8 * S, ty, 14, INK);
        if (hasSub) text(ctx, b.sub, x + 8 * S, y + 30 * S, 12, MUTED_INK);
        if (b.tr) {
          // 尾随宽度用**整数估算** len*12，与 Pillow 侧同一个公式（同 E79：两侧都不许用
          // 自己的字体度量，否则同一串字两侧右锚点会差几个像素）。中文按 1em 取上界，
          // 西文偏宽——但「偏宽」在两侧是同一个数，一致优先于精确。
          const tw = String(b.tr).length * 12 * S;
          let tx = x + w - 8 * S - tw;
          if (tx < x + 8 * S) tx = x + 8 * S;
          text(ctx, b.tr, tx, ty, 12, MUTED_INK);
        }
        return;
      }
      case 'Avatar': {
        // M2-BM：`Avatar.shape`（circle|rounded|square；空串=没写=circle）。
        // 三态都用 MUTED；rounded 圆角半径 8 逻辑像素、钳到 min(w,h)/2（与 Pillow 同式，E79）。
        const avShape = b.shape || 'circle';
        if (avShape === 'square') {
          ctx.fillStyle = MUTED; ctx.fillRect(x, y, w, h); return;
        }
        if (avShape === 'rounded') {
          rr(ctx, x, y, w, h, Math.min(8 * S, Math.min(w, h) / 2), MUTED); return;
        }
        ellipsePath(ctx, x + w / 2, y + h / 2, w / 2, h / 2);
        ctx.fillStyle = MUTED; ctx.fill(); return;
      }
      case 'Icon':
        // M2-BL：`Icon.color` 同走 `ink`；没写时保持旧回退色 MUTED。
        rr(ctx, x, y, w, h, 6 * S, b.ink || MUTED); return;
      case 'Badge':
        // M2-O：底色来自盒里的 `tone`（原来是写死 #ef4444，`tone: Warning` 毫无反应）。
        rr(ctx, x, y, w, h, 9 * S, TONE[b.tone] || TONE.danger); return;
      case 'Checkbox': {
        // M2-K：`on` 决定勾不勾。原来这里永远画空框——`checked: true` 也是空框。
        const s = 16 * S, bx = x, by = y + (h - s) / 2;
        if (b.on === true) {
          rr(ctx, bx, by, s, s, 3 * S, PRIMARY);
          ctx.strokeStyle = WHITE; ctx.lineWidth = 2 * S;
          ctx.beginPath();
          ctx.moveTo(bx + 3.5 * S, by + 8.5 * S);
          ctx.lineTo(bx + 6.5 * S, by + 11.5 * S);
          ctx.lineTo(bx + 12.5 * S, by + 4.5 * S);
          ctx.stroke();
        } else {
          ctx.strokeStyle = LINE; ctx.lineWidth = 2 * S;
          ctx.strokeRect(bx, by, s, s);
        }
        text(ctx, label, x + 22 * S, y + (h - 14 * S) / 2, 14, INK); return;
      }
      case 'Switch': {
        // M2-K：`on` 决定开关。原来这里**永远画成开**——写 `on: false` 得到的是开。
        const cy = y + h / 2, on = b.on === true;
        rr(ctx, x, cy - 12 * S, 40 * S, 24 * S, 12 * S, on ? PRIMARY : LINE);
        const kx = on ? x + 28 * S : x + 12 * S;
        ctx.beginPath(); ctx.arc(kx, cy, 10 * S, 0, Math.PI * 2);
        ctx.fillStyle = WHITE; ctx.fill();
        text(ctx, label, x + 48 * S, cy - 7 * S, 14, INK); return;
      }
      case 'Slider': {
        // M2-P：`frac` 是位置千分比（0..1000），由 MoonBit 侧按 `value/min/max` 折出。
        // 原来这里把拇指写死在 `x + w / 2`——`value: 0` 和 `value: 100` 画出来一模一样，
        // 写不写那个数没人看得出来。
        // 槽恒灰（灰=未填充，同 ProgressBar 的语汇），只有「已走过」的段和拇指吃 PRIMARY；
        // 但两个字段不合并：`prog` 归 total（进度），`frac` 归 min/max（位置）。
        const fw = Math.round(w * (b.frac || 0) / 1000);
        rr(ctx, x, y + h / 2 - 2 * S, w, 4 * S, 2 * S, MUTED);
        if (fw > 0) rr(ctx, x, y + h / 2 - 2 * S, fw, 4 * S, 2 * S, PRIMARY);
        ctx.beginPath();
        ctx.arc(x + fw, y + h / 2, 8 * S, 0, Math.PI * 2);
        ctx.fillStyle = PRIMARY; ctx.fill(); return;
      }
      case 'Tabs': {
        // M2-Z：`Tabs.count` / `Tabs.active` 经盒字段 `tabs` / `tab` 到这里。
        // 1.27.0 这里只有「白底 + 底部 2px 灰线」，两个声明一次都没读过（第十二例）。
        //
        // M2-AA：`Tabs` 成了容器，段是**真子盒**——这里只画「垫在段下面的那一层」：
        // 白底 + 底部 2px 基线。竖线与指示条挪到 `overlayTabs`（全部盒之后），
        // 因为它们在段**上面**：子盒有自己的底色，父先于子画，留在主循环里必被盖掉。
        // 子高留了 4px（`ch - 4`），正好露出这 2px 基线 + 2px 指示条。
        ctx.fillStyle = WHITE; ctx.fillRect(x, y, w, h);
        ctx.fillStyle = MUTED; ctx.fillRect(x, y + h - 2 * S, w, 2 * S);
        return;
      }
      case 'ProgressBar': {
        // M2-N：填充比例只来自盒里的 `prog`（千分比），与 Pillow 侧同一个整数。
        // 原来这里写死 0.4，`value` 谁也没读。
        // 槽恒灰：灰的意思是「未填充」，不是「中性」——`tone: Neutral` 若把整条刷灰，
        // 进度就看不见了。只有填充段吃 tone。
        rr(ctx, x, y, w, h, h / 2, MUTED);
        const pw = Math.round(w * (b.prog || 0) / 1000);
        if (pw > 0) rr(ctx, x, y, pw, h, h / 2, TONE[b.tone] || TONE.primary);
        return;
      }
      case 'Toast':
        rr(ctx, x, y, w, h, 8 * S, '#1f2937');
        text(ctx, label, x + 10 * S, y + (h - 13 * S) / 2, 13, WHITE); return;
      case 'TextField': {
        // M2-C：输入框画成描边圆角框；占位符（b.ph）画灰字，真值画墨色字。
        // 光标不画——焦点归宿主，库里不知道谁在输入，画一个假光标等于编造状态。
        rr(ctx, x, y, w, h, 8 * S, WHITE, LINE);
        text(ctx, label, x + 12 * S, y + (h - 14 * S) / 2, Math.min(b.size || 16, 20), b.ph ? '#9ca3af' : INK);
        return;
      }
      case 'Chart': {
        // M2-AL：图表八类元素共用一个 kind，按 `role`（盒表第 33 字段）落笔。
        // 为什么不是八个 kind：它们的几何、裁剪、采集全一样，差异只有「怎么画」——
        // 八个 kind 会让 KINDS / schema 枚举 / dispatch 的 kind 判断各多八条，换来的只是这里的分支。
        // 颜色不是随便挑的，判据靠**亮度分层**区分它们：
        //   MUTED #e5e7eb（网格，最浅） / MUTED_INK #6b7280（标签，中） / INK #111827（轴与标题，最深）
        // 一旦网格和柱同色，「哪里是柱」就不可判了 —— 变异 DAK-5 专门试这个。
        const role = b.role || '';
        if (role === 'plot') {
          ctx.fillStyle = WHITE; ctx.fillRect(x, y, w, h); return;
        }
        if (role === 'gridY') {
          ctx.fillStyle = MUTED; ctx.fillRect(x, y, w, Math.max(1, h)); return;
        }
        if (role === 'axisY' || role === 'axisX') {
          ctx.fillStyle = INK; ctx.fillRect(x, y, Math.max(1, w), Math.max(1, h)); return;
        }
        if (role === 'bar') {
          // 0 值不画，但盒仍在：P110 要能分辨「这根是 0」与「这里少一根」——
          // 只画非零柱时，两种情况的像素都是空白，而盒表里一个有盒一个没有。
          if (h <= 0) return;
          rr(ctx, x, y, w, h, 2 * S, PRIMARY); return;
        }
        if (role === 'labelX') {
          text(ctx, label, x + w / 2, y, 10, MUTED_INK, 'center'); return;
        }
        if (role === 'labelY') {
          text(ctx, label, x + w, y, 10, MUTED_INK, 'right'); return;
        }
        if (role === 'title') {
          text(ctx, label, x, y, 13, INK, 'left', 600); return;
        }
        return;
      }
      // M2-AN：Markdown 与 Mermaid 两个源语言编译器共用这一个 kind。
      //
      // 为什么不拆两个 case（`MD` / `MM`）：它们的**观测口径完全相同**——都是「按 role 分派、
      // 一块一盒」；拆开会让 `canvas_kind.py` 的 KINDS 多一项、采集多一轮，而判据读的量
      // 一个也不会多。role 前缀（`md_*` / `mm_*`）已经足够区分来源。
      //
      // 每个分支必须 `return`：这个函数末尾的 `default` 会兜底画灰块，
      // 漏了 return 就在正确图形下面多一个灰底（M2-A 选中态踩过同一个坑）。
      case 'Rich': {
        const role = b.role || '';
        // 画布本身：铺白。它只负责把 canvas 的尺寸撑到整页（canvas 宽高 = max(x+w)/max(y+h)），
        // 不参与任何墨的判据（P116–P124 都按 role 白名单取量）。
        if (role === 'md_page' || role === 'mm_page') {
          ctx.fillStyle = WHITE; ctx.fillRect(x, y, w, h); return;
        }
        // ---- markdown ----
        if (role === 'md_h') {
          text(ctx, b.label, x, y + 5 * S, b.size || 20, INK, null, b.wt || 600); return;
        }
        if (role === 'md_p') { text(ctx, b.label, x, y + 4 * S, 14, INK); return; }
        if (role === 'md_strong') { text(ctx, b.label, x, y + 4 * S, 14, INK, null, 600); return; }
        if (role === 'md_link') { text(ctx, b.label, x, y + 4 * S, 14, PRIMARY); return; }
        if (role === 'md_code') { text(ctx, b.label, x, y + 5 * S, 12, CODE_INK); return; }
        if (role === 'md_ord') { text(ctx, b.label, x + w, y + 4 * S, 14, MUTED_INK, 'right'); return; }
        if (role === 'md_bullet') { rr(ctx, x, y, w, h, h / 2, MUTED_INK); return; }
        if (role === 'md_quote_bar') {
          ctx.fillStyle = LINE; ctx.fillRect(x, y, Math.max(1, w), Math.max(1, h)); return;
        }
        if (role === 'md_code_block') { rr(ctx, x, y, w, h, 4 * S, CODE_BG); return; }
        if (role === 'md_code_line') { text(ctx, b.label, x, y + 2 * S, 12, CODE_INK); return; }
        if (role === 'md_hr') {
          ctx.fillStyle = LINE; ctx.fillRect(x, y, w, Math.max(1, h)); return;
        }
        // ---- mermaid ----
        // 四种节点形状。`diamond` 走多边形：圆角矩形的 `arcTo` 画不出尖角，
        // 而「菱形和矩形看得出区别」正是 P121 要判的事（形状只在几何里，不在色值里）。
        if (role === 'mm_node_rect' || role === 'mm_node_round') {
          // `round` 是圆角矩形（半径取半高 → 胶囊），不是圆：`( )` 在 mermaid 里就是圆角框。
          const rad = role === 'mm_node_rect' ? 6 * S : h / 2;
          rr(ctx, x, y, w, h, rad, WHITE, NODE_LINE); return;
        }
        if (role === 'mm_node_circle') {
          // `(( ))` 画**椭圆**而不是胶囊：宽 64 高 34 时胶囊两端是半圆、中间一条直边，
          // 与矩形只差两个圆角；椭圆才对得上「圆」这个语义。用 ellipse。
          ellipsePath(ctx, x + w / 2, y + h / 2, w / 2, h / 2);
          ctx.fillStyle = WHITE; ctx.fill();
          ctx.strokeStyle = NODE_LINE; ctx.lineWidth = S; ctx.stroke(); return;
        }
        if (role === 'mm_node_diamond') {
          ctx.beginPath();
          ctx.moveTo(x + w / 2, y);
          ctx.lineTo(x + w, y + h / 2);
          ctx.lineTo(x + w / 2, y + h);
          ctx.lineTo(x, y + h / 2);
          ctx.closePath();
          ctx.fillStyle = WHITE; ctx.fill();
          ctx.strokeStyle = NODE_LINE; ctx.lineWidth = S; ctx.stroke(); return;
        }
        if (role === 'mm_node_label') { text(ctx, b.label, x, y, 14, INK); return; }
        if (role === 'mm_edge_v' || role === 'mm_edge_h') {
          ctx.fillStyle = LINE; ctx.fillRect(x, y, Math.max(1, w), Math.max(1, h)); return;
        }
        // 箭头：尖端朝**上**（画在目标节点顶边之下 8px 的方盒里）。
        // `P123` 判「盒内下半的墨比上半宽」——这条判据只有在尖端朝上时成立，
        // 所以它同时钉住了「箭头存在」与「箭头指对方向」两件事（反向箭头会读成上宽下窄）。
        if (role === 'mm_arrow') {
          ctx.beginPath();
          ctx.moveTo(x + w / 2, y);
          ctx.lineTo(x + w, y + h);
          ctx.lineTo(x, y + h);
          ctx.closePath();
          ctx.fillStyle = PRIMARY; ctx.fill(); return;
        }
        if (role === 'mm_edge_label') {
          text(ctx, b.label, x + w / 2, y + 1 * S, 12, MUTED_INK, 'center'); return;
        }
        return;
      }
      default:
        rr(ctx, x, y, w, h, 6 * S, MUTED);
    }
  }

  // M2-A 选中态：只加装饰，不动几何（几何唯一来源仍是布局核）。
  // 必须跟 drawKind 分开——各个 case 里都 return，写在同一个函数末尾会永远执行不到
  // （第一版就是这样：图案没变，截图里根本看不出选中）。
  //
  // M2-AA：`underTabs` 时**不画**底部 4px 条。Tabs 的段已经被父盒的指示条标出来了，
  // 再叠一条 4px 粗条就是同一件事画两遍（而且两条会错位 2px：段底 vs 父底）。
  // 描边留着——它和指示条是两种强度，不是重复。
  function drawSel(ctx, b, underTabs) {
    if (!b.sel) return;
    const x = b.x * S, y = b.y * S, w = b.w * S, h = b.h * S;
    // M2-AC：段窄到 `TAB_SEL_MIN` 以下时 3px 环会吃满整格（2×3 > 段宽）→ 不画环。
    // 选中仍有父盒底部那条指示条（E99 的真源），环只是加强。
    if ((!underTabs) || b.w >= TAB_SEL_MIN) {
      ctx.save();
      ctx.strokeStyle = SEL;
      ctx.lineWidth = 3 * S;
      if (COMPAT) {
        rrPath(ctx, x + S, y + S, w - 2 * S, h - 2 * S, 8 * S);
      } else {
        ctx.beginPath();
        ctx.roundRect(x + S, y + S, w - 2 * S, h - 2 * S, 8 * S);
      }
      ctx.stroke();
      ctx.restore();
    }
    if (underTabs) return;
    ctx.fillStyle = SEL;
    ctx.fillRect(x + 8 * S, y + h - 4 * S, Math.max(0, w - 16 * S), 4 * S);
  }

  // M2-AA：父是 Tabs 时选中态只留描边（见 drawSel 的注释）。
  // 用盒表索引查父——`CLIP_INDEX` 本来就是这个索引，不另建一张。
  function underTabsOf(b) {
    if (!b.parent || !CLIP_INDEX) return false;
    const p = CLIP_INDEX.get(b.parent);
    return !!(p && p.kind === 'Tabs');
  }

  // M2-BI：悬停环（第 39 字段 hv）。1 逻辑像素内描边，色 = HOVER_RING（与 Pillow 侧同值），
  // 与焦点环同序（盒之后、后置层之前）、同一 clip 链约束；画在焦点环**之前**（焦点环 2px 覆盖它）。
  function drawHover(ctx, b) {
    if (b.hv !== true || b.vis === false) return;
    const paint = () => {
      const x = b.x * S, y = b.y * S, w = b.w * S, h = b.h * S, t = HOVER_W * S;
      ctx.fillStyle = HOVER_RING;
      ctx.fillRect(x, y, w, t);
      ctx.fillRect(x, y + h - t, w, t);
      ctx.fillRect(x, y, t, h);
      ctx.fillRect(x + w - t, y, t, h);
    };
    if (b.clip) {
      const r = clipRectOf(b);
      if (r) {
        ctx.save();
        ctx.beginPath();
        ctx.rect(r[0], r[1], r[2], r[3]);
        ctx.clip();
        paint();
        ctx.restore();
        return;
      }
    }
    paint();
  }

  // M2-BJ：按下环（第 40 字段 pr）。2 逻辑像素内描边，色 = PRESS_RING（与 Pillow 侧同值），
  // 与悬停环/焦点环同序（盒之后、后置层之前）、同一 clip 链约束；画在悬停环之后、焦点环之前。
  function drawPress(ctx, b) {
    if (b.pr !== true || b.vis === false) return;
    const paint = () => {
      const x = b.x * S, y = b.y * S, w = b.w * S, h = b.h * S, t = PRESS_W * S;
      ctx.fillStyle = PRESS_RING;
      ctx.fillRect(x, y, w, t);
      ctx.fillRect(x, y + h - t, w, t);
      ctx.fillRect(x, y, t, h);
      ctx.fillRect(x + w - t, y, t, h);
    };
    if (b.clip) {
      const r = clipRectOf(b);
      if (r) {
        ctx.save();
        ctx.beginPath();
        ctx.rect(r[0], r[1], r[2], r[3]);
        ctx.clip();
        paint();
        ctx.restore();
        return;
      }
    }
    paint();
  }

  // M2-BE：焦点环（第 38 字段 fo）。2 逻辑像素内描边，色 = INK（与 Pillow 侧同值），
  // 画完本组全部盒之后、后置层之前（与 Pillow render 的 draw_sel 后一趟同序）；
  // 受 scroll clip 约束（clipRectOf 与绘制/命中同一真源）。
  function drawFocus(ctx, b) {
    if (b.fo !== true || b.vis === false) return;
    const paint = () => {
      const x = b.x * S, y = b.y * S, w = b.w * S, h = b.h * S, t = 2 * S;
      ctx.fillStyle = INK;
      ctx.fillRect(x, y, w, t);
      ctx.fillRect(x, y + h - t, w, t);
      ctx.fillRect(x, y, t, h);
      ctx.fillRect(x + w - t, y, t, h);
    };
    if (b.clip) {
      const r = clipRectOf(b);
      if (r) {
        ctx.save();
        ctx.beginPath();
        ctx.rect(r[0], r[1], r[2], r[3]);
        ctx.clip();
        paint();
        ctx.restore();
        return;
      }
    }
    paint();
  }

  function drawBox(ctx, b) {
    // M2-B：滚出视口的不画（盒表里还在，是为了滚回来能复原）
    if (b.vis === false) return;
    if (b.clip) {
      // 按最近滚动祖先的视口裁一刀：ctx.save/clip 是浏览器自己的能力，不需要我们算行宽
      return drawClipped(ctx, b);
    }
    drawKind(ctx, b);
    drawSel(ctx, b, underTabsOf(b));
  }

  // M2-AA：`Tabs` 的分隔线与指示条必须在**所有盒之后**画。
  //
  // 段是真子盒，子盒有自己的底色；主循环里父先于子，父画的竖线落在子盒区域里会被
  // 子盒底色盖掉（M2-Z 那版没有真子盒，所以一直没暴露）。所以分两层：
  // 底色/基线在主循环（子盒叠上去，底部 4px 空隙正好露出），竖线/指示条后置。
  //
  // 位置只认子盒（E87 单一真源）：布局核已把边界算好，这里不再按 `tabs` 等分一次
  // ——两个后端各等分一遍，就是两份会漂移的真源。
  // 无子时回落 1.28.0 旧语义（画 `count` 个空槽），M2-Z 那 8 格验收图零回归。
  function overlayTabs(ctx, boxes) {
    const kidsOf = new Map();
    for (const b of boxes) {
      if (b.parent) {
        if (!kidsOf.has(b.parent)) kidsOf.set(b.parent, []);
        kidsOf.get(b.parent).push(b);
      }
    }
    for (const b of boxes) {
      if (b.kind !== 'Tabs' || b.vis === false) continue;
      const y = b.y * S, w = b.w * S, h = b.h * S;
      // 被滚动祖先裁着的 Tabs 也要裁这一层，否则指示条会画到视口外去
      // ——「有裁剪声明却不裁」正是本项目反复栽的那一类。
      const r = b.clip ? clipRectOf(b) : null;
      if (r) {
        ctx.save();
        ctx.beginPath();
        ctx.rect(r[0], r[1], r[2], r[3]);
        ctx.clip();
      }
      const kids = (kidsOf.get(b.id) || []).filter(k => k.vis !== false);
      if (kids.length > 0) {
        for (let i = 1; i < kids.length; i++) {
          const k = kids[i];
          if (k.w * S < 4 * S) continue;   // 1px 线挤在 2–3px 格里只会糊成一条灰带
          ctx.fillStyle = MUTED;
          ctx.fillRect(k.x * S, y + 8 * S, S, h - 12 * S);
        }
        const act = kids.filter(k => k.sel)[0];
        if (act) {
          ctx.fillStyle = PRIMARY;
          ctx.fillRect(act.x * S, y + h - 2 * S, act.w * S, 2 * S);
        }
        if (r) ctx.restore();
        continue;
      }
      const n0 = b.tabs | 0;
      if (n0 < 1) {
        if (r) ctx.restore();
        continue;
      }
      const x = b.x * S;
      for (let i = 1; i < n0; i++) {
        const lx = x + Math.trunc((w * i) / n0);
        const rx = x + Math.trunc((w * (i + 1)) / n0);
        if (rx - lx >= 4 * S) {
          ctx.fillStyle = MUTED;
          ctx.fillRect(lx, y + 8 * S, S, h - 12 * S);
        }
      }
      const t0 = b.tab | 0;
      const ax = x + Math.trunc((w * t0) / n0);
      const bx = x + Math.trunc((w * (t0 + 1)) / n0);
      ctx.fillStyle = PRIMARY;
      ctx.fillRect(ax, y + h - 2 * S, bx - ax, 2 * S);
      if (r) ctx.restore();
    }
  }

  // M2-AR：滚动条是**视口的装饰**，不是布局节点：没有子、不参与 sizeof、不进 clip 链。
  // 与 `overlayTabs` 同一个位置（全部盒之后），因为它要压在内容之上。
  //
  // 几何全部读盒（E87）：`barY` 是相对视口顶的量、`barH` 是长度，两者都由库侧的
  // `bar_geometry` 算好。这里只做两件事：把相对的 `barY` 加上视口 y，把宽度与边距
  // 摊成常量——不再算一次比例（两侧各算一次比例必然漂，E72）。
  //
  // 三种「不画」：`bar` 空串（Hidden / 内容不超 / 非 ScrollView）、`barH <= 0`（两者恒同时
  // 出现，但两处都判——只判一处的话，`barH` 被写成负数这种脏盒会画出倒条）、
  // `vis === false`（整个视口被外层滚了出去：它的条不该留在屏外那块坐标上）。
  function overlayBars(ctx, boxes) {
    for (const b of boxes) {
      if (b.kind !== 'ScrollView' || b.vis === false) continue;
      if (!b.bar || !(b.barH > 0)) continue;
      const bw = BAR_W[b.bar] || BAR_W.auto;
      const x = b.x + b.w - BAR_PAD - bw;
      const y = b.y + (b.barY | 0);
      // 被滚动祖先裁着的视口也要裁这一层：条本身在视口内，但**外围视口**可能是另一层
      // （嵌套滚动的内层条贴着内层视口底时，外层把内层推出屏就只剩半条）——
      // 与 `overlayTabs` 同一口径；不裁就是「有裁剪声明却不裁」，本项目栽过的那一类。
      const r = b.clip ? clipRectOf(b) : null;
      if (r) {
        ctx.save();
        ctx.beginPath();
        ctx.rect(r[0], r[1], r[2], r[3]);
        ctx.clip();
      }
      ctx.fillStyle = BAR_INK;
      ctx.fillRect(x * S, y * S, bw * S, b.barH * S);
      if (r) ctx.restore();
    }
  }

  // 裁剪要拿祖先的矩形，而 drawBox 只有一个盒——用 findClip 在盒表上查。
  // 盒表是数组且父在前（布局核按 depth 先序发），所以「按需查」比预先建索引便宜。
  let CLIP_INDEX = null;
  // M2-AQ：裁剪是**一层一层**的。嵌套滚动（ScrollView 套 ScrollView）时 `b.clip` 只记最近那一层，
  // 外层视口要靠 parent 链上溯补上——盒表的 `vis` 与观测器（tools/canvas_kind.py）一直是逐层判的，
  // 绘制端只裁一层，于是「滚出外层视口、仍与内层视口相交」的那段被画到了外层视口之外
  // （起点实测：`.csiv/_probe_nest_px.py` 的 band(0..12) 在 `scroll=outer:60,inner:48` 下 0.0175，无偏移 0.0000）。
  // 轴对齐矩形的交集仍是矩形，所以合成一个 rect 只 clip 一次（不引入嵌套 save/restore）。
  function clipRectOf(b) {
    if (!CLIP_INDEX) return null;
    const a = CLIP_INDEX.get(b.clip);
    if (!a) return null;
    let x0 = a.x, y0 = a.y, x1 = a.x + a.w, y1 = a.y + a.h;
    let cur = a.parent ? CLIP_INDEX.get(a.parent) : null;
    let guard = 0;
    while (cur && guard++ < 512) {
      if (cur.kind === 'ScrollView') {
        if (cur.x > x0) x0 = cur.x;
        if (cur.y > y0) y0 = cur.y;
        if (cur.x + cur.w < x1) x1 = cur.x + cur.w;
        if (cur.y + cur.h < y1) y1 = cur.y + cur.h;
      }
      cur = cur.parent ? CLIP_INDEX.get(cur.parent) : null;
    }
    // 空交集 = 这块内容在某一层视口里完全不可见：宽高给 0，浏览器自然一个像素都不画
    if (x1 <= x0 || y1 <= y0) return [x0 * S, y0 * S, 0, 0];
    return [x0 * S, y0 * S, (x1 - x0) * S, (y1 - y0) * S];
  }
  function drawClipped(ctx, b) {
    const r = clipRectOf(b);
    if (!r) { drawKind(ctx, b); drawSel(ctx, b, underTabsOf(b)); return; }
    ctx.save();
    ctx.beginPath();
    ctx.rect(r[0], r[1], r[2], r[3]);
    ctx.clip();
    drawKind(ctx, b);
    drawSel(ctx, b, underTabsOf(b));
    ctx.restore();
  }

  // M2-W：整屏级遮罩的分趟（E93）。
  // **不许**在 `case 'Dialog'` 里就地铺一层——那会隐式依赖「Dialog 之后没有非后代盒」
  // 这个盒序事实，而盒序是布局核的实现细节、契约里没有。这里改成沿 `parent` 链
  // 上溯到根判可达性：凡祖先里有遮罩 Dialog 的盒，都属于「盖在遮罩之上」的那一趟。
  // 返回 null = 本屏没有遮罩，调用方走原来的单趟（既有像素逐字节不变）。
  function maskSplit(boxes) {
    const ids = new Set(boxes.filter(b => b.mask === true && b.vis !== false).map(b => b.id));
    if (!ids.size) return null;
    const idx = CLIP_INDEX || new Map(boxes.map(b => [b.id, b]));
    const under = (b) => {
      let p = b.parent, guard = 0;
      while (p && guard++ < 64) {
        if (ids.has(p)) return true;
        const a = idx.get(p);
        if (!a) return false;
        p = a.parent;
      }
      return false;
    };
    const outer = [], inner = [];
    boxes.forEach(b => { (ids.has(b.id) || under(b) ? inner : outer).push(b); });
    return { outer, inner };
  }

  // M2-AA：宿主**只需要**这一个入口。`drawBox` 是「一个盒」，但一屏的绘制不是
  // 「对每个盒调一次 drawBox」——Tabs 的竖线/指示条必须压在全部盒之上。
  // 把这层顺序藏进 `paintAll`，宿主就没有「漏调 overlayTabs」这条路可走
  // （本项目栽过十三次「闸门认、链路不认」，最典型的就是靠调用方自觉）。
  // M2-BA（借 CUI 的浮层层序）：后置层（Tabs 指示条 / 滚动条）**随它所在的遮挡层**画。
  // 遮罩下的后置层先于遮罩 → 与它压着的盒一起被蒙灰；遮罩上的后置层照原样在上面。
  // 不能「全部后置层一律最后画」——那会让遮罩下的一条指示条/滚动条绕过整屏遮罩。
  function paintGroup(ctx, boxes) {
    boxes.forEach(b => drawBox(ctx, b));
    boxes.forEach(b => drawHover(ctx, b));
    boxes.forEach(b => drawPress(ctx, b));
    boxes.forEach(b => drawFocus(ctx, b));
    overlayTabs(ctx, boxes);
    overlayBars(ctx, boxes);
  }

  function paintAll(ctx, boxes) {
    CLIP_INDEX = new Map(boxes.map(b => [b.id, b]));
    paintGroup(ctx, boxes);
    CLIP_INDEX = null;
  }

  function figure(doc) {
    const boxes = doc.boxes;
    const W = Math.max(...boxes.map(b => b.x + b.w), 1);
    const H = Math.max(...boxes.map(b => b.y + b.h), 1);
    const cv = document.createElement('canvas');
    cv.width = W * S; cv.height = H * S;
    cv.style.width = W + 'px'; cv.style.height = H + 'px';
    const ctx = cv.getContext('2d');
    ctx.fillStyle = '#ffffff'; ctx.fillRect(0, 0, cv.width, cv.height);
    CLIP_INDEX = new Map(boxes.map(b => [b.id, b]));
    const split = maskSplit(boxes);
    if (!split) {
      paintAll(ctx, boxes);
    } else {
      paintGroup(ctx, split.outer);
      // 同屏多个遮罩只铺一次、不叠 alpha（规格卡 §3.4）：两次 blend 得 0.70，
      // 而「叠几层」在契约里还没定义，先定成一层，两个后端才不会各算各的。
      ctx.fillStyle = MASK_FILL;
      ctx.fillRect(0, 0, cv.width, cv.height);
      paintGroup(ctx, split.inner);
    }
    CLIP_INDEX = null;
    const vis = boxes.filter(b => b.vis === false).length;
    const fig = document.createElement('figure');
    const cap = document.createElement('figcaption');
    cap.textContent = `${doc.screen} · ${boxes.length} 盒${vis ? `（${vis} 个已滚出视口）` : ''} · ${W}×${H}`;
    fig.appendChild(cap); fig.appendChild(cv);
    return { fig, W };
  }

  function mount(docs, gridId, statsId) {
    const grid = document.getElementById(gridId || 'grid');
    let over = 0;
    docs.forEach(d => {
      const { fig, W } = figure(d);
      grid.appendChild(fig);
      if (d.boxes.some(b => b.x < 0 || b.y < 0 || b.x + b.w > W + 1)) over += 1;
    });
    const stats = document.getElementById(statsId || 'stats');
    const total = docs.reduce((a, d) => a + d.boxes.length, 0);
    stats.textContent = `屏数 ${docs.length} · 越界 ${over} · 盒合计 ${total}`;
    document.title = `Lumen ${docs.length} 屏 · 越界 ${over}`;
    return { screens: docs.length, over, boxes: total };
  }

  // 帧时间实测：用一个画布反复重绘全部屏，量「一次完整重绘」的墙钟时间。
  // 只量绘制（几何已在 MoonBit 侧算完），不量布局——这是 M0 出关判据要的口径。
  function bench(docs, passes) {
    const W = Math.max(...docs.map(d => Math.max(...d.boxes.map(b => b.x + b.w))));
    const H = Math.max(...docs.map(d => Math.max(...d.boxes.map(b => b.y + b.h))));
    const cv = document.createElement('canvas');
    cv.width = W * S; cv.height = H * S;
    const ctx = cv.getContext('2d');
    const drawAll = () => {
      docs.forEach(d => {
        ctx.clearRect(0, 0, cv.width, cv.height);
        CLIP_INDEX = new Map(d.boxes.map(b => [b.id, b]));
        d.boxes.forEach(b => drawBox(ctx, b));
        overlayTabs(ctx, d.boxes);
        overlayBars(ctx, d.boxes);
      });
      CLIP_INDEX = null;
    };
    drawAll();                                   // 预热，避免首帧编译开销污染样本
    const passes2 = passes || 200;               // 次数要够多，否则被 performance.now 的 0.1ms 量化吃掉
    const t0 = performance.now();
    for (let i = 0; i < passes2; i++) drawAll();
    const total = performance.now() - t0;
    const ms = total / passes2;                   // 一次「8 屏全画」的毫秒数
    return { total, passes: passes2, ms, perScreen: ms / docs.length, quantized: total < 2 };
  }

  // M2-W：`maskSplit` 也导出——它是唯一「不靠像素也判得了」的纯函数，
  // check_api 的 31i 直接拿它喂盒表验分组（源码审计只能看到语法，看不到语义）。
  // M2-AA：`paintAll` 是宿主唯一需要的入口（内部含 Tabs 的后置层）；
  // `overlayTabs` 单独导出只为门禁能只喂一个盒、只看那几笔。
  // M2-AC：`tabsFit` / `tabsTextW` 也导出——判定表与字宽估算都是两侧唯一会漂移的东西，
  // 门禁逐组比对（P82）。
  // M2-AH：`FONT` 也导出——判据要拿**同一个字体串**去量 advance（`measureText`），
  // 不导出就只能观测器里再抄一份，抄一份就多一份会漂的事实（规则 13①）。
  window.LumenCanvas = { mount, drawBox, paintAll, overlayTabs, overlayBars, bench, maskSplit, tabsFit, tabsTextW, FONT,
    compat: COMPAT, textOk: TEXT_OK };
})();


