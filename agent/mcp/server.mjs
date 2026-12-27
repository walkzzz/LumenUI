#!/usr/bin/env node
// M2-AO：Lumen 的 MCP 面（stdio JSON-RPC 2.0，零依赖）。
//
// 这个文件的全部职责是「接线」，不含任何解析逻辑：
// Markdown / Mermaid / 图表的编译器在 MoonBit 里（`rich.mbt` / `chart.mbt`），
// 这里只负责把它们搬到 MCP 工具上。**一旦在这里写一行解析**，
// 项目立刻出现两份实现，判据从此只能判「哪一份对」——E103/E109 反复踩的就是这个坑。
//
// 一条口径（判据 A7 钉它）：源文本非法是**数据面**的失败（diags 里有 E5、boxes 为空），
// 不设 isError；isError 只留给**环境坏**（产物缺失、版本不符、索引缺失）。
// 宿主对 isError 的反应是「工具挂了，去重试/换路」，而「mermaid 首行不是 graph」是可以改的输入。

import vm from 'node:vm';
import { readFileSync, existsSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { createInterface } from 'node:readline';

const here = dirname(fileURLToPath(import.meta.url));
const root = join(here, '..', '..');
const apiPath = join(root, 'probe', 'lumen-moon', '_build', 'js', 'release', 'build', 'cmd', 'api', 'api.js');
const contractPath = join(root, 'schema', 'api-contract.json');
const kbPath = join(root, 'agent', 'kb', 'index.jsonl');
const PROTO = '2025-06-18';

let contract = null;
let loadError = null;
try {
  contract = JSON.parse(readFileSync(contractPath, 'utf8'));
} catch (e) {
  loadError = `契约读不到：${contractPath}（${e.message}）`;
}

function loadApi() {
  if (loadError) throw new Error(loadError);
  if (!existsSync(apiPath)) throw new Error(`编译产物缺失：${apiPath}（先 moon build --target js --release + python tools/sync_api.py --apply）`);
  vm.runInThisContext(readFileSync(apiPath, 'utf8'), { filename: apiPath });
  const v = globalThis.lumen_version();
  if (v !== contract.apiVersion) {
    throw new Error(`版本不一致：产物 ${v} vs 契约 ${contract.apiVersion}（拒绝服务，继续保持两面同一份）`);
  }
  return v;
}

const ok = (obj) => ({ content: [{ type: 'text', text: JSON.stringify(obj) }] });
const envFail = (msg) => ({ content: [{ type: 'text', text: JSON.stringify({ error: msg }) }], isError: true });

// ---- 五个工具：全部转调 MoonBit ----
const TOOLS = [
  {
    name: 'lumen_compile',
    description: '把 Lumen 页面 DSL 编译成盒表（boxes + diags）。这是唯一的页面入口，返回的 boxes 每一项 34 字段，可直接给渲染器。',
    inputSchema: {
      type: 'object',
      properties: { source: { type: 'string', description: 'Lumen 页面源码（DSL 文本）' } },
      required: ['source'],
    },
    run: ({ source }) => ok(JSON.parse(globalThis.lumen_render(source))),
  },
  {
    name: 'lumen_compile_markdown',
    description: '把 Markdown 编译成 Rich 盒表（块级六类 + 行内粗体/行内码/链接）。非法源整份拒：boxes 为空 + diags 含 E5。',
    inputSchema: {
      type: 'object',
      properties: { source: { type: 'string', description: 'Markdown 原文' } },
      required: ['source'],
    },
    run: ({ source }) => ok(JSON.parse(globalThis.lumen_markdown(source))),
  },
  {
    name: 'lumen_compile_mermaid',
    description: '把 Mermaid flowchart（只支持 graph TD）编译成 Rich 盒表：4 种节点形状、3 种边、正交折线。graph LR 整份拒。',
    inputSchema: {
      type: 'object',
      properties: { source: { type: 'string', description: 'Mermaid 原文，首行必须是 graph TD' } },
      required: ['source'],
    },
    run: ({ source }) => ok(JSON.parse(globalThis.lumen_mermaid(source))),
  },
  {
    name: 'lumen_compile_chart',
    description: '把图表规格编译成 Chart 盒表。规格是块文本：chart { kind: Bar, title: "...", x: "一,二,三", y: "12,31,28" }——x/y 是逗号串且长度必须相等，上界由 nice_ceil 自动取。非法规格整份拒（E4）。',
    inputSchema: {
      type: 'object',
      properties: {
        spec: {
          description: '图表规格块文本，形如 chart { kind: Bar, x: "一,二", y: "1,2" }；也可直接传同形对象',
          anyOf: [{ type: 'string' }, { type: 'object' }],
        },
      },
      required: ['spec'],
    },
    run: ({ spec }) => {
      const s = typeof spec === 'string' ? spec : JSON.stringify(spec);
      return ok(JSON.parse(globalThis.lumen_chart(s)));
    },
  },
  {
    name: 'lumen_lookup',
    description: '在 Lumen 知识库里检索（49 份规格卡 + 113 条准出判据 + 3 篇策展）。返回命中块的 id/title/path/score/text，id 可回原文核对。',
    inputSchema: {
      type: 'object',
      properties: {
        query: { type: 'string', description: '检索词（中文或英文，混合亦可）' },
        k: { type: 'integer', description: '返回条数，默认 5，上限 20', minimum: 1, maximum: 20 },
      },
      required: ['query'],
    },
    run: ({ query, k }) => {
      const n = Math.min(Math.max(Number.isInteger(k) ? k : 5, 1), 20);
      return ok({ hits: search(query, n) });
    },
  },
];

// ---- BM25（中文二元组 + ASCII 词），索引是生成物 ----
let KB = null;
function loadKb() {
  if (KB) return KB;
  if (!existsSync(kbPath)) throw new Error(`知识库索引缺失：${kbPath}（跑 python tools/gen_agent.py --rebuild）`);
  const docs = readFileSync(kbPath, 'utf8').split('\n').filter((l) => l.trim()).map((l) => JSON.parse(l));
  // 标题进文档两次：块的主语在标题里（「§4 判据 P115」），只出现一次时
  // 长块的 tf 归一化会把它稀释掉，检索就退化成「谁字多谁赢」。
  const toks = docs.map((d) => tokenize(`${d.title} ${d.title} ${d.text}`));
  const ttoks = docs.map((d) => new Set(tokenize(d.title)));
  const df = new Map();
  for (const ts of toks) for (const t of new Set(ts)) df.set(t, (df.get(t) || 0) + 1);
  const avg = toks.reduce((a, t) => a + t.length, 0) / Math.max(toks.length, 1);
  KB = { docs, toks, ttoks, df, avg, N: docs.length };
  return KB;
}

function tokenize(s) {
  const low = String(s).toLowerCase();
  const out = [];
  for (const m of low.matchAll(/[a-z0-9_.\-#/]+/g)) out.push(m[0]);
  for (const m of low.matchAll(/[\u4e00-\u9fff]+/g)) {
    const run = m[0];
    for (let i = 0; i + 1 < run.length; i++) out.push(run.slice(i, i + 2));
    if (run.length === 1) out.push(run);
  }
  return out;
}

function search(query, k) {
  const { docs, toks, ttoks, df, avg, N } = loadKb();
  const q = tokenize(query);
  const k1 = 1.2, b = 0.75;
  const idf = (t) => Math.log(1 + (N - (df.get(t) || 0) + 0.5) / ((df.get(t) || 0) + 0.5));
  const scored = docs.map((d, i) => {
    const tf = new Map();
    for (const t of toks[i]) tf.set(t, (tf.get(t) || 0) + 1);
    let s = 0;
    for (const t of new Set(q)) {
      const f = tf.get(t);
      if (!f) continue;
      s += idf(t) * (f * (k1 + 1)) / (f + k1 * (1 - b + (b * toks[i].length) / avg));
    }
    // 标题加成（BM25F 的 field boost）：块的主语在标题里，标题命中一次
    // 比正文重复三次更说明「这块讲的就是这个」。系数 0.6 与正文 idf 同量纲。
    for (const t of new Set(q)) {
      if (ttoks[i].has(t)) s += 0.6 * idf(t);
    }
    return { d, s };
  });
  let hits = scored.filter((x) => x.s > 0).sort((a, b2) => b2.s - a.s).slice(0, k);

  // 术语块的一跳展开：首位是 `term:` 时，按它的 refs 把「真块」拉到后面。
  // 理由：术语表是把「换个说法」接住的桥，不该是答案本身；只让术语块占满
  // 前 k 名，等于 agent 查到一张指着别人的卡片却没拿到被指的那块。
  if (hits.length && hits[0].d.kind === 'term' && Array.isArray(hits[0].d.refs)) {
    const base = hits[0].s;
    const have = new Set(hits.map((x) => x.d.id));
    hits[0].d.refs.forEach((rid, j) => {
      if (have.has(rid)) return;
      const i = docs.findIndex((d) => d.id === rid);
      if (i < 0) return;
      have.add(rid);
      hits.push({ d: docs[i], s: base * (0.5 - 0.05 * j), viaTerm: true });
    });
    hits.sort((a, b3) => b3.s - a.s);
    hits = hits.slice(0, k);
  }

  return hits.map((x) => ({ id: x.d.id, title: x.d.title, path: x.d.path, kind: x.d.kind,
    score: Number(x.s.toFixed(4)), text: x.d.text }));
}

// ---- JSON-RPC 骨架 ----
function reply(id, result) { return { jsonrpc: '2.0', id, result }; }
function fail(id, code, message) { return { jsonrpc: '2.0', id, error: { code, message } }; }

function handle(msg) {
  const { id, method, params } = msg;
  if (method === undefined) return null;
  if (method.startsWith('notifications/')) return null;
  if (method === 'initialize') {
    let v = PROTO;
    try { v = loadApi(); } catch (e) { /* 版本留给工具调用报，握手本身要成功 */ }
    const want = (params && params.protocolVersion) || PROTO;
    return reply(id, {
      protocolVersion: want,
      capabilities: { tools: { listChanged: false } },
      serverInfo: { name: 'lumen', version: contract ? contract.apiVersion : 'unknown' },
    });
  }
  if (method === 'ping') return reply(id, {});
  if (method === 'tools/list') {
    return reply(id, {
      tools: TOOLS.map((t) => ({ name: t.name, description: t.description, inputSchema: t.inputSchema })),
    });
  }
  if (method === 'tools/call') {
    const name = params && params.name;
    const args = (params && params.arguments) || {};
    const tool = TOOLS.find((t) => t.name === name);
    if (!tool) return fail(id, -32602, `未知工具：${name}`);
    try {
      loadApi();
    } catch (e) {
      return reply(id, envFail(e.message));
    }
    const miss = (tool.inputSchema.required || []).filter((r) => args[r] === undefined);
    if (miss.length) return fail(id, -32602, `缺参数：${miss.join(', ')}`);
    try {
      return reply(id, tool.run(args));
    } catch (e) {
      return reply(id, envFail(`工具执行失败：${e.message}`));
    }
  }
  return fail(id, -32601, `未知方法：${method}`);
}

const rl = createInterface({ input: process.stdin, crlfDelay: Infinity });
rl.on('line', (line) => {
  const s = line.trim();
  if (!s) return;
  let msg;
  try {
    msg = JSON.parse(s);
  } catch (e) {
    process.stdout.write(JSON.stringify(fail(null, -32700, 'JSON 解析失败')) + '\n');
    return;
  }
  const out = handle(msg);
  if (out) process.stdout.write(JSON.stringify(out) + '\n');
});
rl.on('close', () => process.exit(0));
