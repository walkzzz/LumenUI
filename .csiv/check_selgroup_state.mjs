// 核对跨组 state 的原始字节：截图里 `selected=g1_a ⇄ b` 像是乱码，
// 必须先确认是「数据」问题还是「字体/渲染」问题——证据文件会骗人（D29 同族）。
import fs from 'fs';
const api = fs.readFileSync('assets/render/lumen_api.js', 'utf8');
globalThis.window = globalThis;
eval(api);
const src = [
  'Column { id: "root", spacing: 12, padding: 16 }',
  'Row { id: "r1", parent_id: "root", spacing: 8 }',
  'Row { id: "r2", parent_id: "root", spacing: 8 }',
  'Button { id: "g1_a", parent_id: "r1", label: "A", selected: true, variant: Ghost }',
  'Button { id: "g2_b", parent_id: "r2", label: "B", selected: true, variant: Ghost }',
].join('\n');
const r = JSON.parse(lumen_render(src));
console.log('state raw =', JSON.stringify(r.state));
console.log('codepoints =', [...r.state].map((c) => c + ':' + c.codePointAt(0).toString(16)).join(' '));
console.log('boxes =', r.boxes.map((b) => b.id + (b.sel ? '*' : '')).join(' '));
