# M2-Z 变异检验：10 条，每条前重建产物（E74），跑完恢复。
# 跑法：cd .csiv && python mut_m2z.py [MUT-3 ...]
import io, json, os, shutil, subprocess, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
CSIV = os.path.join(ROOT, '.csiv')
MOON = os.path.join(ROOT, 'probe', 'lumen-moon')

def read(p):
    """统一归一成 LF 处理；写回时按原行尾恢复（本项目 .mbt 与 .js 都是 CRLF，
    而多行锚点若带 \\r 就永远匹配不上——这一条已经让 M2-Z 的 5 条变异白跑过一轮）。"""
    with io.open(p, encoding='utf-8', newline='') as f:
        raw = f.read()
    crlf = '\r\n' in raw
    return raw.replace('\r\n', '\n'), crlf

def write(p, s, crlf):
    if crlf:
        s = s.replace('\n', '\r\n')
    with io.open(p, 'w', encoding='utf-8', newline='') as f:
        f.write(s)

def write(p, s, crlf=True):
    if crlf:
        s = s.replace('\n', '\r\n')
    with io.open(p, 'w', encoding='utf-8', newline='') as f:
        f.write(s)

def sh(args, cwd=ROOT, timeout=600):
    return subprocess.run(args, cwd=cwd, capture_output=True, text=True,
                          encoding='utf-8', errors='replace', timeout=timeout, shell=isinstance(args, str))

def rebuild(js=True, native=False):
    r = sh('moon build --target js --release', cwd=MOON)
    if r.returncode != 0:
        return f'moon build 失败：{(r.stderr or r.stdout)[-300:]}'
    shutil.copyfile(os.path.join(MOON, '_build/js/release/build/cmd/api/api.js'),
                    os.path.join(ROOT, 'assets/render/lumen_api.js'))
    return None

# 每条： (id, 文件, 原串, 替换串, 需要 moons, 检查器列表, 说明)
MUTS = []

L = os.path.join(MOON, 'layout.mbt')
C = os.path.join(MOON, 'check.mbt')
J = os.path.join(ROOT, 'assets/render/lumen_canvas.js')
P = os.path.join(ROOT, 'tools/paint_layout.py')

MUTS.append(('MUT-1', L,
  'fn tabs_of(node : Node) -> Int {\n  if node.kind != "Tabs" {\n    return -1\n  }\n  int_field(node.fields, "count", -1)\n}',
  'fn tabs_of(node : Node) -> Int {\n  int_field(node.fields, "count", -1)\n}',
  True, ['test'], 'tabs_of 不判 kind（任何组件写了 count 都进盒）'))

MUTS.append(('MUT-2', L,
  '  let n = tabs_of(node)\n  if n < 0 {\n    return -1\n  }\n  int_field(node.fields, "active", 0)',
  '  let n = tabs_of(node)\n  if n < 0 {\n    return -1\n  }\n  0',
  True, ['test', 'api'], 'tab_of 恒 0（active 声明被忽略）'))

MUTS.append(('MUT-3', L,
  '  let n = tabs_of(node)\n  if n < 0 {\n    return -1\n  }\n  int_field(node.fields, "active", 0)',
  '  let n = tabs_of(node)\n  int_field(node.fields, "active", -1)',
  True, ['test'], 'tab_of 缺省给 -1（不解析成 0）'))

MUTS.append(('MUT-4', J,
  '''          for (let i = 1; i < n0; i++) {
            const lx = x + Math.trunc((w * i) / n0);
            const rx = x + Math.trunc((w * (i + 1)) / n0);
            if (rx - lx >= 4 * S) {
              ctx.fillStyle = MUTED;
              ctx.fillRect(lx, y + 8 * S, S, h - 12 * S);
            }
          }
          const t0 = b.tab | 0;
          const ax = x + Math.trunc((w * t0) / n0);
          const bx = x + Math.trunc((w * (t0 + 1)) / n0);''',
  '''          let acc = x;
          let aw = x;
          for (let i = 1; i < n0; i++) {
            const lx = acc;
            const rx = lx + Math.trunc(w / n0);
            acc = rx;
            if (rx - lx >= 4 * S) {
              ctx.fillStyle = MUTED;
              ctx.fillRect(lx, y + 8 * S, S, h - 12 * S);
            }
          }
          const t0 = b.tab | 0;
          for (let i = 0; i < t0; i++) aw += Math.trunc(w / n0);
          const ax = aw;
          const bx = ax + Math.trunc(w / n0);''',
  False, ['api'], 'canvas 等分改累加式（E97 反例：分隔线与指示条都逐格偏移）'))

MUTS.append(('MUT-5', J,
  '''          ctx.fillStyle = PRIMARY;
          ctx.fillRect(ax, y + h - 2 * S, bx - ax, 2 * S);''',
  '''          ctx.fillStyle = PRIMARY;''',
  False, ['api'], 'canvas 不画指示条（只画分隔线）'))

MUTS.append(('MUT-6', J,
  '          for (let i = 1; i < n0; i++) {',
  '          for (let i = 1; i <= n0; i++) {',
  False, ['api'], 'canvas 分隔线多画一条（i <= n0，最后一条压在右边界）'))

MUTS.append(('MUT-7', J,
  '            if (rx - lx >= 4 * S) {',
  '            if (true) {',
  False, ['api'], 'canvas 去掉抽稀阈值（窄格也画线）'))

MUTS.append(('MUT-8', J,
  '          ctx.fillRect(ax, y + h - 2 * S, bx - ax, 2 * S);',
  '          ctx.fillRect(ax, y + h - 2 * S, w, 2 * S);',
  False, ['api'], 'canvas 指示条宽写成整盒宽（不是格宽）'))

MUTS.append(('MUT-9', C,
  '''          (Some(n), Some(a)) =>
            if a >= n {''',
  '''          (Some(n), Some(a)) =>
            if false {''',
  True, ['test'], 'E3 越界不拒（放行 count:2 active:5）'))

MUTS.append(('MUT-10', C,
  '''          (None, Some(a)) =>
            diags.push({
              code: "E3",''',
  '''          (Some(n2), Some(a)) =>
            diags.push({
              code: "E3",''',
  True, ['test'], 'E3 把「有 count」也当成缺 count 拒（合法组合被误杀）'))

MUTS.append(('MUT-11', P,
  '            if rx - lx >= 4 * SCALE:',
  '            if rx - lx >= 0:',
  False, ['paint'], 'Pillow 去掉抽稀阈值'))

MUTS.append(('MUT-12', P,
  '            d.rectangle((ax, y + h - 2 * SCALE, bx - 1, y + h - 1), fill=PRIMARY)',
  '            d.rectangle((ax, y + h - 2 * SCALE, ax + w - 1, y + h - 1), fill=PRIMARY)',
  False, ['paint'], 'Pillow 指示条宽写成整盒宽'))

MUTS.append(('MUT-13', P,
  '''            for i in range(1, n0):
                lx = x + (w * i) // n0
                rx = x + (w * (i + 1)) // n0''',
  '''            lx = x
            for i in range(1, n0):
                rx = lx + w // n0''',
  False, ['paint'], 'Pillow 等分改累加式（E97 反例，只偏分隔线）'))


def run_checks(kinds):
    res = {}
    for k in kinds:
        if k == 'test':
            r = sh('moon test --target js', cwd=MOON, timeout=900)
            out = (r.stdout or '') + (r.stderr or '')
            res['test'] = ('failed: 0' not in out, out.strip().splitlines()[-1] if out.strip() else '')
        elif k == 'api':
            r = sh(['node', 'tools/check_api.mjs'], timeout=900)
            res['api'] = (r.returncode != 0, (r.stdout or '').strip().splitlines()[-1])
        elif k == 'paint':
            r = sh([sys.executable, 'tools/check_paint.py'], timeout=1800)
            res['paint'] = (r.returncode != 0, (r.stdout or '').strip().splitlines()[-1])
    return res


only = [a for a in sys.argv[1:] if a.startswith('MUT-')]
results = {}
for mid, path, old, new, need_moon, kinds, desc in MUTS:
    if only and mid not in only:
        continue
    orig, crlf = read(path)
    if old not in orig:
        print(f'{mid} 锚点缺失，跳过：{desc}')
        results[mid] = {'status': 'ANCHOR_MISSING', 'desc': desc}
        continue
    if orig.count(old) > 1:
        print(f'{mid} 锚点不唯一（{orig.count(old)} 次），跳过：{desc}')
        results[mid] = {'status': 'ANCHOR_AMBIGUOUS', 'desc': desc}
        continue
    try:
        write(path, orig.replace(old, new, 1), crlf)
        err = rebuild() if need_moon else None
        if err:
            results[mid] = {'status': 'BUILD_FAIL', 'desc': desc, 'detail': err}
            print(f'{mid} 构建失败（不算 CAUGHT）：{err}')
            continue
        res = run_checks(kinds)
        caught = any(v[0] for v in res.values())
        msg = ' ; '.join(f'{k}:{"红" if v[0] else "绿"}({v[1]})' for k, v in res.items())
        results[mid] = {'status': 'CAUGHT' if caught else 'MISS', 'desc': desc, 'detail': msg}
        print(f'{mid} {"CAUGHT" if caught else "MISS  "} {desc}\n        {msg}')
    finally:
        write(path, orig, crlf)
        if need_moon:
            rebuild()
        else:
            # js 改了要重新拷 api.js 吗？不必：api.js 只由 moon 产生
            pass

with open(os.path.join(CSIV, 'mut_m2z_result.json'), 'w', encoding='utf-8') as f:
    json.dump(results, f, ensure_ascii=False, indent=1)

n_c = sum(1 for v in results.values() if v['status'] == 'CAUGHT')
print(f'\n合计 {len(results)} 条：CAUGHT {n_c} / MISS {sum(1 for v in results.values() if v["status"] == "MISS")}'
      f' / 其它 {sum(1 for v in results.values() if v["status"] not in ("CAUGHT", "MISS"))}')
