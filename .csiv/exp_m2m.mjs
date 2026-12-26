// M2-M 起点实验：on_change 到底跑不跑？enable/disable 动词存在吗？enabled 能不能被 state 改？
// 注意：lumen_render(source) 只吃一个参数，带 state 的观察必须走 lumen_dispatch(source, state, x, y)，
// 不点任何东西时传 (-1,-1)。
import fs from 'fs';

const api = new Function(
  fs.readFileSync('assets/render/lumen_api.js', 'utf8') + '; return {lumen_render, lumen_dispatch, lumen_version, lumen_layout};'
)();

const J = (s) => JSON.parse(s);
const box = (r, id) => r.boxes.find((b) => b.id === id);
const line = (t) => console.log(t);
const hr = () => line('─'.repeat(78));

line('API=' + api.lumen_version());
hr();

// 1) 页面写了 on_change:"enable:submit"，点 Checkbox 之后 submit 会变可用吗？
const srcA = [
  'Column { id: "root", spacing: 12, padding: 16 }',
  'Checkbox { id: "agree", parent_id: "root", label: "我已阅读并同意", on_change: "enable:submit" }',
  'Button { id: "submit", parent_id: "root", label: "提交", enabled: false }',
].join('\n');

const a0 = J(api.lumen_render(srcA));
line('[A] 首帧  submit.en=' + box(a0, 'submit').en + '  state=' + JSON.stringify(a0.state));
const agree0 = box(a0, 'agree');
const a1 = J(api.lumen_dispatch(srcA, a0.state, agree0.x + 8, agree0.y + 16));
line('[A] 点 agree  hit=' + a1.hit + ' kind=' + a1.kind + ' handled=' + a1.handled +
     ' state=' + JSON.stringify(a1.state) + ' submit.en=' + box(a1, 'submit').en);
line('[A] 结论：' + (box(a1, 'submit').en === false
  ? 'on_change 写了等于没写 —— 勾上了按钮还是禁用'
  : '响应了 on_change'));
hr();

// 2) enable / disable 动词存在吗？用 on_tap 直接触发看看
const srcB = [
  'Column { id: "root", spacing: 12, padding: 16 }',
  'Button { id: "opener", parent_id: "root", label: "开门", on_tap: "enable:b2" }',
  'Button { id: "b2", parent_id: "root", label: "目标", enabled: false }',
].join('\n');
const b0 = J(api.lumen_render(srcB));
const op = box(b0, 'opener');
const b1 = J(api.lumen_dispatch(srcB, b0.state, op.x + 8, op.y + 16));
line('[B] 点 opener(on_tap=enable:b2)  handled=' + b1.handled + ' blocked=' + b1.blocked +
     ' action=' + JSON.stringify(b1.action) + ' state=' + JSON.stringify(b1.state) +
     ' b2.en=' + box(b1, 'b2').en);
line('[B] 结论：' + (!b1.handled ? 'enable 不是动词 —— 整串不执行，静默失败' : 'enable 生效了'));
hr();

// 3) 宿主手写 disabled 段，库认得吗？（预期：当未知段保留，en 不动）
const srcC = srcB;
const c1 = J(api.lumen_dispatch(srcC, 'disabled=b2', -1, -1));
line('[C] state="disabled=b2"  → 回包 state=' + JSON.stringify(c1.state) + ' b2.en=' + box(c1, 'b2').en);
line('[C] 结论：' + (c1.state.includes('disabled=b2') && box(c1, 'b2').en === true
  ? '段被原样保留（unknown），但不影响 en —— 状态里无处表达「被禁用」'
  : 'disabled 已被识别'));
hr();

// 4) 现状对照：声明 enabled:false 的按钮点下去仍然 blocked=true（M2-J 的成果，不能被本段破坏）
const d1 = J(api.lumen_dispatch(srcA, a0.state, box(a0, 'submit').x + 8, box(a0, 'submit').y + 16));
line('[D] 点声明禁用的 submit  hit=' + d1.hit + ' blocked=' + d1.blocked + ' handled=' + d1.handled +
     ' state=' + JSON.stringify(d1.state));
line('[D] 结论：' + (d1.blocked === true && d1.handled === false ? 'M2-J 的拦截还在，本段不能破坏它' : '拦截失效！'));
hr();
