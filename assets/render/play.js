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
    const t0 = performance.now();
    const r = JSON.parse(window.lumen_render(ta.value));
    // M2-G：render 现在把「这一帧的初态」一起回（源码里 `visible:false` 折成的 hidden）。
    // 没有外部传入的 state 时就用它——否则首帧画的是「初始不可见」，一点击却把它们全放出来。
    if (!state && r.state) state = r.state;
    // render 不带状态，所以这里按「当前 state」再过一次 dispatch（点屏外=只取几何），
    // 保证「重画」后选中态和隐藏态都没丢——否则一按运行界面就跳回默认形态。
    const d = state ? JSON.parse(window.lumen_dispatch(ta.value, state, -9, -9)) : null;
    if (d) {
      paint({ version: r.version, mounted: r.mounted, rejected: r.rejected, deferred: r.deferred, diags: r.diags, boxes: d.boxes }, performance.now() - t0);
    } else {
      paint(r, performance.now() - t0);
    }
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
    const d = tap(
      Math.round((ev.clientX - rect.left) / rect.width * c.width),
      Math.round((ev.clientY - rect.top) / rect.height * c.height),
    );
    // 点中输入框才聚焦。命中谁由 MoonBit 说了算（d.id 来自 hit），不在页面重算一遍。
    const b = d.hit ? d.boxes.find((x) => x.id === d.id) : null;
    if (b && b.kind === 'TextField') focusField(b);
    else blurField();
  });

  // ---- M2-C 受控输入 ----
  // 真值只有一份，在状态串的 value 段里；这里不存任何「本地文本」。
  // 用隐藏 input 收键盘/输入法：IME 组字过程中 keydown 拿到的是拼音，只有 input 事件
  // 给出的 value 才是「输入之后的整串」——正好就是 lumen_input 要的那个参数。
  let focusId = null;
  const ime = document.createElement('input');
  ime.type = 'text';
  ime.autocomplete = 'off';
  ime.setAttribute('aria-hidden', 'true');
  ime.style.cssText = 'position:fixed;left:-9999px;top:0;width:1px;height:1px;opacity:0;border:0';
  document.body.appendChild(ime);

  function focusField(b) {
    focusId = b.id;
    ime.value = b.ph ? '' : (b.label || '');
    ime.focus();
    const n = ime.value.length;
    try { ime.setSelectionRange(n, n); } catch (e) { /* 老浏览器不支持就算了 */ }
    diag.textContent += `\n[focus ${b.id}] 可输入（placeholder=${JSON.stringify(b.ph ? b.label : '')}）`;
  }

  function blurField() {
    if (focusId) diag.textContent += `\n[blur ${focusId}] 失焦（值已留在状态里）`;
    focusId = null;
    ime.blur();
  }

  function typeInto(target, text) {
    const t0 = performance.now();
    const r = JSON.parse(window.lumen_input(ta.value, state, target, text));
    const ms = performance.now() - t0;
    window.__LAST_INPUT = r;
    if (!r.handled) {
      diag.textContent += `\n[input ${target}] 未生效（不是输入框，或 on_change 失败整次回滚）· 状态 ${r.state || '(空)'}`;
      return r;
    }
    state = r.state;
    paint({ version: r.version, mounted: null, rejected: null, deferred: null, diags: [], boxes: r.boxes }, ms);
    const b = r.boxes.find((x) => x.id === target);
    diag.textContent += `\n[input ${target}] 文本 ${JSON.stringify(text)} → 显示 ${JSON.stringify(b && b.label)} · 状态 ${state || '(空)'}`;
    return r;
  }

  ime.addEventListener('input', () => {
    if (!focusId) return;
    typeInto(focusId, ime.value);
  });

  function show(i) {
    idx = (i + corpus.length) % corpus.length;
    ta.value = corpus[idx].source;
    // M2-G：初态由库给（`visible:false` / `selected:true` 折成 state，render 一起回）。
    // 这里原来写死了「09_tabs 的初始状态」——那正是 D24 的根源：宿主被迫懂屏的内容。
    state = '';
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
  const params = new URLSearchParams(location.search);
  const qs = params.get('state');
  if (qs) {
    state = decodeURIComponent(qs);
    render();
  }
  const q = params.get('tap');
  if (q) {
    const [x, y] = q.split(',').map(Number);
    tap(x, y);
  }
  // play.html?type=bio:写代码的人 用脚本打一次字（无头截图也要留得下证据）
  const qType = params.get('type');
  if (qType) {
    const i = qType.indexOf(':');
    if (i > 0) typeInto(qType.slice(0, i), qType.slice(i + 1));
    else diag.textContent += `\n[type] 参数格式应为 id:text，收到 ${JSON.stringify(qType)}`;
  }
  window.__PLAY = { render, show, tap, type: typeInto, version: ver };
})();

