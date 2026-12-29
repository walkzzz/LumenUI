// Minimal zero-dependency CDP client for Obscura serve probe.
// Usage: node tools/obscura_cdp_probe.mjs <port> <token> <fileUrlInContainer>
import http from 'node:http';
import crypto from 'node:crypto';

const port = parseInt(process.argv[2] || '19222', 10);
const token = process.argv[3] || '';
const url = process.argv[4] || 'file:///work/.csiv/_canvas_serve_probe.html';

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const HOST_HEADER = '127.0.0.1:9222'; // container-side authority (Host validation)

function httpRequest(path, headers) {
  return new Promise((resolve, reject) => {
    const req = http.request({ host: '127.0.0.1', port, path, method: 'GET',
      headers: Object.assign({ Accept: 'application/json', Host: HOST_HEADER }, headers || {}) }, (res) => {
      const chunks = [];
      res.on('data', (c) => chunks.push(c));
      res.on('end', () => resolve({ status: res.statusCode, text: Buffer.concat(chunks).toString('utf8') }));
    });
    req.on('error', reject);
    req.setTimeout(5000, () => { req.destroy(new Error('http timeout ' + path)); });
    req.end();
  });
}

function wsConnect(wsPath, headers) {
  return new Promise((resolve, reject) => {
    const key = crypto.randomBytes(16).toString('base64');
    const req = http.request({
      host: '127.0.0.1', port, path: wsPath, method: 'GET',
      headers: Object.assign({
        Connection: 'Upgrade', Upgrade: 'websocket', Host: HOST_HEADER,
        'Sec-WebSocket-Key': key, 'Sec-WebSocket-Version': '13',
      }, headers || {}),
    });
    req.on('upgrade', (res, socket, head) => {
      if (res.statusCode !== 101) { reject(new Error('ws upgrade status ' + res.statusCode)); return; }
      resolve({ socket, head: head || Buffer.alloc(0) });
    });
    req.on('response', (res) => {
      const chunks = [];
      res.on('data', (c) => chunks.push(c));
      res.on('end', () => reject(new Error('ws rejected ' + res.statusCode + ' ' + Buffer.concat(chunks).toString('utf8').slice(0, 200))));
    });
    req.on('error', reject);
    req.setTimeout(5000, () => req.destroy(new Error('ws connect timeout')));
    req.end();
  });
}

function encodeFrame(text) {
  const payload = Buffer.from(text, 'utf8');
  const mask = crypto.randomBytes(4);
  let header;
  if (payload.length < 126) {
    header = Buffer.from([0x81, 0x80 | payload.length]);
  } else if (payload.length < 65536) {
    header = Buffer.alloc(4);
    header[0] = 0x81; header[1] = 0x80 | 126; header.writeUInt16BE(payload.length, 2);
  } else {
    header = Buffer.alloc(10);
    header[0] = 0x81; header[1] = 0x80 | 127; header.writeBigUInt64BE(BigInt(payload.length), 2);
  }
  const masked = Buffer.alloc(payload.length);
  for (let i = 0; i < payload.length; i++) masked[i] = payload[i] ^ mask[i % 4];
  return Buffer.concat([header, mask, masked]);
}

function encodePong(payload) {
  const mask = crypto.randomBytes(4);
  const header = Buffer.from([0x8a, 0x80 | payload.length]);
  const masked = Buffer.alloc(payload.length);
  for (let i = 0; i < payload.length; i++) masked[i] = payload[i] ^ mask[i % 4];
  return Buffer.concat([header, mask, masked]);
}

class WsClient {
  constructor(socket, head) {
    this.socket = socket;
    this.buf = Buffer.alloc(0);
    this.frag = [];
    this.fragOp = 0;
    this.nextId = 1;
    this.pending = new Map();
    socket.on('data', (d) => this.onData(d));
    socket.on('error', (e) => this.onClose(e));
    socket.on('close', () => this.onClose(new Error('ws closed')));
    if (head && head.length) this.onData(head);
  }
  onClose(err) {
    for (const p of this.pending.values()) p.reject(err);
    this.pending.clear();
  }
  onData(d) {
    this.buf = Buffer.concat([this.buf, d]);
    for (;;) {
      if (this.buf.length < 2) return;
      const b0 = this.buf[0], b1 = this.buf[1];
      const fin = (b0 & 0x80) !== 0;
      const op = b0 & 0x0f;
      const masked = (b1 & 0x80) !== 0;
      let len = b1 & 0x7f;
      let off = 2;
      if (len === 126) {
        if (this.buf.length < 4) return;
        len = this.buf.readUInt16BE(2); off = 4;
      } else if (len === 127) {
        if (this.buf.length < 10) return;
        len = Number(this.buf.readBigUInt64BE(2)); off = 10;
      }
      let mask = null;
      if (masked) {
        if (this.buf.length < off + 4) return;
        mask = this.buf.subarray(off, off + 4); off += 4;
      }
      if (this.buf.length < off + len) return;
      let payload = this.buf.subarray(off, off + len);
      this.buf = this.buf.subarray(off + len);
      if (mask) {
        const p = Buffer.alloc(len);
        for (let i = 0; i < len; i++) p[i] = payload[i] ^ mask[i % 4];
        payload = p;
      } else {
        payload = Buffer.from(payload);
      }
      if (op === 0x9) { this.socket.write(encodePong(payload)); continue; }
      if (op === 0x8) { try { this.socket.end(); } catch (_) {} this.onClose(new Error('ws close frame')); return; }
      if (op === 0xa) continue;
      if (op === 0x1 || op === 0x2 || op === 0x0) {
        if (op !== 0x0) { this.frag = []; this.fragOp = op; }
        this.frag.push(payload);
        if (!fin) continue;
        const text = Buffer.concat(this.frag).toString('utf8');
        this.frag = [];
        this.onMessage(text);
      }
    }
  }
  onMessage(text) {
    let msg;
    try { msg = JSON.parse(text); } catch (_) { return; }
    if (msg.id && this.pending.has(msg.id)) {
      const p = this.pending.get(msg.id);
      this.pending.delete(msg.id);
      if (msg.error) p.reject(new Error('CDP ' + JSON.stringify(msg.error)));
      else p.resolve(msg.result);
    }
  }
  call(method, params, sessionId) {
    const id = this.nextId++;
    const msg = { id, method, params: params || {} };
    if (sessionId) msg.sessionId = sessionId;
    return new Promise((resolve, reject) => {
      this.pending.set(id, { resolve, reject });
      this.socket.write(encodeFrame(JSON.stringify(msg)));
      setTimeout(() => {
        if (this.pending.has(id)) {
          this.pending.delete(id);
          reject(new Error('CDP timeout ' + method));
        }
      }, 20000);
    });
  }
  close() { try { this.socket.end(); } catch (_) {} }
}

function rewriteWsUrl(wsUrl) {
  try {
    const u = new URL(wsUrl);
    return (u.pathname || '/') + (u.search || '');
  } catch (_) {
    return '/';
  }
}

async function main() {
  const auth = token ? { Authorization: 'Bearer ' + token } : {};
  let wsPath = null;
  let directPage = null;
  // 1) prefer /json/version browser ws (like Playwright connectOverCDP)
  try {
    const r = await httpRequest('/json/version', auth);
    if (r.status === 200) {
      const obj = JSON.parse(r.text);
      if (obj.webSocketDebuggerUrl) wsPath = rewriteWsUrl(obj.webSocketDebuggerUrl);
    }
  } catch (_) {}
  // 2) fallback /json/list for a direct page ws
  if (!wsPath) {
    try {
      const r = await httpRequest('/json/list', auth);
      if (r.status === 200) {
        const arr = JSON.parse(r.text);
        const page = Array.isArray(arr) ? arr.find((x) => x && x.webSocketDebuggerUrl) : null;
        if (page) { wsPath = rewriteWsUrl(page.webSocketDebuggerUrl); directPage = true; }
      }
    } catch (_) {}
  }
  const candidates = wsPath ? [wsPath] : ['/devtools/browser', '/'];
  let conn = null;
  const connErrs = [];
  for (const cand of candidates) {
    try {
      conn = await wsConnect(cand, auth);
      wsPath = cand;
      break;
    } catch (e) {
      connErrs.push(cand + ' -> ' + String(e));
    }
  }
  if (!conn) throw new Error('ws connect failed: ' + connErrs.join(' | '));
  console.error('[cdp] port=' + port + ' wsPath=' + wsPath + ' directPage=' + !!directPage);
  const { socket, head } = conn;
  const cdp = new WsClient(socket, head);
  let sid = null;
  if (!directPage) {
    const ct = await cdp.call('Target.createTarget', { url: 'about:blank' });
    const tid = ct && ct.targetId;
    if (!tid) throw new Error('Target.createTarget returned no targetId: ' + JSON.stringify(ct));
    const at = await cdp.call('Target.attachToTarget', { targetId: tid, flatten: true });
    sid = at && at.sessionId;
    if (!sid) throw new Error('Target.attachToTarget returned no sessionId');
  }
  await cdp.call('Page.enable', {}, sid);
  await cdp.call('Runtime.enable', {}, sid);
  await cdp.call('Page.navigate', { url }, sid);
  const expr = "(() => { const el = document.getElementById('px'); return el ? el.textContent : ''; })()";
  let last = '';
  for (let i = 0; i < 120; i++) {
    await sleep(250);
    let r;
    try {
      r = await cdp.call('Runtime.evaluate', { expression: expr, returnByValue: true }, sid);
    } catch (e) {
      last = String(e);
      continue;
    }
    const val = r && r.result && r.result.value;
    if (typeof val === 'string' && val && val !== 'PENDING') {
      process.stdout.write(val + '\n');
      cdp.close();
      return 0;
    }
    last = typeof val === 'string' ? val : JSON.stringify(r);
  }
  // failure diagnostics
  try {
    const r = await cdp.call('Runtime.evaluate', {
      expression: "JSON.stringify({url: location.href, title: document.title, text: (document.body ? document.body.innerText.slice(0,300) : '')})",
      returnByValue: true,
    }, sid);
    console.error('[cdp] timeout last=' + last + ' diag=' + JSON.stringify(r));
  } catch (_) {
    console.error('[cdp] timeout last=' + last);
  }
  cdp.close();
  return 3;
}

main().then((rc) => process.exit(rc)).catch((e) => {
  console.error('[cdp] ERROR ' + (e && e.stack ? e.stack : e));
  process.exit(3);
});
