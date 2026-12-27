// KRIMI-RASTER – Web-Fassung für iPhone, iPad und Browser.
// Die Fälle stammen aus der GBA-Fassung (tools/export.py erzeugt cases.json).
{
const NAMES = ["Anna", "Bruno", "Carla", "Dora", "Emil", "Frida", "Greta", "Hugo", "Ida", "Jonas", "Klara", "Lena", "Max", "Nora"];
const ROOM_NAMES = ["Küche", "Bad", "Salon", "Büro", "Flur", "Schlafzimmer", "Bibliothek", "Esszimmer", "Wintergarten"];
const ROOM_IN = ["in der Küche", "im Bad", "im Salon", "im Büro", "im Flur", "im Schlafzimmer", "in der Bibliothek", "im Esszimmer", "im Wintergarten"];
const OBJ_DAT = ["", "einem Stuhl", "einem Bett", "einem Teppich", "einer Pflanze", "einem Tisch", "einem Regal", "einem Fernseher"];
const ON_TEXT = ["", "Saß auf einem Stuhl.", "Lag auf einem Bett.", "Stand auf einem Teppich."];
const OBJ_IMG = ["", "chair", "bed", "carpet", "plant", "table", "shelf", "tv"];
const LEVELS = [["Leicht", "5×5, fünf Personen"], ["Mittel", "6×6, sechs Personen"], ["Schwer", "6×6, mehr indirekte Hinweise"], ["Experte", "7×7, sieben Personen"]];
const RULES = [
  ["Ein Mord ist geschehen!", "Im Haus wurde jemand ermordet. Setze alle Personen – die Verdächtigen und das Opfer – so in den Grundriss, dass alle Hinweise stimmen. Stehen alle richtig, ist der Fall gelöst."],
  ["Wer stand wo?", "In jeder Zeile und in jeder Spalte steht genau eine Person.\n\nAuf Stuhl, Bett und Teppich darf man stehen, auf Pflanze, Tisch, Regal und Fernseher nicht."],
  ["Die Hinweise", "Alle Hinweise sind wahr. „Neben“ heißt: direkt waagrecht oder senkrecht daneben, im selben Raum.\n\nFenster gibt es nur in den Außenwänden. Wer an einem Fenster stand, stand auf dem Feld direkt davor."],
  ["Der Täter", "Der Täter war allein mit dem Opfer in einem Raum – im Raum des Opfers stehen also genau zwei Personen.\n\nDas Opfer hat keine eigenen Hinweise: Sein Platz ergibt sich aus den Hinweisen der anderen."],
  ["Bedienung", "Tippe oben eine Person an und dann ein Feld, um sie dorthin zu setzen. Ein Tipp auf eine gesetzte Person nimmt sie wieder auf.\n\nLanges Drücken oder das Werkzeug „Kreuz setzen“ markiert Felder, die du ausgeschlossen hast. Graue Kreuze zeigen Zeile und Spalte gesetzter Personen.\n\nSind alle Personen gesetzt, prüft das Spiel sofort."],
];
const C = { ROOM: 1, NOTROOM: 2, ON: 3, BESIDE: 4, ALONE: 5, WITH: 6, FLOOR: 7, WINDOW: 8, NOWINDOW: 9 };
const KEY = "krimi-raster-v1";

const $ = id => document.getElementById(id);
const esc = s => String(s).replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

let CASES = null;
let store = { solved: [[], [], [], []], sound: true, music: false, level: 0, cur: null, font: 0 };
const FONTS = [["Normal", "100%"], ["Groß", "118%"], ["Sehr groß", "136%"]];
function applyFont() {
  const f = FONTS[store.font] ? store.font : 0;
  document.documentElement.style.setProperty("--fs", FONTS[f][1]);
  document.documentElement.style.setProperty("--fsn", parseInt(FONTS[f][1], 10) / 100);
}
function setFont(f) {
  store.font = f;
  applyFont(); save(); sndMove();
  if (g && !$("play").hidden) renderPlay();
  else if (!$("home").hidden) renderHome();
}
let g = null;          // laufender Fall
let mode = "place";    // place | mark
let lastCell = -1;

// ------------------------------------------------------------ Speichern
function load() {
  try {
    const s = JSON.parse(localStorage.getItem(KEY) || "null");
    if (s && Array.isArray(s.solved)) store = Object.assign(store, s);
  } catch (e) { /* ohne Speicher spielbar */ }
  while (store.solved.length < LEVELS.length) store.solved.push([]);
}
function save() {
  if (g) store.cur = { lvl: g.lvl, idx: g.idx, placed: g.placed, marks: g.marks, hints: g.hints, errors: g.errors, sel: g.sel };
  try { localStorage.setItem(KEY, JSON.stringify(store)); } catch (e) { /* voll oder gesperrt */ }
}
const solvedSets = [];
function isSolved(lvl, idx) {
  let st = solvedSets[lvl];
  if (!st || st.n !== store.solved[lvl].length) { st = solvedSets[lvl] = new Set(store.solved[lvl]); st.n = store.solved[lvl].length; }
  return st.has(CASES[lvl][idx][0]);
}
const solvedCount = lvl => CASES[lvl].filter((c, i) => isSolved(lvl, i)).length;
const firstUnsolved = lvl => { const i = CASES[lvl].findIndex((c, k) => !isSolved(lvl, k)); return i < 0 ? 0 : i; };

// ------------------------------------------------------------ Ton
let actx = null;
function audio() {
  actx = actx || new (window.AudioContext || window.webkitAudioContext)();
  if (actx.state === "suspended") actx.resume().catch(() => {});
  return actx;
}
function tone(freq, dur, type = "square", vol = .06) {
  if (!store.sound) return;
  try {
    audio();
    const o = actx.createOscillator(), v = actx.createGain();
    o.type = type; o.frequency.value = freq;
    v.gain.setValueAtTime(vol, actx.currentTime);
    v.gain.exponentialRampToValueAtTime(.0001, actx.currentTime + dur);
    o.connect(v).connect(actx.destination); o.start(); o.stop(actx.currentTime + dur);
  } catch (e) { /* kein Ton */ }
}
// ------------------------------------------------------------ Konzentrationsmusik
// Wird live erzeugt (keine Audiodateien, keine fremden Stücke): ruhige Akkordflächen
// in a-Moll mit Hall und vereinzelten, leisen Glockentönen aus der Pentatonik.
const Music = (() => {
  const CHORDS = [[57, 60, 64, 67], [53, 57, 60, 64], [48, 52, 55, 59], [55, 59, 62, 64]];  // Am7 Fmaj7 Cmaj7 G6
  const PENTA = [69, 72, 74, 76, 79, 81, 84];
  const BAR = 9;   // Sekunden je Akkord
  const hz = m => 440 * 2 ** ((m - 69) / 12);
  let out = null, wet = null, timer = 0, next = 0, chord = 0, bellAt = 0, on = false;

  function setup(c) {
    out = c.createGain(); out.gain.value = 0; out.connect(c.destination);
    // Hall aus abklingendem Rauschen
    const len = c.sampleRate * 3.5, ir = c.createBuffer(2, len, c.sampleRate);
    for (let ch = 0; ch < 2; ch++) {
      const d = ir.getChannelData(ch);
      for (let i = 0; i < len; i++) d[i] = (Math.random() * 2 - 1) * (1 - i / len) ** 3;
    }
    const conv = c.createConvolver(); conv.buffer = ir;
    wet = c.createGain(); wet.gain.value = .6;
    wet.connect(conv).connect(out);
  }

  function voice(c, freq, t, dur, type, vol, cutoff) {
    const o = c.createOscillator(), f = c.createBiquadFilter(), v = c.createGain();
    o.type = type; o.frequency.value = freq; o.detune.value = (Math.random() - .5) * 8;
    f.type = "lowpass"; f.frequency.value = cutoff;
    const a = Math.min(2.5, dur / 3);
    v.gain.setValueAtTime(0, t);
    v.gain.linearRampToValueAtTime(vol, t + a);
    v.gain.setValueAtTime(vol, t + dur - a);
    v.gain.linearRampToValueAtTime(0, t + dur);
    o.connect(f).connect(v); v.connect(out); v.connect(wet);
    o.start(t); o.stop(t + dur + .1);
  }

  function bell(c, freq, t) {
    const o = c.createOscillator(), v = c.createGain();
    o.type = "sine"; o.frequency.value = freq;
    v.gain.setValueAtTime(0, t);
    v.gain.linearRampToValueAtTime(.035, t + .02);
    v.gain.exponentialRampToValueAtTime(.0001, t + 3.2);
    o.connect(v); v.connect(out); v.connect(wet);
    o.start(t); o.stop(t + 3.3);
  }

  function tick() {
    const c = actx;
    while (next < c.currentTime + 1) {
      const notes = CHORDS[chord];
      notes.forEach(m => voice(c, hz(m), next, BAR + 2.5, "triangle", .028, 900));
      voice(c, hz(notes[0] - 12), next, BAR + 2.5, "sine", .05, 400);
      bellAt = next + 1.5;
      chord = (chord + 1) % CHORDS.length;
      next += BAR;
    }
    while (bellAt < c.currentTime + 1 && bellAt < next) {
      if (Math.random() < .55) bell(c, hz(PENTA[Math.floor(Math.random() * PENTA.length)]), bellAt);
      bellAt += 1.6 + Math.random() * 2.2;
    }
  }

  return {
    start() {
      if (on) return;
      try {
        const c = audio();
        if (!out) setup(c);
        on = true;
        next = c.currentTime + .1; bellAt = next + 1.5;
        out.gain.cancelScheduledValues(c.currentTime);
        out.gain.setValueAtTime(out.gain.value, c.currentTime);
        out.gain.linearRampToValueAtTime(.9, c.currentTime + 3);
        tick(); timer = setInterval(tick, 400);
      } catch (e) { on = false; }
    },
    stop() {
      if (!on) return;
      on = false; clearInterval(timer);
      const c = actx;
      out.gain.cancelScheduledValues(c.currentTime);
      out.gain.setValueAtTime(out.gain.value, c.currentTime);
      out.gain.linearRampToValueAtTime(0, c.currentTime + 1.5);
    },
    get on() { return on; },
  };
})();

const sndMove = () => tone(660, .05);
const sndPlace = () => tone(880, .08);
const sndError = () => { tone(180, .18, "sawtooth"); };
const sndWin = () => [523, 659, 784, 1046].forEach((f, k) => setTimeout(() => tone(f, .16), k * 110));

// ------------------------------------------------------------ Fall-Daten
function caseObj(lvl, idx) {
  const [id, n, cells, win, rooms, names, sol, murderer, clues] = CASES[lvl][idx];
  return { id, n, cells, win, rooms, names, sol, murderer, clues };
}
const roomOf = (c, i) => c.cells[i] & 7;
const objOf = (c, i) => c.cells[i] >> 3;
const occupiable = (c, i) => objOf(c, i) <= 3;
const victim = c => c.n - 1;
const personImg = (c, p) => "img/person" + (p === victim(c) ? 5 : [0, 1, 2, 3, 4, 6][p % 6]) + ".png";
const pname = (c, p) => NAMES[c.names[p]];

function clueLines(c, p) {
  if (p === victim(c)) return ["War mit dem Täter allein im Raum."];
  return c.clues[p].map(([t, a]) => ({
    [C.ROOM]: () => "War " + ROOM_IN[c.rooms[a]] + ".",
    [C.NOTROOM]: () => "War nicht " + ROOM_IN[c.rooms[a]] + ".",
    [C.ON]: () => ON_TEXT[a],
    [C.BESIDE]: () => "War neben " + OBJ_DAT[a] + ".",
    [C.ALONE]: () => "War allein im Raum.",
    [C.WITH]: () => "War im selben Raum wie " + pname(c, a) + ".",
    [C.FLOOR]: () => "Stand auf freiem Boden.",
    [C.WINDOW]: () => "Stand an einem Fenster.",
    [C.NOWINDOW]: () => "Stand an keinem Fenster.",
  }[t] || (() => ""))());
}

// ------------------------------------------------------------ Bildschirme
function show(id) {
  for (const s of document.querySelectorAll(".screen")) s.hidden = s.id !== id;
  window.scrollTo(0, 0);
}

function renderHome() {
  $("levels").innerHTML = LEVELS.map(([name, desc], l) => {
    const k = solvedCount(l), t = CASES[l].length;
    return `<button class="lvl${l === store.level ? " sel" : ""}" data-l="${l}"><strong>${name}</strong><span>${desc}</span>
      <div class="meter"><i style="width:${(100 * k / t).toFixed(1)}%"></i></div><span>${k} von ${t} gelöst</span></button>`;
  }).join("");
  const total = LEVELS.reduce((a, _, l) => a + solvedCount(l), 0);
  const all = LEVELS.reduce((a, _, l) => a + CASES[l].length, 0);
  $("total").textContent = `${total} von ${all} Fällen gelöst`;
  // Deko: der erste Fall, gelöst
  const c = caseObj(0, 0);
  const hb = $("heroBoard");
  drawBoard(hb, c, { placed: c.sol.slice(), marks: [] }, Math.floor(Math.min(innerWidth - 48, 340) / (c.n + .44)), true);
  show("home");
}

const PER_PAGE = 100;
let casePage = 0;

function renderCases(lvl, page) {
  store.level = lvl; save();
  const next = firstUnsolved(lvl), total = CASES[lvl].length;
  const pages = Math.ceil(total / PER_PAGE);
  casePage = page ?? Math.floor(next / PER_PAGE);
  $("casesTitle").textContent = LEVELS[lvl][0];
  $("casesCount").textContent = `${solvedCount(lvl)} von ${total} gelöst`;
  $("casePages").innerHTML = [...Array(pages).keys()].map(k => {
    const a = k * PER_PAGE, b = Math.min(total, a + PER_PAGE);
    let full = true;
    for (let i = a; i < b && full; i++) full = isSolved(lvl, i);
    return `<button role="tab" class="${k === casePage ? "on" : ""}${full ? " full" : ""}" data-pg="${k}" aria-selected="${k === casePage}">${a + 1}–${b}</button>`;
  }).join("");
  const from = casePage * PER_PAGE;
  $("caseGrid").innerHTML = CASES[lvl].slice(from, from + PER_PAGE).map((_, k) => {
    const i = from + k, done = isSolved(lvl, i);
    return `<button class="case${done ? " done" : ""}${i === next ? " next" : ""}" data-i="${i}" aria-label="Fall ${i + 1}${done ? ", gelöst" : ""}">${i + 1}</button>`;
  }).join("");
  show("cases");
  $("casePages").querySelector(".on")?.scrollIntoView({ inline: "center", block: "nearest" });
  const el = next >= from && next < from + PER_PAGE ? $("caseGrid").children[next - from] : null;
  if (el) { el.scrollIntoView({ block: "center" }); el.focus({ preventScroll: true }); }
}

function startCase(lvl, idx, resume) {
  const c = caseObj(lvl, idx);
  g = { lvl, idx, c, placed: Array(c.n).fill(null), marks: Array(c.n * c.n).fill(false), sel: 0, hints: 0, errors: 0 };
  if (resume && resume.lvl === lvl && resume.idx === idx && resume.placed?.length === c.n) {
    Object.assign(g, { placed: resume.placed, marks: resume.marks, hints: resume.hints | 0, errors: resume.errors | 0, sel: resume.sel | 0 });
  }
  store.level = lvl;
  lastCell = -1;
  setMode("place");
  $("playTitle").textContent = "Fall " + (idx + 1);
  $("playLevel").textContent = LEVELS[lvl][0];
  show("play");
  renderPlay();
  save();
}

// ------------------------------------------------------------ Spielfeld zeichnen
function crossed(st, n, i) {
  return st.placed.some(j => j !== null && (Math.floor(j / n) === Math.floor(i / n) || j % n === i % n));
}
function conflictOf(st, n, p) {
  const i = st.placed[p]; if (i === null) return [false, false];
  let r = false, cl = false;
  st.placed.forEach((j, q) => {
    if (q === p || j === null) return;
    if (Math.floor(j / n) === Math.floor(i / n)) r = true;
    if (j % n === i % n) cl = true;
  });
  return [r, cl];
}

function drawBoard(el, c, st, cs, deco) {
  const n = c.n;
  el.style.setProperty("--c", cs + "px");
  el.style.gridTemplateColumns = `repeat(${n}, var(--c))`;
  const who = Array(n * n).fill(-1);
  st.placed.forEach((i, p) => { if (i !== null) who[i] = p; });
  let h = "";
  for (let i = 0; i < n * n; i++) {
    const r = Math.floor(i / n), col = i % n, rm = roomOf(c, i);
    const cls = ["cell"];
    if (col === n - 1) cls.push("er"); else if (roomOf(c, i + 1) !== rm) cls.push("wr");
    if (r === n - 1) cls.push("eb"); else if (roomOf(c, i + n) !== rm) cls.push("wb");
    const p = who[i];
    if (!deco && p >= 0) { const [a, b] = conflictOf(st, n, p); if (a || b) cls.push("conf"); }
    if (!deco && i === lastCell) cls.push("last");
    let inner = "";
    const o = objOf(c, i);
    // Möbel zuerst, Kreuze darüber (sonst verdecken Stuhl, Bett und Teppich das Kreuz)
    if (o) inner += `<img src="img/${OBJ_IMG[o]}.png" alt="">`;
    if (p < 0 && st.marks[i]) inner += `<img class="x" src="img/xmark.png" alt="">`;
    else if (!deco && p < 0 && occupiable(c, i) && crossed(st, n, i)) inner += `<img class="x" src="img/xauto.png" alt="">`;
    if (p >= 0) inner += `<span class="tok"><img src="${personImg(c, p)}" alt=""><b>${esc(pname(c, p)[0])}</b></span>`;
    const label = `${ROOM_NAMES[c.rooms[rm]]}, Zeile ${r + 1}, Spalte ${col + 1}` + (o ? ", " + OBJ_DAT[o].replace(/^einer? /, "") : "") + (p >= 0 ? ", " + pname(c, p) : "");
    h += `<div class="${cls.join(" ")}" data-i="${i}" style="background-image:url(img/floor${c.rooms[rm]}.png)" role="${deco ? "presentation" : "button"}" aria-label="${esc(label)}">${inner}</div>`;
  }
  // Fenster in der Außenwand
  const f = cs * .22;
  const wins = [];
  for (let k = 0; k < n; k++) {
    const a = f + k * cs + cs * .18, len = cs * .64, th = f * .55, o = f * .22;
    if (c.win[0] >> k & 1) wins.push([a, o, len, th]);
    if (c.win[1] >> k & 1) wins.push([a, f + n * cs + f - o - th, len, th]);
    if (c.win[2] >> k & 1) wins.push([o, a, th, len]);
    if (c.win[3] >> k & 1) wins.push([f + n * cs + f - o - th, a, th, len]);
  }
  h += wins.map(([x, y, w, hh]) => `<i class="win" style="left:${x}px;top:${y}px;width:${w}px;height:${hh}px"></i>`).join("");
  el.innerHTML = h;
}

function boardSize(n) {
  const w = innerWidth, h = innerHeight, bar = 62;
  const land = w >= 700 && w > h;
  const fs = [1, 1.18, 1.36][store.font | 0] || 1;
  const avail = land ? Math.min(h - bar * fs - 70 * fs, w - 440 * fs) : Math.min(w - 24, (h - bar * fs) * .58, 640);
  return Math.max(30, Math.floor(avail / (n + .44)));
}

function renderPlay() {
  const c = g.c, n = c.n;
  drawBoard($("board"), c, g, boardSize(n), false);
  // Raumlegende
  const used = [...new Set(c.cells.map(v => v & 7))].sort((a, b) => a - b);
  $("rooms").innerHTML = used.map(r => `<span><i style="background-image:url(img/floor${c.rooms[r]}.png)"></i>${ROOM_NAMES[c.rooms[r]]}</span>`).join("");
  // Personen
  $("people").innerHTML = c.names.map((_, p) =>
    `<button class="chip${p === g.sel ? " sel" : ""}${g.placed[p] !== null ? " placed" : ""}" data-p="${p}" aria-pressed="${p === g.sel}">
      <img src="${personImg(c, p)}" alt="">${esc(pname(c, p))}${p === victim(c) ? " (Opfer)" : ""}</button>`).join("");
  $("selName").textContent = pname(c, g.sel) + (g.sel === victim(c) ? " (Opfer)" : "");
  $("selClues").innerHTML = clueLines(c, g.sel).map(s => `<li>${esc(s)}</li>`).join("");
  // Status: Konflikt oder Raum des zuletzt berührten Feldes
  let row = false, colc = false;
  for (let p = 0; p < n; p++) { const [a, b] = conflictOf(g, n, p); row ||= a; colc ||= b; }
  const st = $("status");
  st.className = "status" + (row || colc ? " bad" : "");
  st.textContent = row && colc ? "Zeile und Spalte doppelt belegt!" : row ? "Zwei Personen in einer Zeile!" : colc ? "Zwei Personen in einer Spalte!"
    : lastCell >= 0 ? "Raum: " + ROOM_NAMES[c.rooms[roomOf(c, lastCell)]] : "Wähle eine Person und tippe auf ein Feld.";
}

// ------------------------------------------------------------ Spielzüge
function selectPerson(p) { g.sel = p; sndMove(); renderPlay(); save(); }

function nextUnplaced() {
  const n = g.c.n;
  for (let k = 1; k <= n; k++) { const p = (g.sel + k) % n; if (g.placed[p] === null) { g.sel = p; return; } }
}

function toggleMark(i) {
  if (g.placed.includes(i) || !occupiable(g.c, i)) { bump(i); return; }
  g.marks[i] = !g.marks[i]; lastCell = i; sndMove(); renderPlay(); save();
}

function bump(i) {
  sndError();
  const el = $("board").children[i];
  if (el) { el.classList.remove("hit"); void el.offsetWidth; el.classList.add("hit"); }
}

function tapCell(i) {
  const c = g.c;
  if (mode === "mark") { toggleMark(i); return; }
  lastCell = i;
  const p = g.placed.indexOf(i);
  if (p >= 0) { g.placed[p] = null; g.sel = p; sndMove(); renderPlay(); save(); return; }
  if (!occupiable(c, i)) { renderPlay(); bump(i); return; }
  g.placed[g.sel] = i; g.marks[i] = false;
  const [a, b] = conflictOf(g, c.n, g.sel);
  if (a || b) sndError(); else sndPlace();
  afterPlacement();
}

function afterPlacement() {
  const c = g.c;
  if (g.placed.every(v => v !== null)) {
    renderPlay();
    if (g.placed.every((v, p) => v === c.sol[p])) {
      if (!isSolved(g.lvl, g.idx)) store.solved[g.lvl].push(c.id);
      save(); sndWin(); setTimeout(solvedDialog, 250);
    } else {
      g.errors++; save(); sndError();
      dialog("Das passt noch nicht.", "<p>Prüfe die Hinweise noch einmal!</p>", [["Weiter", "primary", closeDialog]], true);
    }
    return;
  }
  nextUnplaced(); renderPlay(); save();
}

function hint() {
  const c = g.c, n = c.n;
  let p = g.placed[g.sel] !== c.sol[g.sel] ? g.sel : c.sol.findIndex((v, q) => g.placed[q] !== v);
  if (p < 0) return;
  const cell = c.sol[p], q = g.placed.indexOf(cell);
  if (q >= 0) g.placed[q] = null;
  g.placed[p] = cell; g.marks[cell] = false; g.hints++; g.sel = p; lastCell = cell;
  sndPlace();
  afterPlacement();
}

function solvedDialog() {
  const c = g.c;
  const extra = g.hints || g.errors ? `Tipps: ${g.hints} · Fehler: ${g.errors}` : "Ohne Tipp und ohne Fehler!";
  const lvl = g.lvl, idx = g.idx;
  dialog(`Fall ${idx + 1} gelöst!`, `<p><strong>${esc(pname(c, c.murderer))}</strong> war es.</p><p style="color:var(--mute)">${extra}</p>`, [
    ["Übersicht", "", () => { closeDialog(); g = null; store.cur = null; save(); renderCases(lvl); }],
    ["Nächster Fall", "primary", () => {
      closeDialog();
      const order = [...Array(CASES[lvl].length).keys()].map(k => (idx + 1 + k) % CASES[lvl].length);
      const nx = order.find(k => !isSolved(lvl, k));
      if (nx === undefined) { g = null; store.cur = null; save(); renderCases(lvl); } else startCase(lvl, nx);
    }],
  ]);
}

// ------------------------------------------------------------ Dialoge
function dialog(title, body, btns, bad) {
  $("dlgTitle").textContent = title;
  $("dlgTitle").className = bad ? "bad" : "";
  $("dlgBody").innerHTML = body;
  $("dlgBtns").innerHTML = btns.map(([t, cls], k) => `<button class="btn ${cls}" data-k="${k}">${esc(t)}</button>`).join("");
  $("dlgBtns").onclick = e => { const b = e.target.closest("button"); if (b) btns[+b.dataset.k][2](); };
  $("dlg").hidden = false;
  $("dlgBtns").lastElementChild?.focus();
}
function closeDialog() { $("dlg").hidden = true; }

function rulesDialog(page = 0) {
  const [t, body] = RULES[page];
  const dots = RULES.map((_, k) => `<i class="${k === page ? "on" : ""}"></i>`).join("");
  const btns = [];
  if (page > 0) btns.push(["Zurück", "", () => rulesDialog(page - 1)]);
  btns.push(page < RULES.length - 1 ? ["Weiter", "primary", () => rulesDialog(page + 1)] : ["Fertig", "primary", closeDialog]);
  dialog(t, `<p class="rules">${esc(body)}</p><div class="dots">${dots}</div>`, btns);
}

function settingsDialog() {
  const seg = (key, opts, cur) => `<div class="seg" role="group">${opts.map(([v, t]) =>
    `<button data-set="${key}" data-v="${v}" class="${String(v) === String(cur) ? "on" : ""}" aria-pressed="${String(v) === String(cur)}">${t}</button>`).join("")}</div>`;
  const body = `<div class="settings">
    <h3>Schrift</h3>${seg("font", FONTS.map((f, k) => [k, f[0]]), store.font | 0)}
    <h3>Konzentrationsmusik</h3>${seg("music", [[1, "An"], [0, "Aus"]], store.music ? 1 : 0)}
    <p class="note">Ruhige Klänge, die das Spiel selbst erzeugt. Auf dem iPhone muss der Stummschalter aus sein.</p>
    <h3>Töne beim Setzen</h3>${seg("sound", [[1, "An"], [0, "Aus"]], store.sound ? 1 : 0)}
  </div>`;
  dialog("Einstellungen", body, [["Fertig", "primary", closeDialog]]);
  $("dlgBody").onclick = e => {
    const b = e.target.closest("button[data-set]"); if (!b) return;
    const v = +b.dataset.v;
    if (b.dataset.set === "font") setFont(v);
    if (b.dataset.set === "music") { store.music = !!v; save(); store.music ? Music.start() : Music.stop(); }
    if (b.dataset.set === "sound") { store.sound = !!v; save(); sndMove(); }
    settingsDialog();
  };
}

function setMode(m) {
  mode = m;
  $("modePlace").classList.toggle("on", m === "place");
  $("modeMark").classList.toggle("on", m === "mark");
}

// ------------------------------------------------------------ Eingaben
function bind() {
  $("levels").onclick = e => { const b = e.target.closest(".lvl"); if (b) { sndMove(); renderCases(+b.dataset.l); } };
  $("homeRules").onclick = () => rulesDialog(0);
  $("homeSettings").onclick = settingsDialog;
  $("btnSettings").onclick = settingsDialog;
  $("btnRules").onclick = () => rulesDialog(0);
  $("casesBack").onclick = () => renderHome();
  $("casePages").onclick = e => { const b = e.target.closest("button"); if (b) { sndMove(); renderCases(store.level, +b.dataset.pg); } };
  $("caseGrid").onclick = e => {
    const b = e.target.closest(".case"); if (!b) return;
    sndPlace(); startCase(store.level, +b.dataset.i, store.cur);
  };
  $("playBack").onclick = () => { const l = g.lvl; save(); renderCases(l, Math.floor(g.idx / PER_PAGE)); };
  $("btnHint").onclick = hint;
  $("btnRestart").onclick = () => dialog("Fall neu beginnen?", "<p>Alle gesetzten Personen und Kreuze werden entfernt.</p>", [
    ["Abbrechen", "", closeDialog],
    ["Neu beginnen", "primary", () => { closeDialog(); startCase(g.lvl, g.idx); }],
  ]);
  $("people").onclick = e => { const b = e.target.closest(".chip"); if (b) selectPerson(+b.dataset.p); };
  $("modePlace").onclick = () => setMode("place");
  $("modeMark").onclick = () => setMode("mark");

  // Feld antippen; langes Drücken setzt ein Kreuz
  const board = $("board");
  let timer = 0, longDone = false, startXY = null;
  board.addEventListener("pointerdown", e => {
    const cell = e.target.closest(".cell"); if (!cell) return;
    longDone = false; startXY = [e.clientX, e.clientY];
    clearTimeout(timer);
    timer = setTimeout(() => { longDone = true; toggleMark(+cell.dataset.i); }, 450);
  });
  const cancel = () => clearTimeout(timer);
  board.addEventListener("pointermove", e => { if (startXY && Math.hypot(e.clientX - startXY[0], e.clientY - startXY[1]) > 10) cancel(); });
  board.addEventListener("pointerup", cancel);
  board.addEventListener("pointercancel", cancel);
  board.addEventListener("contextmenu", e => e.preventDefault());
  board.addEventListener("click", e => {
    const cell = e.target.closest(".cell"); if (!cell) return;
    if (longDone) { longDone = false; return; }
    tapCell(+cell.dataset.i);
  });

  // Tastatur (iPad mit Tastatur, Computer): 1-7 Person wählen
  addEventListener("keydown", e => {
    if (!$("dlg").hidden) { if (e.key === "Escape") closeDialog(); return; }
    if ($("play").hidden || !g) return;
    const k = parseInt(e.key, 10);
    if (k >= 1 && k <= g.c.n) selectPerson(k - 1);
  });

  const kick = () => { if (store.music && !Music.on) Music.start(); };
  addEventListener("pointerdown", kick, { capture: true });
  addEventListener("keydown", kick, { capture: true });
  document.addEventListener("visibilitychange", () => {
    if (!actx) return;
    if (document.hidden) actx.suspend().catch(() => {});
    else actx.resume().catch(() => {});
  });

  let rt = 0;
  addEventListener("resize", () => { clearTimeout(rt); rt = setTimeout(() => { if (g && !$("play").hidden) renderPlay(); }, 100); });
}

// ------------------------------------------------------------ Start
async function start(hot) {
  load();
  if (hot && hot.store) store = Object.assign(store, hot.store);
  applyFont();
  bind();
  try {
    // mit Fortschrittsanzeige laden (die Datei ist gut 1 MB groß)
    const res = await fetch("cases.json");
    const reader = res.body?.getReader?.();
    let text;
    if (reader) {
      const parts = [];
      let got = 0;
      for (;;) {
        const { done, value } = await reader.read();
        if (done) break;
        parts.push(value); got += value.length;
        $("loading").textContent = `Fälle werden geladen … ${(got / 1048576).toFixed(1)} MB`;
      }
      const all = new Uint8Array(got);
      let o = 0;
      for (const p of parts) { all.set(p, o); o += p.length; }
      text = new TextDecoder().decode(all);
    } else text = await res.text();
    CASES = JSON.parse(text);
    $("loading").hidden = true;
  } catch (e) {
    document.body.innerHTML = '<p style="padding:24px">Die Fälle konnten nicht geladen werden. Bitte die Seite neu laden.</p>';
    return;
  }
  const cur = store.cur;
  if (cur && CASES[cur.lvl] && CASES[cur.lvl][cur.idx] && !isSolved(cur.lvl, cur.idx)) startCase(cur.lvl, cur.idx, cur);
  else renderHome();
  window.claude?.hot?.snapshot?.(() => { if (g) save(); return { store }; });
}

window.claude?.hot?.ready ? window.claude.hot.ready(start) : start(window.claude?.hot?.data ?? {});

// Offline-Betrieb als App auf dem Home-Bildschirm (nicht überall erlaubt)
if ("serviceWorker" in navigator && location.protocol === "https:") {
  navigator.serviceWorker.register("sw.js").catch(() => {});
}
}
