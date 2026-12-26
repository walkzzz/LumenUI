const fs=require('fs'),vm=require('vm');
vm.runInThisContext(fs.readFileSync('assets/render/lumen_api.js','utf8'));
const src=["Column { id: \"root\", spacing: 0 }","Row { id: \"tabs\", parent_id: \"root\" }","Button { id: \"tab_a\", parent_id: \"tabs\", label: \"全部\", on_tap: \"select:tab_a;show:pa_a;hide:pa_b;hide:pa_c\" }","Button { id: \"tab_b\", parent_id: \"tabs\", label: \"已支付\", on_tap: \"select:tab_b;show:pa_b;hide:pa_a;hide:pa_c\" }","Text { id: \"pa_a\", parent_id: \"root\", text: \"全部\" }","Text { id: \"pa_b\", parent_id: \"root\", text: \"已支付\" }","Text { id: \"pa_c\", parent_id: \"root\", text: \"已取消\" }"].join("\n");
const r=JSON.parse(lumen_dispatch(src,"hidden=pa_c,pa_a;selected=tab_b",60,22));
console.log(JSON.stringify(r.boxes.find(b=>b.id==="tab_a")));
console.log('seltrue='+r.boxes.filter(b=>b.sel).length);
console.log('raw has sel field: '+ /"sel":/.test(lumen_layout(src)));
