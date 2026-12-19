function setGateState(color, text) {
  const pill = document.getElementById("gate-pill");
  if (pill) pill.className = "gate-pill " + color;
  document.getElementById("gate-stat").textContent = text;
}

async function auditBuffers(items) {
  let errors = 0;
  const rows = [
    "# SLATE bV.0.0.1a MULTIPAR 3.0 & RENAME7 MANIFEST (7-BIT ASCII)",
    "# CLASS|FILENAME|BYTES|MAX_BYTE|CRC32|STATUS"
  ];

  for (const item of items) {
    const buf = item.buf;
    const name = item.name;
    const ext = name.split(".").pop().toLowerCase();
    const cls = (["html", "css", "js", "txt", "dat"].indexOf(ext) !== -1) ? "TEXT" : "MEDIA";
    let maxB = 0;
    for (let i = 0; i < buf.length; i++) if (buf[i] > maxB) maxB = buf[i];

    let asciiName = true;
    for (let i = 0; i < name.length; i++) if (name.charCodeAt(i) > 127) asciiName = false;
    const pass = asciiName && (cls !== "TEXT" || maxB <= 127);
    if (!pass) errors++;

    rows.push(cls + "|" + name + "|" + buf.length + "|" + maxB + "|" + crc32(buf) + "|" + (pass ? "PASS" : "ERR"));
  }

  if (errors === 0) {
    setGateState("green", "GATE: PASS (0 ERR)");
    parityDat = rows.join("\n");
  } else {
    setGateState("red", "GATE: LOCKED (" + errors + " ERR)");
    parityDat = "";
  }
  document.getElementById("audit-log").textContent = rows.join("\n");
}

async function auditHostedStack() {
  setGateState("amber", "GATE: SCANNING...");
  const targets = ["index.html", "slate.css", "core.js", "image.jpg", "audio.mp3", "video.mp4"];
  const loaded = [];

  for (let i = 0; i < targets.length; i++) {
    let fname = targets[i];
    let res = await fetch(fname);
    if (!res.ok && fname === "image.jpg") {
      fname = "image.png";
      res = await fetch(fname);
    }
    if (res.ok) {
      const ab = await res.arrayBuffer();
      loaded.push({ name: fname, buf: new Uint8Array(ab) });
    }
  }
  if (loaded.length) await auditBuffers(loaded);
}

const SLOTS = [
  { id: "00", file: "index.html", cls: "TEXT",  desc: "Master 7-Bit Shell & Hub", link: "../x-cusp-palette-hypocycloid.html" },
  { id: "01", file: "slate.css",  cls: "TEXT",  desc: "Theme Grid & Tokens",      link: "../palette-slate.html" },
  { id: "02", file: "core.js",    cls: "TEXT",  desc: "Rename7 & Cusp Engine",    link: "../rename7-web.html" },
  { id: "03", file: "image.jpg",  cls: "MEDIA", desc: "Base Image (PNG if Alpha)",link: "../b64-slate.html" },
  { id: "04", file: "audio.mp3",  cls: "MEDIA", desc: "Audio Cue Stream",         link: "../hud-reticle.html" },
  { id: "05", file: "video.mp4",  cls: "MEDIA", desc: "Video Loop Stream",        link: "../tri-cusp-hypocycloid.html" }
];

const CRC_TAB = (function() {
  const t = new Uint32Array(256);
  for (let i = 0; i < 256; i++) {
    let c = i;
    for (let k = 0; k < 8; k++) c = (c & 1) ? (0xEDB88320 ^ (c >>> 1)) : (c >>> 1);
    t[i] = c >>> 0;
  }
  return t;
})();

function crc32(u8) {
  let c = 0xFFFFFFFF;
  for (let i = 0; i < u8.length; i++) c = CRC_TAB[(c ^ u8[i]) & 0xFF] ^ (c >>> 8);
  return ((c ^ 0xFFFFFFFF) >>> 0).toString(16).toUpperCase().padStart(8, "0");
}

function fallbackPng(imgEl) {
  if (!imgEl.dataset.triedPng) {
    imgEl.dataset.triedPng = "1";
    imgEl.src = "image.png";
    document.getElementById("img-lbl").textContent = "image.png";
  }
}

function renderSlots() {
  const host = document.getElementById("slot-grid");
  host.innerHTML = "";
  SLOTS.forEach(function(s) {
    const div = document.createElement("div");
    div.className = "card";
    div.innerHTML =
      "<b>[" + s.id + "] " + s.file + " (" + s.cls + ")</b>" +
      "<div>" + s.desc + "</div>" +
      "<a href='" + s.link + "'>Open Module -&gt;</a>";
    host.appendChild(div);
  });
}

let parityDat = "";

document.getElementById("stack-in").addEventListener("change", async function(e) {
  const files = Array.from(e.target.files);
  if (!files.length) return;
  let errors = 0;
  const rows = [
    "# SLATE bV.0.0.1a MULTIPAR 3.0 & RENAME7 MANIFEST (7-BIT ASCII)",
    "# CLASS|FILENAME|BYTES|MAX_BYTE|CRC32|STATUS"
  ];

  for (const f of files) {
    const buf = new Uint8Array(await f.arrayBuffer());
    const ext = f.name.split(".").pop().toLowerCase();
    const cls = (["html", "css", "js", "txt", "dat"].indexOf(ext) !== -1) ? "TEXT" : "MEDIA";
    let maxB = 0;
    for (let i = 0; i < buf.length; i++) if (buf[i] > maxB) maxB = buf[i];

    // Live-bind selected local media into the 3-channel stage
    if (ext === "jpg" || ext === "jpeg" || ext === "png") {
      document.getElementById("stage-img").src = URL.createObjectURL(f);
      document.getElementById("img-lbl").textContent = f.name;
    } else if (ext === "mp3" || ext === "wav" || ext === "m4a") {
      document.getElementById("stage-aud").src = URL.createObjectURL(f);
      document.getElementById("aud-lbl").textContent = f.name;
    } else if (ext === "mp4" || ext === "m4v" || ext === "webm") {
      document.getElementById("stage-vid").src = URL.createObjectURL(f);
      document.getElementById("vid-lbl").textContent = f.name;
    }

    let asciiName = true;
    for (let i = 0; i < f.name.length; i++) if (f.name.charCodeAt(i) > 127) asciiName = false;
    const pass = asciiName && (cls !== "TEXT" || maxB <= 127);
    if (!pass) errors++;

    rows.push(cls + "|" + f.name + "|" + buf.length + "|" + maxB + "|" + crc32(buf) + "|" + (pass ? "PASS" : "ERR"));
  }

  document.getElementById("gate-stat").textContent = errors === 0 ? "GATE: PASS (0 ERR)" : "GATE: LOCKED (" + errors + " ERR)";
  parityDat = errors === 0 ? rows.join("\n") : "";
  document.getElementById("audit-log").textContent = rows.join("\n");
});

function exportParity() {
  if (!parityDat) return;
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([parityDat], { type: "text/plain;charset=us-ascii" }));
  a.download = "SLATE_6LAYER_PARITY.DAT";
  a.click();
}

renderSlots();
