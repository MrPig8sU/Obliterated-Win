// Obliterated front end. Talks to server.py (API.md); drops arrive from app.py via window.hereticDropped(paths).
"use strict";

const ICONS = {
  logo: '<path d="M4 2c0 5 2 7.5 5 8.5M20 2c0 5-2 7.5-5 8.5"/><path d="M7.5 10c-1.5 3.5-.5 8 4.5 12 5-4 6-8.5 4.5-12-1.3-1-2.8-1.4-4.5-1.4S8.8 9 7.5 10z"/><path d="M9 13.5l2.2 1.2M15 13.5l-2.2 1.2"/>',
  min: '<path d="M5 12h14"/>', max: '<rect x="5" y="5" width="14" height="14" rx="1"/>', x: '<path d="M6 6l12 12M18 6 6 18"/>',
  home: '<path d="M3 10.5 12 3l9 7.5"/><path d="M5 9.5V21h14V9.5"/><path d="M10 21v-6h4v6"/>',
  jobs: '<rect x="3" y="4" width="18" height="6" rx="1.5"/><rect x="3" y="14" width="18" height="6" rx="1.5"/><path d="M7 7h.01M7 17h.01"/>',
  logs: '<path d="M14 3H6a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V9z"/><path d="M14 3v6h6M8 13h8M8 17h5"/>',
  settings: '<circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 1 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06A1.65 1.65 0 0 0 4.68 15a1.65 1.65 0 0 0-1.51-1H3a2 2 0 1 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06A1.65 1.65 0 0 0 9 4.68a1.65 1.65 0 0 0 1-1.51V3a2 2 0 1 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06A1.65 1.65 0 0 0 19.4 9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 1 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z"/>',
  chip: '<rect x="6" y="6" width="12" height="12" rx="1.5"/><rect x="9.5" y="9.5" width="5" height="5"/><path d="M9 2v4M15 2v4M9 18v4M15 18v4M2 9h4M2 15h4M18 9h4M18 15h4"/>',
  upload: '<path d="M12 15V3"/><path d="m7 8 5-5 5 5"/><path d="M4 14v5a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-5"/>',
  folder: '<path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/>',
  cube: '<path d="M21 8 12 3 3 8v8l9 5 9-5z"/><path d="M3 8l9 5 9-5M12 13v8"/>',
  layers: '<path d="m12 3 9 5-9 5-9-5z"/><path d="m3 13 9 5 9-5"/>',
  moe: '<path d="m12 2 9 5-9 5-9-5z"/><path d="m3 12 9 5 9-5"/><path d="m3 17 9 5 9-5"/>',
  image: '<rect x="3" y="4" width="18" height="16" rx="2"/><circle cx="9" cy="10" r="2"/><path d="m21 16-5-5-9 9"/>',
  chat: '<path d="M21 12a8 8 0 0 1-11.6 7.1L4 21l1.9-5.4A8 8 0 1 1 21 12z"/>',
  file: '<path d="M14 3H6a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V9z"/><path d="M14 3v6h6M8 13h8M8 17h8"/>',
  disk: '<path d="M22 12H2"/><path d="M5.45 5.11 2 12v6a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-6l-3.45-6.89A2 2 0 0 0 16.76 4H7.24a2 2 0 0 0-1.79 1.11z"/><path d="M6 16h.01M10 16h.01"/>',
  target: '<circle cx="12" cy="12" r="8"/><circle cx="12" cy="12" r="3"/><path d="M12 2v3M12 19v3M2 12h3M19 12h3"/>',
  clock: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
  hourglass: '<path d="M6 3h12M6 21h12"/><path d="M7 3c0 4 5 6 5 9s-5 5-5 9M17 3c0 4-5 6-5 9s5 5 5 9"/>',
  play: '<path d="M7 4v16l13-8z" fill="currentColor"/>',
  trash: '<path d="M3 6h18M8 6V4h8v2M6 6l1 15h10l1-15"/><path d="M10 11v6M14 11v6"/>',
  check: '<path d="m5 12 5 5 9-10"/>',
  alert: '<path d="M12 3 2 20h20z"/><path d="M12 10v4M12 17h.01"/>',
  up: '<path d="M12 19V5M5 12l7-7 7 7"/>', down: '<path d="m6 9 6 6 6-6"/>', arrowdown: '<path d="M12 5v14M5 12l7 7 7-7"/>',
  dl: '<path d="M12 3v12M7 10l5 5 5-5M4 21h16"/>',
  eyeoff: '<path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/><path d="M3 3l18 18"/>',
  gguf: '<path d="M14 3H6a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V9z"/><path d="M14 3v6h6M12 11v6M9 14l3 3 3-3"/>',
  retry: '<path d="M3 12a9 9 0 0 1 15.5-6.3L21 8M21 3v5h-5M21 12a9 9 0 0 1-15.5 6.3L3 16M3 21v-5h5"/>',
  filex: '<path d="M14 3H6a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h7"/><path d="M14 3v6h6v5"/><path d="m16 17 5 5M21 17l-5 5" class="hot"/>',
  inbox: '<path d="M3 14h5l1.5 3h5l1.5-3h5"/><path d="M5.5 7h13L21 14v6H3v-6z"/><path class="hot" d="M12 1.5v3M7 3l1.5 2M17 3l-1.5 2"/>',
  queue: '<path class="hot" d="M9 6h11M9 12h11"/><path d="M9 18h11"/><circle class="hot" cx="4.5" cy="6" r=".6"/><circle class="hot" cx="4.5" cy="12" r=".6"/><circle cx="4.5" cy="18" r=".6"/>',
};
const svg = (name, extra = "") =>
  `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" ${extra}>${ICONS[name] || ""}</svg>`;
const paintIcons = (root = document) => root.querySelectorAll("[data-icon]:empty").forEach(el => el.innerHTML = svg(el.dataset.icon));

const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const api = async (url, opts = {}) => {
  const r = await fetch(url, opts.body ? { method: "POST", headers: { "Content-Type": "application/json" }, ...opts, body: JSON.stringify(opts.body) } : opts);
  const data = r.headers.get("content-type")?.includes("json") ? await r.json() : await r.text();
  if (!r.ok) throw new Error(data?.error || `Request failed (${r.status})`);
  return data;
};
const pyapi = () => window.pywebview?.api;

function toast(msg) {
  const t = $("#toast"); t.textContent = msg; t.classList.add("show");
  clearTimeout(toast.t); toast.t = setTimeout(() => t.classList.remove("show"), 3500);
}
const clock = s => {
  if (s == null) return "–";
  const d = Math.floor(s / 86400), h = Math.floor(s % 86400 / 3600), m = Math.floor(s % 3600 / 60), sec = s % 60;
  const hms = [h, m, sec].map(n => String(n).padStart(2, "0")).join(":");
  return d ? `${d}d ${hms}` : hms;
};
const roughTime = min => {
  if (min == null) return "–";
  if (min < 60) return `≈ ${Math.max(1, Math.round(min))} m`;
  if (min < 1440) return `≈ ${Math.floor(min / 60)} h ${Math.round(min % 60)} m`;
  return `≈ ${Math.floor(min / 1440)} d ${Math.round(min % 1440 / 60)} h`;
};

/* ---------------------------------------------------------------- state */
const state = { presets: [], models: [], jobs: [], settings: {}, logJob: null, pointerDown: false };
const presetTitle = id => state.presets.find(p => p.id === id)?.title || id;

/* ---------------------------------------------------------------- window + tabs */
$$("[data-win]").forEach(b => b.onclick = () => pyapi()?.[b.dataset.win]?.());
$(".titlebar").ondblclick = e => { if (!e.target.closest("button")) pyapi()?.toggle_maximize(); };
function showTab(name) {
  $$(".tabs button").forEach(b => b.classList.toggle("active", b.dataset.tab === name));
  $$(".view").forEach(v => v.classList.toggle("active", v.dataset.view === name));
  if (name === "logs") renderLogList(), loadLog();
}
$$(".tabs button").forEach(b => b.onclick = () => showTab(b.dataset.tab));

/* ---------------------------------------------------------------- system, presets, settings */
async function loadSystem() {
  try {
    const s = await api("/api/system");
    $("#gpu-name").textContent = s.gpu.name ? `${s.gpu.name.replace(/NVIDIA (GeForce )?/g, "")} · ${Math.round(s.gpu.vram_gb)} GB` : "No NVIDIA GPU found";
    $("#gpu").classList.toggle("ok", !!s.gpu.name);
    $("#sysinfo").innerHTML = `<dt>GPU</dt><dd>${esc(s.gpu.name || "none")}</dd><dt>VRAM</dt><dd>${s.gpu.vram_gb} GB</dd>
      <dt>Heretic</dt><dd>${esc(s.heretic_version || "not installed")}</dd>`;
  } catch { $("#gpu-name").textContent = "Backend offline"; }
}
async function loadPresets() {
  state.presets = await api("/api/presets");
  const sel = $("#preset");
  sel.innerHTML = state.presets.map(p => `<option value="${p.id}">${esc(p.title)}</option>`).join("");
  sel.value = localStorage.preset && state.presets.some(p => p.id === localStorage.preset) ? localStorage.preset : "default";
  const desc = () => $("#preset-desc").textContent = state.presets.find(p => p.id === sel.value)?.description || "";
  sel.onchange = () => { localStorage.preset = sel.value; desc(); };
  desc();
}
const trialsInput = $("#trials");
trialsInput.value = localStorage.trials || 100;
trialsInput.onchange = () => {
  trialsInput.value = Math.min(1000, Math.max(1, parseInt(trialsInput.value) || 100));
  localStorage.trials = trialsInput.value;
};

$$(".settings-form").forEach(f => { f.append($("#settings-tpl").content.cloneNode(true)); });
function paintSettings() {
  $$(".out-dir").forEach(i => { if (document.activeElement !== i) i.value = state.settings.output_dir || ""; });
  $$(".four-bit").forEach(b => b.setAttribute("aria-checked", state.settings.quantization === "bnb_4bit"));
  $$(".gguf-type").forEach(s => s.value = state.settings.gguf_type || "q4_k_m");
}
async function saveSettings(patch) {
  try { state.settings = await api("/api/settings", { body: patch }); }
  catch (e) { toast(e.message); }
  paintSettings();
}
$$(".out-dir").forEach(i => {
  i.onchange = () => saveSettings({ output_dir: i.value.trim() });
  i.onkeydown = e => e.key === "Enter" && i.blur();
});
$$(".pick-out").forEach(b => b.onclick = async () => {
  const p = await pyapi()?.pick_save_folder();
  if (p) saveSettings({ output_dir: p });
});
$$(".four-bit").forEach(b => b.onclick = () =>
  saveSettings({ quantization: state.settings.quantization === "bnb_4bit" ? "auto" : "bnb_4bit" }));
$$(".gguf-type").forEach(s => s.onchange = () => saveSettings({ gguf_type: s.value }));
const GGUF_LABEL = { q2_k: "Q2_K", q3_k_m: "Q3_K_M", q4_k_s: "Q4_K_S", q4_k_m: "Q4_K_M", q5_k_m: "Q5_K_M", q6_k: "Q6_K", q8_0: "Q8_0", f16: "F16" };

/* ---------------------------------------------------------------- models */
window.hereticDropped = paths => { showTab("home"); paths.forEach(addModel); };
async function addModel(path) {
  if (state.models.some(m => m.input === path || m.path === path)) return toast("That model is already in the list.");
  const placeholder = { input: path, name: path.split(/[\\/]/).pop(), loading: true, warnings: [] };
  state.models.push(placeholder); renderModels();
  try { Object.assign(placeholder, await api("/api/inspect", { body: { path } }), { loading: false }); }
  catch (e) { Object.assign(placeholder, { ok: false, error: e.message, loading: false }); }
  renderModels();
}
$("#browse").onclick = async () => {
  const p = pyapi() ? await pyapi().pick_model_folder() : prompt("Model folder path or Hugging Face ID:");
  if (p) addModel(p);
};

function jobFor(model, kind = "heretic") {
  return state.jobs.find(j => j.model === model.path && (j.kind || "heretic") === kind && ["queued", "running"].includes(j.status));
}
function modelCard(m, i) {
  if (m.loading) return `<div class="card model"><div class="avatar">${svg("cube")}</div><div class="name"><b>${esc(m.name)}</b><span>Reading model…</span></div></div>`;
  if (!m.ok) return `<div class="card model bad"><div class="avatar">${svg("filex")}</div>
      <div class="name"><b>${esc(m.input.split(/[\\/]/).pop())}</b><div class="err">${esc(m.error)}</div></div>
      <div class="actions"><button class="btn" data-remove="${i}">${svg("trash")}Remove</button></div></div>`;
  const fit = { yes: `<span class="badge b-fit">${svg("check")}Fits</span>`, "4bit": `<span class="badge b-4bit">${svg("alert")}Needs 4-bit</span>`,
    no: `<span class="badge b-big">${svg("alert")}Too big</span>` }[m.fits] || "";
  const stat = (icon, label, value) => value == null ? "" : `<div class="stat">${svg(icon)}<div><small>${label}</small><b>${esc(value)}</b></div></div>`;
  const job = jobFor(m);
  const start = job
    ? `<button class="btn" disabled>${job.status === "running" ? "Running" : "In queue"}</button>`
    : `<button class="btn red" data-start="${i}">${svg("play")}Start</button>`;
  const gg = m.source !== "local" ? "" : jobFor(m, "gguf")
    ? `<button class="btn" disabled>${svg("gguf")}Converting…</button>`
    : `<button class="btn" data-gguf="${i}" title="Save a GGUF copy for LM Studio, Ollama or llama.cpp">${svg("gguf")}Make GGUF</button>`;
  return `<div class="card model">
    <div class="avatar" style="color:${hue(m.model_type)}">${svg(m.is_moe ? "moe" : "cube")}</div>
    <div>
      <div class="mhead"><div class="name"><b>${esc(m.name)}</b><span>Architecture: <em>${esc(m.architecture || m.source)}</em></span></div>
        <div class="badges">${m.is_moe ? `<span class="badge b-moe">${svg("moe")}Mixture of Experts</span>` : ""}
          ${m.multimodal ? `<span class="badge b-mm">${svg("image")}Multimodal</span>` : ""}
          ${m.chat_model ? `<span class="badge b-chat">${svg("chat")}Chat Model</span>` : ""}</div>${fit}</div>
      <div class="stats">${stat("chip", "Parameters", m.parameters_human?.replace(/([\d.]+)([BM])/, "$1 $2"))}${stat("layers", "Layers", m.layers)}
        ${stat("file", "Context", m.context_length?.toLocaleString("en-US"))}${stat("disk", "Size on Disk", m.disk_size)}
        ${stat("target", "Precision", m.dtype ? String(m.dtype).replace("bfloat16", "BF16").replace("float16", "FP16").replace("float32", "FP32").toUpperCase() : null)}
        ${m.est_minutes_per_trial ? `<div class="stat est">${svg("clock")}<div><small>Est. Time</small><b>${roughTime(m.est_minutes_per_trial * (+trialsInput.value || 100))}</b></div></div>` : ""}</div>
    </div>
    <div class="actions">${start}${gg}<button class="btn" data-remove="${i}">${svg("trash")}Remove</button></div>
    ${m.warnings.map(w => `<div class="warn">${svg("alert")}${esc(w)}</div>`).join("")}
  </div>`;
}
function hue(s = "") { let h = 0; for (const c of s) h = (h * 31 + c.charCodeAt(0)) % 360; return `hsl(${h} 70% 68%)`; }

function renderModels() {
  $("#models-count").textContent = state.models.length ? `(${state.models.length})` : "";
  $("#models").innerHTML = state.models.length ? state.models.map(modelCard).join("")
    : `<div class="empty">${svg("inbox")}<h4>No models added yet</h4><p>Drop a model folder anywhere in this window<br>or click Browse to get started.</p></div>`;
}
trialsInput.addEventListener("input", renderModels);
$("#models").onclick = async e => {
  const rm = e.target.closest("[data-remove]"), st = e.target.closest("[data-start]"), gg = e.target.closest("[data-gguf]");
  if (gg) {
    gg.disabled = true;
    try { await api("/api/jobs", { body: { kind: "gguf", path: state.models[+gg.dataset.gguf].path } }); await pollJobs(); }
    catch (err) { toast(err.message); gg.disabled = false; }
  }
  if (rm) { state.models.splice(+rm.dataset.remove, 1); renderModels(); }
  if (st) {
    const m = state.models[+st.dataset.start];
    st.disabled = true;
    try { await api("/api/jobs", { body: { path: m.path, preset: $("#preset").value, n_trials: +trialsInput.value } }); await pollJobs(); }
    catch (err) { toast(err.message); st.disabled = false; }
  }
};

/* ---------------------------------------------------------------- jobs */
const primary = j => Object.keys(j.baseline)[0] || Object.keys(j.trials.at(-1)?.scores || {})[0];
function chart(j, key) {
  const pts = j.trials.map(t => [t.trial, parseFloat(t.scores[key])]).filter(p => !isNaN(p[1]));
  const base = parseFloat(j.baseline[key]);
  const max = Math.max(1, isNaN(base) ? 0 : base, ...pts.map(p => p[1]));
  const W = 380, H = 62, x = n => 30 + (W - 34) * (n - 1) / Math.max(1, j.n_trials - 1), y = v => 6 + (H - 12) * (1 - v / max);
  const line = pts.map(([n, v]) => `${x(n).toFixed(1)},${y(v).toFixed(1)}`).join(" ");
  return `<svg class="chart" viewBox="0 0 ${W} ${H + 14}">
    <text x="0" y="10">${Math.round(max)}</text><text x="0" y="${H / 2 + 4}">${Math.round(max / 2)}</text><text x="8" y="${H - 2}">0</text>
    <path d="M28 4V${H - 4}H${W}" stroke="#3a3a40" fill="none"/>
    <polyline points="${line}" fill="none" stroke="#e0383b" stroke-width="1.5"/>
    ${pts.map(([n, v]) => `<circle cx="${x(n)}" cy="${y(v)}" r="2.2" fill="#ff4a4d"/>`).join("")}
    <text x="${W / 2 - 30}" y="${H + 12}">Trial (1 – ${j.n_trials})</text></svg>`;
}
function jobCard(j) {
  const gguf = j.kind === "gguf";
  const head = `<div class="avatar sm" style="color:${hue(j.info?.model_type)}">${svg(gguf ? "gguf" : j.info?.is_moe ? "moe" : "cube")}</div>
    <div class="name"><b>${esc(j.name)}</b><span>${gguf ? `Convert to GGUF · ${GGUF_LABEL[j.gguf_type] || ""}`
      : `${esc(presetTitle(j.preset))} · ${j.n_trials} trials${j.quantization === "bnb_4bit" ? " · 4-bit" : ""}`}</span></div>`;
  const key = primary(j), last = j.trials.at(-1)?.scores?.[key];
  const logBtn = `<button class="btn" data-log="${j.id}">${svg("logs")}View Log</button>`;

  const timers = `<div class="timers"><div>${svg("clock")}Elapsed: <b>${clock(j.elapsed_seconds)}</b></div>
      <div>${svg("hourglass")}Time left: <b>${j.eta_seconds == null ? "calculating…" : "≈ " + clock(j.eta_seconds)}</b></div></div>`;
  if (gguf && j.status === "running") return `<div class="card job running">${head}
    <div><div class="status"><b>Running</b> — ${esc(j.phase)}</div>
      <div class="barrow"><div class="bar"><div style="width:${j.progress_percent}%"></div></div><b>${Math.floor(j.progress_percent)}%</b></div></div>
    ${timers}<div class="jobact"><button class="btn ghost-red" data-cancel="${j.id}">${svg("x")}Cancel</button></div></div>`;
  if (gguf && j.status === "done") return `<div class="card job">${head}
    <div class="status"><span class="ok">${svg("check", 'style="vertical-align:-4px"')} Completed</span><br>
      <span class="muted">${esc((j.output_dir || j.save_dir).split(/[\\/]/).pop())}</span></div>
    <div class="timers">${j.elapsed_seconds != null ? `<div>${svg("clock")}Elapsed: <b>${clock(j.elapsed_seconds)}</b></div>` : ""}</div>
    <div class="jobact"><div class="row"><button class="btn" data-open="${esc(j.output_dir || j.save_dir)}">${svg("folder")}Open Folder</button>${logBtn}</div></div></div>`;

  if (j.status === "running") return `<div class="card job running">${head}
    <div><div class="status"><b>Running</b> — ${esc(j.phase)}</div>
      <div class="barrow"><div class="bar"><div style="width:${j.progress_percent}%"></div></div><b>${Math.floor(j.progress_percent)}%</b></div>
      ${j.detail ? `<div class="sublabel">${svg("dl")}${esc(j.detail.label)}</div>
        <div class="barrow subbar"><div class="bar"><div style="width:${j.detail.percent}%"></div></div><b>${j.detail.percent}%</b></div>` : ""}</div>
    <div class="timers"><div>${svg("clock")}Elapsed: <b>${clock(j.elapsed_seconds)}</b></div>
      <div>${svg("hourglass")}Time left: <b>${j.eta_seconds == null ? "calculating…" : "≈ " + clock(j.eta_seconds)}</b></div></div>
    <div class="jobact"><button class="btn ghost-red" data-cancel="${j.id}">${svg("x")}Cancel</button><small>Progress is saved.<br>Re-queue to resume.</small></div>
    ${key ? `<div class="jobextra">${chart(j, key)}<div class="scores"><b>Scores</b> (${esc(key)})<br>
      Original: <b>${esc(j.baseline[key] ?? "–")}</b><span class="arrow">→</span><span class="good">Now: ${esc(last ?? "–")}</span></div></div>` : ""}
  </div>`;

  if (j.status === "queued") return `<div class="card job">${head}
    <div class="status">${svg("clock", 'style="vertical-align:-4px"')} <b>Queued</b> <span class="muted">(${j.queue_position === 1 ? "next up" : "position " + j.queue_position})</span></div><div></div>
    <div class="jobact"><div class="row"><button class="iconbtn" title="Run sooner" data-move="${j.id}" data-dir="up">${svg("up")}</button>
      <button class="iconbtn" title="Run later" data-move="${j.id}" data-dir="down">${svg("arrowdown")}</button>
      <button class="iconbtn del" title="Remove from queue" data-dequeue="${j.id}">${svg("trash")}</button></div></div></div>`;

  if (j.status === "done") {
    const o = parseFloat(j.baseline[key]), f = parseFloat(j.final_scores?.[key] ?? last);
    const pct = !isNaN(o) && !isNaN(f) && o ? ` <span class="good">(${((f - o) / o * 100).toFixed(1).replace("-", "−")}%)</span>` : "";
    return `<div class="card job">${head}
      <div class="status"><span class="ok">${svg("check", 'style="vertical-align:-4px"')} Completed</span><br>
        ${key ? `${esc(key)}: ${esc(j.baseline[key] ?? "–")}<span class="arrow"> → </span><span class="good">${esc(j.final_scores?.[key] ?? last ?? "–")}</span>${pct}` : ""}</div>
      <div class="timers">${j.elapsed_seconds != null ? `<div>${svg("clock")}Elapsed: <b>${clock(j.elapsed_seconds)}</b></div>` : ""}</div>
      <div class="jobact"><div class="row"><button class="btn" data-ggufjob="${j.id}" title="Save a GGUF copy of the result">${svg("gguf")}Make GGUF</button>
        <button class="btn" data-open="${esc(j.output_dir || j.save_dir)}">${svg("folder")}Open Folder</button>${logBtn}</div></div></div>`;
  }

  const why = { failed: "Failed", cancelled: "Cancelled", interrupted: "Interrupted" }[j.status] || j.status;
  return `<div class="card job">${head}
    <div class="status"><span class="bad">${svg("alert", 'style="vertical-align:-4px"')} ${why}</span>
      <span class="muted">${j.trial ? `at trial ${j.trial} of ${j.n_trials}` : ""}</span>
      ${j.error ? `<br><span class="muted">${esc(j.error)}</span>` : j.status !== "failed" ? `<br><span class="muted">${gguf ? "Retry starts the conversion again." : "Progress is saved. Retry resumes it."}</span>` : ""}</div>
    <div></div>
    <div class="jobact"><div class="row"><button class="btn red" data-retry="${j.id}">${svg("retry")}Retry</button>${logBtn}
      <button class="iconbtn del" title="Remove" data-delete="${j.id}">${svg("trash")}</button></div></div></div>`;
}
function renderJobs() {
  const n = state.jobs.length, html = n ? state.jobs.map(jobCard).join("")
    : `<div class="empty">${svg("queue")}<h4>No jobs in queue</h4><p>Add a model and click <b>Start</b> to begin optimization.<br>Jobs will appear here and run in order.</p></div>`;
  $("#jobs-count").textContent = $("#jobs-count-2").textContent = n ? `(${n})` : "";
  $$(".jobs-list").forEach(el => el.innerHTML = html);
}
async function pollJobs() {
  try { state.jobs = await api("/api/jobs"); } catch { return; }
  if (state.pointerDown) return;  // don't rebuild buttons mid-click
  renderJobs(); renderModels();
  if ($('[data-view="logs"]').classList.contains("active")) renderLogList();
}
addEventListener("pointerdown", () => state.pointerDown = true);
addEventListener("pointerup", () => setTimeout(() => state.pointerDown = false, 50));

document.addEventListener("click", async e => {
  const b = e.target.closest("[data-cancel],[data-move],[data-dequeue],[data-delete],[data-retry],[data-open],[data-log],[data-ggufjob]");
  if (!b) return;
  const d = b.dataset;
  try {
    if (d.cancel && confirm(state.jobs.find(x => x.id === d.cancel)?.kind === "gguf"
        ? "Stop this conversion? The unfinished file is deleted."
        : "Stop this job? Its progress is kept, and starting it again resumes it."))
      await api(`/api/jobs/${d.cancel}/cancel`, { body: {} });
    if (d.move) await api(`/api/jobs/${d.move}/move`, { body: { direction: d.dir } });
    if (d.dequeue) { await api(`/api/jobs/${d.dequeue}/cancel`, { body: {} }); await api(`/api/jobs/${d.dequeue}`, { method: "DELETE" }); }
    if (d.delete) await api(`/api/jobs/${d.delete}`, { method: "DELETE" });
    if (d.retry) {
      const j = state.jobs.find(x => x.id === d.retry);
      await api("/api/jobs", { body: j.kind === "gguf" ? { kind: "gguf", path: j.model, gguf_type: j.gguf_type }
        : { path: j.model, preset: j.preset, n_trials: j.n_trials, quantization: j.quantization, save_dir: j.save_dir } });
    }
    if (d.ggufjob) {
      const j = state.jobs.find(x => x.id === d.ggufjob);
      await api("/api/jobs", { body: { kind: "gguf", path: j.output_dir || j.save_dir } });
    }
    if (d.open) await api("/api/open", { body: { path: d.open } });
    if (d.log) { state.logJob = d.log; showTab("logs"); }
  } catch (err) { toast(err.message); }
  pollJobs();
});

/* ---------------------------------------------------------------- logs */
function renderLogList() {
  const started = state.jobs.filter(j => j.started);
  if (!state.logJob && started[0]) state.logJob = started[0].id;
  $("#log-jobs").innerHTML = started.length ? started.map(j => `<button class="log-item ${j.id === state.logJob ? "active" : ""}" data-pick="${j.id}">
      <b>${esc(j.name)}</b><small>${esc(j.status)} · ${new Date(j.started * 1000).toLocaleString()}</small></button>`).join("")
    : `<p class="hint">No runs yet.</p>`;
}
$("#log-jobs").onclick = e => { const b = e.target.closest("[data-pick]"); if (b) { state.logJob = b.dataset.pick; renderLogList(); loadLog(); } };
async function loadLog() {
  if (!state.logJob) return;
  const pre = $("#log-text"), atBottom = pre.scrollHeight - pre.scrollTop - pre.clientHeight < 40;
  try { pre.textContent = await api(`/api/jobs/${state.logJob}/log`) || "No output yet."; } catch (e) { pre.textContent = e.message; }
  $("#log-title").textContent = "Log · " + (state.jobs.find(j => j.id === state.logJob)?.name || "");
  if (atBottom) pre.scrollTop = pre.scrollHeight;
}
setInterval(() => $('[data-view="logs"]').classList.contains("active") && loadLog(), 2000);

/* ---------------------------------------------------------------- drag overlay (app.py does the actual drop) */
let dragDepth = 0;
addEventListener("dragenter", e => { e.preventDefault(); dragDepth++; document.body.classList.add("dragging"); });
addEventListener("dragleave", () => { if (--dragDepth <= 0) { dragDepth = 0; document.body.classList.remove("dragging"); } });
addEventListener("dragover", e => e.preventDefault());
addEventListener("drop", e => {
  e.preventDefault(); dragDepth = 0; document.body.classList.remove("dragging");
  if (!pyapi()) toast("Drag and drop works in the app window. In a browser, use Browse.");
});

/* ---------------------------------------------------------------- start */
paintIcons();
renderModels(); renderJobs();
loadSystem(); loadPresets().catch(e => toast(e.message));
api("/api/settings").then(s => { state.settings = s; paintSettings(); });
pollJobs(); setInterval(pollJobs, 1000);
