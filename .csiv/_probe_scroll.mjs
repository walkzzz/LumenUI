import fs from 'node:fs';
import vm from 'node:vm';

const API = 'D:/forMoonbit365/LumenUI/assets/render/lumen_api.js';
vm.runInThisContext(fs.readFileSync(API, 'utf8'), { filename: API });

const corpus = JSON.parse(globalThis.lumen_corpus());
const scr = corpus.find((s) => s.name === '10_feed');
if (!scr) { console.log('no 10_feed'); process.exit(1); }
console.log('screen 10_feed, source lines:', scr.source.split('\n').length);

const b0 = JSON.parse(globalThis.lumen_dispatch(scr.source, '', -9, -9)).boxes;
const r1 = JSON.parse(globalThis.lumen_dispatch(scr.source, 'scroll=feed:96', -9, -9));
const b1 = r1.boxes;
console.log('handled=', r1.handled, 'hit=', r1.hit, 'state=', r1.state);
console.log('boxes 0:', b0.length, ' boxes 1:', b1.length);

const feed0 = b0.find((b) => b.id === 'feed');
const feed1 = b1.find((b) => b.id === 'feed');
console.log('feed box off :', JSON.stringify(feed0));
console.log('feed box on  :', JSON.stringify(feed1));

const kids = b0.filter((b) => b.parent_id === 'feed');
console.log('feed children:', kids.length);
for (const k of kids.slice(0, 6)) {
  const n = b1.find((b) => b.id === k.id);
  console.log(`  ${k.id.padEnd(14)} off y=${k.y} h=${k.h} vis=${k.vis}   on y=${n.y} h=${n.h} vis=${n.vis} clip=${n.clip}`);
}
const vis0 = b0.filter((b) => b.parent_id === 'feed' && b.vis).length;
const vis1 = b1.filter((b) => b.parent_id === 'feed' && b.vis).length;
console.log('visible children: off=', vis0, ' on=', vis1);
