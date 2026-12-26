import fs from 'fs';
const code = fs.readFileSync('assets/render/lumen_api.js', 'utf8');
const api = new Function(code + '; return {lumen_render, lumen_dispatch, lumen_version};')();

const cases = {
  'Tabs（含 active）': [
    'Column { id: "root", spacing: 0 }',
    'Tabs { id: "tabs", parent_id: "root", active: 1, count: 3 }',
  ],
  'Tabs（不写 active）': [
    'Column { id: "root", spacing: 0 }',
    'Tabs { id: "tabs", parent_id: "root", count: 3 }',
  ],
  'Checkbox（checked: true）': [
    'Column { id: "root", spacing: 0 }',
    'Checkbox { id: "cb", parent_id: "root", label: "记住我", checked: true }',
  ],
  'Switch（on: true）': [
    'Column { id: "root", spacing: 0 }',
    'Switch { id: "sw", parent_id: "root", label: "通知", on: true }',
  ],
  '三个一起（看尺寸）': [
    'Column { id: "root", spacing: 8, padding: 16 }',
    'Tabs { id: "t", parent_id: "root", active: 0, count: 3 }',
    'Checkbox { id: "c", parent_id: "root", label: "勾我", checked: false }',
    'Switch { id: "s", parent_id: "root", label: "开关", on: false }',
    'Button { id: "b", parent_id: "root", label: "对照按钮" }',
  ],
};

for (const [name, lines] of Object.entries(cases)) {
  const r = JSON.parse(api.lumen_render(lines.join('\n')));
  console.log('###', name);
  console.log('  rejected=', r.rejected, 'diags=', JSON.stringify(r.diags).slice(0, 200));
  for (const b of r.boxes) {
    console.log(`   ${b.id.padEnd(6)} ${b.kind.padEnd(9)} x=${b.x} y=${b.y} w=${b.w} h=${b.h} label="${b.label}"`);
  }
}
console.log('\nAPI=', api.lumen_version());
