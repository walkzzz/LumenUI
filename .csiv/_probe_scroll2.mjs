import fs from 'node:fs';
import vm from 'node:vm';

const API = 'D:/forMoonbit365/LumenUI/assets/render/lumen_api.js';
vm.runInThisContext(fs.readFileSync(API, 'utf8'), { filename: API });

const corpus = JSON.parse(globalThis.lumen_corpus());
const scr = corpus.find((s) => s.name === '10_feed');
const src = scr.source;

function run(state) {
  return JSON.parse(globalThis.lumen_dispatch(src, state, -9, -9));
}

const off = run('');
const on = run('scroll=feed:68');
const clamp = run('scroll=feed:999');
const half = run('scroll=feed:28');

console.log('state echoed: off=%j on=%j clamp=%j', off.state, on.state, clamp.state);
for (const [tag, r] of [['off', off], ['on68', on], ['clamp999', clamp], ['on28', half]]) {
  const kids = r.boxes.filter((b) => b.parent === 'feed');
  const vis = kids.filter((b) => b.vis).length;
  console.log(
    `${tag.padEnd(9)} boxes=${r.boxes.length} kids=${kids.length} visKids=${vis} ` +
    kids.map((b) => `${b.id}@${b.y}${b.vis ? '' : '(x)'}`).join(' ') +
    `  feedClip=${kids[0] && kids[0].clip}`
  );
}
const f1o = off.boxes.find((b) => b.id === 'f1');
const f1n = on.boxes.find((b) => b.id === 'f1');
const f6n = on.boxes.find((b) => b.id === 'f6');
const feed = on.boxes.find((b) => b.id === 'feed');
console.log('f1 off y=', f1o.y, ' on y=', f1n.y, ' delta=', f1o.y - f1n.y);
console.log('feed y=', feed.y, 'h=', feed.h, ' f1 on y=', f1n.y, ' f1 h=', f1n.h, ' f6 on y=', f6n.y, 'vis=', f6n.vis);
console.log('max scroll (content-feed.h) =', 288 - 220);
