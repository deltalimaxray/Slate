import asyncio, http.server, socketserver, threading, webbrowser, subprocess
import websockets

TSHARK = r"C:\Program Files\Wireshark\tshark.exe"
IFACE = "WiFi"

HTML_PAGE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<title>AtomicWireshark 3D — 14-Shell Live Telemetry</title>
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body { background: #050811; color: #e2e8f0; font-family: monospace; overflow: hidden; user-select: none; }
  canvas { display: block; width: 100vw; height: 100vh; }
  #hud { position: absolute; top: 12px; left: 12px; right: 12px; display: flex; justify-content: space-between; pointer-events: none; gap: 10px; z-index: 10; }
  .panel { background: rgba(8, 13, 24, 0.92); border: 1px solid #1e293b; border-radius: 6px; padding: 10px 12px; pointer-events: auto; font-size: 11px; }
  h1 { font-size: 12px; color: #38bdf8; margin-bottom: 6px; letter-spacing: 0.05em; }
  .row { display: flex; flex-wrap: wrap; gap: 6px; align-items: center; }
  button, select { background: #0f172a; color: #e2e8f0; border: 1px solid #334155; padding: 5px 9px; font-size: 11px; font-family: inherit; border-radius: 4px; cursor: pointer; }
  button:hover { border-color: #38bdf8; color: #38bdf8; }
  button.live { background: #065f46; border-color: #10b981; color: #fff; }
  button.warn { background: #881337; border-color: #f43f5e; color: #fff; }
  #legend { position: absolute; bottom: 12px; left: 12px; max-height: 52vh; overflow-y: auto; width: 255px; z-index: 10; }
  .s-item { display: flex; justify-content: space-between; padding: 2px 0; border-bottom: 1px solid rgba(255,255,255,0.04); }
  .dot { width: 8px; height: 8px; border-radius: 50%; display: inline-block; margin-right: 6px; }
  #stats { width: 335px; }
  .kv { display: flex; justify-content: space-between; margin: 2px 0; }
  #fw-box { margin-top: 8px; padding: 6px; background: #020617; border: 1px solid #f43f5e; border-radius: 4px; color: #fda4af; word-break: break-all; user-select: text; }
</style>
</head>
<body>
<canvas id="c"></canvas>
<div id="hud">
  <div class="panel">
    <h1>DIRECT NIC INTERFACE // BRIGHT OUT · DARK IN</h1>
    <div class="row">
      <select id="nic"><option value="WiFi">WiFi (Windows)</option><option value="Ethernet">Ethernet</option></select>
      <button id="b-ws">Connect ws://8765</button>
      <button id="b-probe" class="live">Browser Probe: ON</button>
      <button id="b-noise">Noise Dim: ON</button>
      <button id="b-home">Call-Home: ON</button>
      <button id="b-pause">Break / Freeze</button>
    </div>
  </div>
  <div class="panel" id="stats">
    <h1>FIREWALL &amp; PACKET TRAP (<span id="s-nic">WiFi</span>)</h1>
    <div class="kv"><span>Stream Source:</span><strong id="s-src" style="color:#34d399">Browser Probe</strong></div>
    <div class="kv"><span>Active Orbit Nodes:</span><strong id="s-tot">0</strong></div>
    <div class="kv"><span>Stripped/Pad/Alert:</span><strong id="s-ano" style="color:#ff1e56">0</strong></div>
    <div id="hover" style="margin-top:6px; color:#94a3b8; border-top:1px solid #1e293b; padding-top:5px;">
      Drag to rotate · Scroll to zoom · Click node to block IP
    </div>
    <div id="fw-box" style="display:none;"></div>
  </div>
</div>
<div class="panel" id="legend"><h1>14 SHELLS (K1–Q1 OUT | R2–X2 IN)</h1><div id="l-list"></div></div>

<script>
const SHELLS = [
  { code:'K1', dir:'OUT', name:'L2 Link',    r:12,  c:'#7dd3fc', p:['ARP','802.11','EAPOL','LLDP'] },
  { code:'L1', dir:'OUT', name:'L3 Net',     r:20,  c:'#6ee7b7', p:['IP','IPV6','ICMP'] },
  { code:'M1', dir:'OUT', name:'L4 Trans',   r:28,  c:'#fde047', p:['TCP','UDP','SCTP'] },
  { code:'N1', dir:'OUT', name:'L5 Sess',    r:36,  c:'#fdba74', p:['SOCKS','RPC','NBSS'] },
  { code:'O1', dir:'OUT', name:'L6 Crypto',  r:44,  c:'#d8b4fe', p:['TLS','SSL','QUIC'] },
  { code:'P1', dir:'OUT', name:'L7 App',     r:52,  c:'#f9a8d4', p:['DNS','HTTP','DHCP','NTP','MDNS','FETCH'] },
  { code:'Q1', dir:'OUT', name:'Edge/Pad',   r:60,  c:'#fda4af', p:['STRIPPED_OUT','PAD_OUT'] },
  { code:'R2', dir:'IN',  name:'L2 Link',    r:70,  c:'#0369a1', p:['ARP_REP','BEACON','STP'] },
  { code:'S2', dir:'IN',  name:'L3 Net',     r:80,  c:'#047857', p:['ICMP_REP','IGMP','IP_IN'] },
  { code:'T2', dir:'IN',  name:'L4 Trans',   r:90,  c:'#a16207', p:['TCP_SYNACK','UDP_IN'] },
  { code:'U2', dir:'IN',  name:'L5 Sess',    r:100, c:'#9a3412', p:['RPC_REP','SESSION_IN'] },
  { code:'V2', dir:'IN',  name:'L6 Crypto',  r:110, c:'#5b21b6', p:['TLS_SH','QUIC_IN'] },
  { code:'W2', dir:'IN',  name:'L7 Home',    r:120, c:'#9d174d', p:['DNS_ANS','HTTP_200','SSDP'] },
  { code:'X2', dir:'IN',  name:'Anom/Xtalk', r:132, c:'#9f1239', p:['MALFORMED','STRIPPED','PADDING','CROSSTALK'] }
];

const NOISE = new Set(['MDNS','SSDP','LLMNR','NBNS','BEACON','ARP']);
const blockedIPs = new Set();
let dimNoise = true, showHome = true, paused = false, probeOn = true, ws = null, nodes = [];

const lList = document.getElementById('l-list');
SHELLS.forEach(s => {
  lList.innerHTML += '<div class="s-item"><span><i class="dot" style="background:' + s.c + '"></i><b>' + s.code + '</b> ' + s.name + '</span><span>' + s.dir + '</span></div>';
});

const canvas = document.getElementById('c');
const ctx = canvas.getContext('2d');
let W = canvas.width = window.innerWidth;
let H = canvas.height = window.innerHeight;
let rotY = 0.35, rotX = 0.55, zoom = 2.6, dragging = false, lastX = 0, lastY = 0;

window.onresize = () => { W = canvas.width = window.innerWidth; H = canvas.height = window.innerHeight; };
canvas.onmousedown = e => { dragging = true; lastX = e.clientX; lastY = e.clientY; };
window.onmouseup = () => { dragging = false; };
window.onmousemove = e => {
  if (dragging) {
    rotY += (e.clientX - lastX) * 0.006;
    rotX = Math.max(-1.4, Math.min(1.4, rotX + (e.clientY - lastY) * 0.006));
    lastX = e.clientX; lastY = e.clientY;
  }
  inspectHover(e.clientX, e.clientY);
};
canvas.onwheel = e => { zoom = Math.max(0.8, Math.min(6.5, zoom - e.deltaY * 0.0015)); };

function project(x, y, z) {
  const cy = Math.cos(rotY), sy = Math.sin(rotY);
  const cx = Math.cos(rotX), sx = Math.sin(rotX);
  const x1 = x * cy - z * sy;
  const z1 = z * cy + x * sy;
  const y2 = y * cx - z1 * sx;
  const z2 = z1 * cx + y * sx;
  const fov = 420 * zoom;
  const scale = fov / (fov + z2 + 220);
  return { sx: W / 2 + x1 * scale, sy: H / 2 + y2 * scale, scale: scale };
}

function classify(pkt) {
  const proto = (pkt.protocol || 'UNKNOWN').toUpperCase();
  const dir = (pkt.direction || 'OUT').toUpperCase();
  const anom = Boolean(pkt.stripped || pkt.paddingAnomaly || pkt.crosstalk || (pkt.capLen && pkt.wireLen && pkt.capLen < pkt.wireLen));
  if (anom) return { s: SHELLS[13], anom: true, noise: false };
  const noise = NOISE.has(proto);
  const slice = dir === 'IN' ? SHELLS.slice(7, 13) : SHELLS.slice(0, 7);
  const match = slice.find(x => x.p.some(k => proto.includes(k))) || (dir === 'IN' ? SHELLS[12] : SHELLS[5]);
  return { s: match, anom: false, noise: noise };
}

function addPacket(pkt) {
  if (paused || blockedIPs.has(pkt.src) || blockedIPs.has(pkt.dst)) return;
  if (nodes.length > 500) nodes.shift();
  const res = classify(pkt);
  nodes.push({
    pkt: pkt, s: res.s, anom: res.anom, noise: res.noise,
    r: res.s.r + (Math.random() - 0.5) * 2.5,
    th: Math.random() * Math.PI * 2,
    ph: (Math.random() - 0.5) * 0.22,
    spd: (0.004 + Math.random() * 0.005) * (res.s.dir === 'OUT' ? 1 : -1),
    screenX: 0, screenY: 0, screenR: 4
  });
  document.getElementById('s-tot').textContent = nodes.length;
  document.getElementById('s-ano').textContent = nodes.filter(n => n.anom).length;
}

document.getElementById('b-ws').onclick = () => {
  if (ws) { ws.close(); return; }
  const srcLabel = document.getElementById('s-src');
  srcLabel.textContent = 'Connecting ws://127.0.0.1:8765...';
  srcLabel.style.color = '#fbbf24';

  ws = new WebSocket('ws://127.0.0.1:8765');
  ws.onopen = () => {
    probeOn = false;
    document.getElementById('b-probe').classList.remove('live');
    document.getElementById('b-probe').textContent = 'Browser Probe: OFF';
    document.getElementById('b-ws').classList.add('live');
    document.getElementById('b-ws').textContent = 'Live WiFi Connected';
    srcLabel.textContent = 'LIVE NIC STREAM (ws:8765)';
    srcLabel.style.color = '#34d399';
  };
  ws.onerror = () => {
    srcLabel.textContent = 'WS Error (Check tshark/Admin)';
    srcLabel.style.color = '#ff1e56';
  };
  ws.onmessage = ev => {
    const data = JSON.parse(ev.data);
    const l = data.layers || {};
    const pArr = l.frame_frame_protocols || ['UNKNOWN'];
    const protos = pArr[0].split(':');
    const proto = protos[protos.length - 1].toUpperCase();
    const wLen = Number((l.frame_frame_len || [64])[0]);
    const cLen = Number((l.frame_frame_cap_len || [wLen])[0]);
    const src = (l.ip_ip_src || ['L2-Local'])[0];
    const dst = (l.ip_ip_dst || ['Broadcast'])[0];
    const isOut = /^(192\.168\.|10\.|172\.(1[6-9]|2\d|3[01])\.)/.test(src);
    addPacket({ protocol: proto, direction: isOut ? 'OUT' : 'IN', len: wLen, capLen: cLen, wireLen: wLen, paddingAnomaly: Boolean(l.eth_eth_trailer), src: src, dst: dst });
  };
  ws.onclose = () => {
    ws = null;
    document.getElementById('b-ws').classList.remove('live');
    document.getElementById('b-ws').textContent = 'Connect ws://8765';
    srcLabel.textContent = 'Disconnected';
    srcLabel.style.color = '#94a3b8';
  };
};

setInterval(() => {
  if (!probeOn || paused) return;
  const pool = [
    { protocol:'TLS', direction:'OUT', len:620, src:'192.168.0.134', dst:'140.82.121.4' },
    { protocol:'QUIC', direction:'OUT', len:1240, src:'192.168.0.134', dst:'142.250.180.14' },
    { protocol:'DNS', direction:'OUT', len:74, src:'192.168.0.134', dst:'1.1.1.1' },
    { protocol:'TLS_SH', direction:'IN', len:1380, src:'140.82.121.4', dst:'192.168.0.134' },
{ protocol:'HTTP_200', direction:'IN', len:1460, src:'104.18.22.4', dst:'192.168.0.134' },
{ protocol:'MDNS', direction:'OUT', len:110, src:'192.168.0.134', dst:'224.0.0.251' },
{ protocol:'TCP', direction:'IN', len:54, capLen:54, wireLen:1460, stripped:true, src:'185.220.101.9', dst:'192.168.0.134', note:'Stripped Header' }
];
addPacket(pool[Math.floor(Math.random() * pool.length)]);
}, 320);
function findHit(mx, my) {
for (let i = nodes.length - 1; i >= 0; i--) {
const n = nodes[i];
if (Math.hypot(mx - n.screenX, my - n.screenY) <= n.screenR + 5) return n;
}
return null;
}
function inspectHover(mx, my) {
const hit = findHit(mx, my);
if (!hit) return;
document.getElementById('hover').innerHTML = '' + hit.s.code + ' (' + hit.s.dir + ') · ' + hit.pkt.protocol + '
' + hit.pkt.src + ' → ' + hit.pkt.dst + ' (' + hit.pkt.len + 'B)';
}
canvas.onclick = e => {
const hit = findHit(e.clientX, e.clientY);
if (!hit) return;
const targetIP = hit.s.dir === 'IN' ? hit.pkt.src : hit.pkt.dst;
blockedIPs.add(targetIP);
nodes = nodes.filter(n => n.pkt.src !== targetIP && n.pkt.dst !== targetIP);
const dirFlag = hit.s.dir === 'IN' ? 'in' : 'out';
const rule = 'netsh advfirewall firewall add rule name="Block_' + targetIP + '" dir=' + dirFlag + ' action=block remoteip=' + targetIP;
const fw = document.getElementById('fw-box');
fw.style.display = 'block';
fw.innerHTML = 'TRAPPED & DROPPED (' + targetIP + ')

' + rule;
};
document.getElementById('nic').onchange = e => document.getElementById('s-nic').textContent = e.target.value;
document.getElementById('b-probe').onclick = e => { probeOn = !probeOn; e.target.classList.toggle('live', probeOn); e.target.textContent = 'Browser Probe: ' + (probeOn ? 'ON' : 'OFF'); };
document.getElementById('b-noise').onclick = e => { dimNoise = !dimNoise; e.target.textContent = 'Noise Dim: ' + (dimNoise ? 'ON' : 'OFF'); };
document.getElementById('b-home').onclick = e => { showHome = !showHome; e.target.textContent = 'Call-Home: ' + (showHome ? 'ON' : 'OFF'); };
document.getElementById('b-pause').onclick = e => { paused = !paused; e.target.classList.toggle('warn', paused); e.target.textContent = paused ? 'Resume Stream' : 'Break / Freeze'; };
function draw() {
requestAnimationFrame(draw);
ctx.fillStyle = '#050811';
ctx.fillRect(0, 0, W, H);
const core = project(0, 0, 0);
for (let sIdx = 0; sIdx < SHELLS.length; sIdx++) {
const s = SHELLS[sIdx];
ctx.beginPath();
for (let i = 0; i <= 72; i++) {
const angle = (i / 72) * Math.PI * 2;
const p = project(s.r * Math.cos(angle), 0, s.r * Math.sin(angle));
if (i === 0) ctx.moveTo(p.sx, p.sy); else ctx.lineTo(p.sx, p.sy);
}
ctx.strokeStyle = s.c;
ctx.globalAlpha = s.dir === 'OUT' ? 0.28 : 0.18;
ctx.lineWidth = 1;
ctx.stroke();
}
ctx.globalAlpha = 1;
ctx.beginPath();
ctx.arc(core.sx, core.sy, 4 * core.scale, 0, Math.PI * 2);
ctx.fillStyle = '#ffffff';
ctx.fill();
for (let i = 0; i < nodes.length; i++) {
const n = nodes[i];
if (!paused) n.th += n.spd;
const x = n.r * Math.cos(n.th) * Math.cos(n.ph);
const y = n.r * Math.sin(n.ph) * 20;
const z = n.r * Math.sin(n.th) * Math.cos(n.ph);
const p = project(x, y, z);
n.screenX = p.sx; n.screenY = p.sy; n.screenR = (n.anom ? 4.5 : 2.6) * p.scale;
const dimmed = n.noise && dimNoise && !n.anom;
ctx.globalAlpha = dimmed ? 0.14 : (n.s.dir === 'OUT' ? 0.95 : 0.78);
if (showHome && (!dimmed || n.anom)) {
ctx.beginPath();
ctx.moveTo(core.sx, core.sy);
ctx.lineTo(p.sx, p.sy);
ctx.strokeStyle = n.anom ? '#ff1e56' : n.s.c;
ctx.lineWidth = n.anom ? 1.1 : 0.5;
ctx.stroke();
}
ctx.beginPath();
ctx.arc(p.sx, p.sy, Math.max(1.5, n.screenR), 0, Math.PI * 2);
ctx.fillStyle = n.anom ? '#ff1e56' : n.s.c;
ctx.fill();
}
ctx.globalAlpha = 1;
}
draw();


"""
class Handler(http.server.BaseHTTPRequestHandler):
def do_GET(self):
self.send_response(200)
self.send_header("Content-Type", "text/html; charset=utf-8")
self.end_headers()
self.wfile.write(HTML_PAGE.encode("utf-8"))
def log_message(self, *args): pass
async def stream_packets(ws):
cmd = [TSHARK, "-i", IFACE, "-l", "-T", "ek", "-e", "frame.protocols", "-e", "frame.len", "-e", "frame.cap_len", "-e", "ip.src", "-e", "ip.dst", "-e", "eth.trailer"]
proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, text=True)
try:
for line in proc.stdout:
if '"layers"' in line:
await ws.send(line.strip())
await asyncio.sleep(0)
finally:
proc.terminate()
async def main():
threading.Thread(target=lambda: socketserver.TCPServer(("127.0.0.1", 8080), Handler).serve_forever(), daemon=True).start()
print("Serving UI at http://127.0.0.1:8080 and WiFi stream at ws://127.0.0.1:8765")
webbrowser.open("http://127.0.0.1:8080")
async with websockets.serve(stream_packets, "127.0.0.1", 8765):
await asyncio.Future()
asyncio.run(main())
