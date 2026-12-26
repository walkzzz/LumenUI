// 快测：state 的 value 段会不会覆盖 ProgressBar 的声明 value？（影响 E72 措辞）
import fs from 'node:fs';
const api = new Function(
  fs.readFileSync('assets/render/lumen_api.js', 'utf8') + '; return { lumen_render };')();

const mk = (v) => [
  'Column { id: "root", spacing: 10, padding: 16 }',
  `ProgressBar { id: "p", parent_id: "root", value: ${v}, total: 100 }`,
].join('\n');
const prog = (v, st) => JSON.parse(api.lumen_render(mk(v), st)).boxes.find((b) => b.id === 'p').prog;

console.log('声明 value:40                -> prog =', prog(40));
console.log('声明 value:40 + state p:90   -> prog =', prog(40, 'value=p:90'));
console.log('声明 value:40 + state p:ab   -> prog =', prog(40, 'value=p:ab'));
console.log('声明 value:40 + state p:9999 -> prog =', prog(40, 'value=p:9999'));

// Slider 同测（现状恒 0，验证注入确实发生了）
const sm = (v) => [
  'Column { id: "root", spacing: 10, padding: 16 }',
  `Slider { id: "s", parent_id: "root", value: ${v} }`,
].join('\n');
const sbox = (v, st) => JSON.parse(api.lumen_render(sm(v), st)).boxes.find((b) => b.id === 's');
console.log('Slider value:80 回包 state  =', JSON.stringify(JSON.parse(api.lumen_render(sm(80), 'value=s:90')).state));
console.log('Slider value:80 + s:90     -> prog =', sbox(80, 'value=s:90').prog);
