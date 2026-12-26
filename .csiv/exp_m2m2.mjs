// M2-M 起点实验 2：修正 [C] 的判据 —— 用「声明里没写 enabled」的按钮，才看得出 disabled 段有没有用
// 判据纪律（E55）：要判「某段是否影响某字段」，必须让其他来源（声明）保持中性。
import fs from 'fs';

const api = new Function(
  fs.readFileSync('assets/render/lumen_api.js', 'utf8') + '; return {lumen_render, lumen_dispatch, lumen_version};'
)();

const J = (s) => JSON.parse(s);
const box = (r, id) => r.boxes.find((b) => b.id === id);

// 三态对照：同一个按钮，只改 state 里有没有 `disabled=` 段
const src = [
  'Column { id: "root", spacing: 12, padding: 16 }',
  'Button { id: "b", parent_id: "root", label: "目标" }',   // 声明里完全没写 enabled
].join('\n');

const r0 = J(api.lumen_render(src));
const s1 = J(api.lumen_dispatch(src, 'disabled=b', -1, -1));
const s2 = J(api.lumen_dispatch(src, 'hidden=x', -1, -1));

console.log('声明未写 enabled 的按钮：');
console.log('  render            → en=' + box(r0, 'b').en);
console.log('  state="disabled=b"→ en=' + box(s1, 'b').en + '  回包 state=' + JSON.stringify(s1.state));
console.log('  state="hidden=x"  → en=' + box(s2, 'b').en);
console.log();
console.log('结论：' + (
  box(s1, 'b').en === true && s1.state.includes('disabled=b')
    ? 'disabled 段被当未知段原样保留，但对 en 毫无作用 —— 状态里根本没有「被禁用」这个位置'
    : '（意外）disabled 生效了'
));

// 对照：声明 enabled:false 的按钮，无论如何都 en=false（声明是唯一来源）
const src2 = [
  'Column { id: "root", spacing: 12, padding: 16 }',
  'Button { id: "b2", parent_id: "root", label: "目标", enabled: false }',
].join('\n');
const t0 = J(api.lumen_render(src2));
const t1 = J(api.lumen_dispatch(src2, '', -1, -1));
console.log('声明 enabled:false 的按钮：render en=' + box(t0, 'b2').en + '，state="" 时 en=' + box(t1, 'b2').en);
console.log('结论：en 完全由声明决定，state 里没有它的位置 —— 这正是 M2-G 修 sel、M2-L 修 on 之前同一个病');
