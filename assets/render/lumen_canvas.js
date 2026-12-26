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
        MASK_FILL = 'rgba(17,24,39,0.45)';
  const FONT = '"Microsoft YaHei","PingFang SC",sans-serif';

  function rr(ctx, x, y, w, h, r, fill, stroke) {
    r = Math.max(0, Math.min(r, w / 2, h / 2));
    ctx.beginPath();
    ctx.moveTo(x + r, y);
    ctx.arcTo(x + w, y, x + w, y + h, r);
    ctx.arcTo(x + w, y + h, x, y + h, r);
    ctx.arcTo(x, y + h, x, y, r);
    ctx.arcTo(x, y, x + w, y, r);
    ctx.closePath();
    if (fill) { ctx.fillStyle = fill; ctx.fill(); }
    if (stroke) { ctx.strokeStyle = stroke; ctx.lineWidth = S; ctx.stroke(); }
  }

  // M2-S：`weight` 是盒字段 `wt`（0 = 没写）。渲染只有两档——浏览器那边只有 `bold`
  // 关键字可用，没有真正的可变字重；把 700 说成「比 600 更粗」是做不到的承诺（同 D27）。
  function text(ctx, str, x, y, px, color, align, weight) {
    if (!str) return;
    const bold = weight && weight >= 600 ? 'bold ' : '';
    ctx.font = `${bold}${px * S}px ${FONT}`;
    ctx.fillStyle = color;
    ctx.textBaseline = 'top';
    ctx.textAlign = align || 'left';
    ctx.fillText(str, x, y);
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
        // M2-J：禁用优先于色调。`en == false` 时不再分 primary/danger——
        // 灰化要一眼看出「点不了」，而不是「点不了的危险按钮」。规则与 Pillow 替身同表。
        if (b.en === false) {
          rr(ctx, x, y, w, h, 8 * S, DIS_BG, DIS_LINE);
          text(ctx, label, x + w / 2, y + (h - 14 * S) / 2, 14, DIS_INK, 'center');
          return;
        }
        // M2-H：按 tone 取色（与 Pillow 替身同表）。声明侧的 variant 到这里已被库翻成绘制语汇。
        const tone = b.tone || 'primary';
        if (tone === 'danger') {
          rr(ctx, x, y, w, h, 8 * S, DANGER);
          text(ctx, label, x + w / 2, y + (h - 14 * S) / 2, 14, WHITE, 'center');
        } else if (tone === 'ghost') {
          rr(ctx, x, y, w, h, 8 * S, null, PRIMARY);
          text(ctx, label, x + w / 2, y + (h - 14 * S) / 2, 14, PRIMARY, 'center');
        } else if (tone === 'secondary') {
          rr(ctx, x, y, w, h, 8 * S, SECOND_BG, PRIMARY);
          text(ctx, label, x + w / 2, y + (h - 14 * S) / 2, 14, PRIMARY, 'center');
        } else {
          rr(ctx, x, y, w, h, 8 * S, PRIMARY);
          text(ctx, label, x + w / 2, y + (h - 14 * S) / 2, 14, WHITE, 'center');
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
        ctx.fillStyle = LINE; ctx.fillRect(x, y, w, Math.max(1, h)); return;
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
      case 'Avatar':
        ctx.beginPath();
        ctx.ellipse(x + w / 2, y + h / 2, w / 2, h / 2, 0, 0, Math.PI * 2);
        ctx.fillStyle = MUTED; ctx.fill(); return;
      case 'Icon':
        rr(ctx, x, y, w, h, 6 * S, MUTED); return;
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
        // 等分用**边界式**（E97）：`L(i) = x + w*i/n`、`R(i) = x + w*(i+1)/n`。
        // 不用累加（`L(i+1) = R(i)`）：每格的整数截断会逐格右偏，最后一格的右边界
        // 到不了 `x + w`，指示条与分隔线一起往左挤，格数越多偏得越明显。
        //
        // 三条限制：`tabs < 1` 不进这个分支（像素与 1.27.0 一致）；格宽 < 4*S 不画分隔
        // （1px 线挤在 2–3px 格里只会糊成一条灰带）；`tab` 不钳位——`E3` 已在声明侧拒掉越界。
        ctx.fillStyle = WHITE; ctx.fillRect(x, y, w, h);
        ctx.fillStyle = MUTED; ctx.fillRect(x, y + h - 2 * S, w, 2 * S);
        const n0 = b.tabs | 0;
        if (n0 >= 1) {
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
        }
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
      default:
        rr(ctx, x, y, w, h, 6 * S, MUTED);
    }
  }

  // M2-A 选中态：只加装饰，不动几何（几何唯一来源仍是布局核）。
  // 必须跟 drawKind 分开——各个 case 里都 return，写在同一个函数末尾会永远执行不到
  // （第一版就是这样：图案没变，截图里根本看不出选中）。
  function drawSel(ctx, b) {
    if (!b.sel) return;
    const x = b.x * S, y = b.y * S, w = b.w * S, h = b.h * S;
    ctx.save();
    ctx.strokeStyle = SEL;
    ctx.lineWidth = 3 * S;
    ctx.beginPath();
    ctx.roundRect(x + S, y + S, w - 2 * S, h - 2 * S, 8 * S);
    ctx.stroke();
    ctx.restore();
    ctx.fillStyle = SEL;
    ctx.fillRect(x + 8 * S, y + h - 4 * S, Math.max(0, w - 16 * S), 4 * S);
  }

  function drawBox(ctx, b) {
    // M2-B：滚出视口的不画（盒表里还在，是为了滚回来能复原）
    if (b.vis === false) return;
    if (b.clip) {
      // 按最近滚动祖先的视口裁一刀：ctx.save/clip 是浏览器自己的能力，不需要我们算行宽
      return drawClipped(ctx, b);
    }
    drawKind(ctx, b);
    drawSel(ctx, b);
  }

  // 裁剪要拿祖先的矩形，而 drawBox 只有一个盒——用 findClip 在盒表上查。
  // 盒表是数组且父在前（布局核按 depth 先序发），所以「按需查」比预先建索引便宜。
  let CLIP_INDEX = null;
  function clipRectOf(b) {
    if (!CLIP_INDEX) return null;
    const a = CLIP_INDEX.get(b.clip);
    return a ? [a.x * S, a.y * S, a.w * S, a.h * S] : null;
  }
  function drawClipped(ctx, b) {
    const r = clipRectOf(b);
    if (!r) { drawKind(ctx, b); drawSel(ctx, b); return; }
    ctx.save();
    ctx.beginPath();
    ctx.rect(r[0], r[1], r[2], r[3]);
    ctx.clip();
    drawKind(ctx, b);
    drawSel(ctx, b);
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
      boxes.forEach(b => drawBox(ctx, b));
    } else {
      split.outer.forEach(b => drawBox(ctx, b));
      // 同屏多个遮罩只铺一次、不叠 alpha（规格卡 §3.4）：两次 blend 会得到 0.70，
      // 而「叠几层」在契约里还没定义，先定成一层，两个后端才不会各算各的。
      ctx.fillStyle = MASK_FILL;
      ctx.fillRect(0, 0, cv.width, cv.height);
      split.inner.forEach(b => drawBox(ctx, b));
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
  window.LumenCanvas = { mount, drawBox, bench, maskSplit };
})();


