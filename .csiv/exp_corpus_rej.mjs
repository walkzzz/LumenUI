import fs from 'fs';
const code = fs.readFileSync('assets/render/lumen_api.js', 'utf8');
const api = new Function(code + '; return {lumen_corpus, lumen_render};')();
const corpus = JSON.parse(api.lumen_corpus());
let rej = 0, boxes = 0;
for (const c of corpus) {
  const r = JSON.parse(api.lumen_render(c.source));
  boxes += r.boxes.length;
  if (r.rejected !== 0) {
    rej += 1;
    console.log(`### ${c.name}  rejected=${r.rejected} boxes=${r.boxes.length}`);
    for (const d of r.diags) console.log('   ', JSON.stringify(d));
  }
}
console.log(`screens=${corpus.length} boxes=${boxes} rejectedScreens=${rej}`);
