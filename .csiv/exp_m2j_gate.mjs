// 规格卡 M2-J §4/§7 里两句「闸门已经做到」的断言，实测一下再落笔（D27 的教训：别凭想象写）
import fs from 'fs';
const api = fs.readFileSync('assets/render/lumen_api.js', 'utf8');
globalThis.window = globalThis;
eval(api);

const t1 = ['Column { id: "root" }', 'Text { id: "t", parent_id: "root", text: "x", enabled: false }'].join('\n');
const r1 = JSON.parse(lumen_render(t1));
console.log('Text 写 enabled →', 'rejected=' + r1.rejected, 'diags=' + JSON.stringify(r1.diags.map((d) => d.code + ':' + d.msg)));

const t2 = ['Column { id: "root" }', 'Button { id: "b", parent_id: "root", label: "x", enabled: "no" }'].join('\n');
const r2 = JSON.parse(lumen_render(t2));
console.log('enabled: "no" →', 'rejected=' + r2.rejected, 'diags=' + JSON.stringify(r2.diags.map((d) => d.code)));

const t3 = ['Column { id: "root" }', 'Button { id: "b", parent_id: "root", label: "x" }', 'Text { id: "c", parent_id: "b", text: "想挂在按钮下面" }'].join('\n');
const r3 = JSON.parse(lumen_render(t3));
console.log('往 Button 里挂子 →', 'rejected=' + r3.rejected, 'diags=' + JSON.stringify(r3.diags.map((d) => d.code)));
