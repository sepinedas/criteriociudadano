"use strict";

const VERDICT_LABEL = {
  FALSO: "Falso", ENGANOSO: "Engañoso", OPINION: "Opinión debatible",
  CIERTO_VALIOSO: "Cierto y valioso", NO_VERIFICABLE: "No verificable", IRRELEVANTE: "Irrelevante",
};
const VERDICT_COLOR = {
  FALSO: "#e63946", ENGANOSO: "#f59e0b", OPINION: "#2b7bd6",
  CIERTO_VALIOSO: "#0f9d6b", NO_VERIFICABLE: "#8a8aa0", IRRELEVANTE: "#d6d2c2",
};
const CAT_LABEL = {
  diputado: "Diputado/a", ministro: "Ministro/a", ex_presidente: "Expresidente/a", abogado: "Abogado/a",
  periodista: "Periodista", medio: "Medio", otro: "Otro", sin_cuenta: "Sin cuenta",
};
const LEAN_LABEL = {
  oficialismo: "Oficialismo", oposicion: "Oposición", independiente: "Independiente",
  no_aplica: "No aplica", sin_cuenta: "Sin cuenta",
};
const REVIEW_LABEL = {
  pendiente: "Pendiente de revisión", aprobado: "Aprobado, listo para publicar", rechazado: "Rechazado",
  publicado: "Publicado", sin_borrador: "Sin borrador",
};

let STATUS = null;
let reviewFilter = "pendiente";

// ------------------------------------------------------------ utilidades
const $ = (s, el = document) => el.querySelector(s);
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const xLen = (t) => (t || "").replace(/https?:\/\/\S+/g, "x".repeat(23)).length;
const fmtDate = (s) => {
  if (!s) return "";
  const d = new Date(s);
  return isNaN(d) ? s : d.toLocaleString("es-CR", { dateStyle: "medium", timeStyle: "short" });
};
const linkify = (s) => esc(s).replace(/(https?:\/\/[^\s<]+)/g, '<a href="$1" target="_blank" rel="noopener">$1</a>');

async function api(path, opts = {}) {
  const res = await fetch(path, {
    headers: { "Content-Type": "application/json" },
    ...opts,
    body: opts.body ? JSON.stringify(opts.body) : undefined,
  });
  let data = null;
  try { data = await res.json(); } catch { /* sin cuerpo */ }
  if (!res.ok) throw new Error((data && data.detail) || `Error ${res.status}`);
  return data;
}

let toastTimer;
function toast(msg, isError = false) {
  const t = $("#toast");
  t.textContent = msg;
  t.className = "toast show" + (isError ? " error" : "");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => (t.className = "toast"), isError ? 6000 : 3500);
}

async function busy(text, fn) {
  $("#busyText").textContent = text;
  $("#busy").hidden = false;
  try { return await fn(); } finally { $("#busy").hidden = true; }
}

// ------------------------------------------------------------ estado
async function loadStatus() {
  STATUS = await api("/api/status");
  const s = STATUS;
  $("#statusChips").innerHTML = [
    `<span class="chip ${s.claude ? "ok" : "off"}" title="Modelo: ${esc(s.model)}">Claude</span>`,
    `<span class="chip ${s.x_read ? "ok" : "off"}">X lectura</span>`,
    `<span class="chip ${s.x_write ? "ok" : "off"}">X publicación</span>`,
    s.dry_run ? `<span class="chip warn" title="DRY_RUN=true en .env">MODO SIMULACIÓN</span>` : "",
    s.auto_collect_minutes ? `<span class="chip">Auto cada ${s.auto_collect_minutes} min</span>` : "",
  ].join("");
  setBadge("#badgeReview", s.counts.pendientes + s.counts.aprobados);
  setBadge("#badgeNew", s.counts.nuevos);
}
function setBadge(sel, n) {
  const b = $(sel);
  b.textContent = n || "";
  b.classList.toggle("zero", !n);
}

// ------------------------------------------------------------ pestañas
document.querySelectorAll(".tab").forEach((t) =>
  t.addEventListener("click", () => {
    document.querySelectorAll(".tab").forEach((x) => x.classList.toggle("active", x === t));
    document.querySelectorAll(".view").forEach((v) => v.classList.toggle("active", v.id === "view-" + t.dataset.view));
    render(t.dataset.view);
  })
);
function render(view) {
  ({ review: renderReviews, posts: renderPosts, accounts: renderAccounts, balance: renderBalance }[view])();
}
function refreshAll() {
  loadStatus();
  const active = $(".tab.active").dataset.view;
  render(active);
}

// ------------------------------------------------------------ revisión
document.querySelectorAll("#reviewFilters .pill").forEach((p) =>
  p.addEventListener("click", () => {
    document.querySelectorAll("#reviewFilters .pill").forEach((x) => x.classList.toggle("active", x === p));
    reviewFilter = p.dataset.status;
    renderReviews();
  })
);

async function renderReviews() {
  const list = $("#reviewList");
  const items = await api(`/api/reviews?status=${reviewFilter}`);
  if (!items.length) {
    list.innerHTML = emptyReview();
    $("#btnDemo")?.addEventListener("click", loadDemo);
    $("#btnGoPosts")?.addEventListener("click", () => $('.tab[data-view="posts"]').click());
    return;
  }
  list.innerHTML = items.map(reviewCard).join("");
  list.querySelectorAll(".card").forEach(bindCard);
}

function emptyReview() {
  if (reviewFilter !== "pendiente") return `<div class="empty"><h3>Nada por aquí</h3><p>No hay elementos en este estado.</p></div>`;
  return `<div class="empty">
    <h3>No hay borradores pendientes</h3>
    <p>Recolectá publicaciones de las cuentas que seguís y analizalas con Claude. Los borradores aparecerán aquí para que los revisés.</p>
    <button class="btn primary" id="btnGoPosts">Ir a publicaciones</button>
    <button class="btn" id="btnDemo">Cargar datos de ejemplo</button>
  </div>`;
}

function reviewCard(r) {
  const editable = !["publicado"].includes(r.review_status) && r.draft;
  const text = r.final_text ?? r.draft ?? "";
  const conf = Math.round((r.confidence || 0) * 100);
  const sources = (r.sources || []).map((s) => `<li><a href="${esc(s.url)}" target="_blank" rel="noopener">${esc(s.title || s.url)}</a></li>`).join("");
  const lowConf = r.draft && conf < 70 && ["FALSO", "ENGANOSO"].includes(r.verdict)
    ? `<div class="lowconf">⚠️ Confianza baja: verificá las fuentes personalmente antes de aprobar.</div>` : "";
  let actions = "";
  if (r.review_status === "pendiente") {
    actions = `<button class="btn ok" data-act="approve">✓ Aprobar</button>
               <button class="btn bad" data-act="reject">✕ Rechazar</button>`;
  } else if (r.review_status === "aprobado") {
    actions = `<button class="btn go" data-act="publish">📣 Publicar${STATUS?.dry_run || r.is_example ? " (simulado)" : ""}</button>
               <button class="btn" data-act="unapprove">↺ Volver a pendiente</button>`;
  } else if (r.review_status === "rechazado") {
    actions = `<button class="btn" data-act="unapprove">↺ Recuperar</button>`;
  }
  if (text) actions += `<button class="btn" data-act="copy">⧉ Copiar</button>`;
  if (r.review_status !== "publicado" && !r.is_example) actions += `<button class="btn" data-act="reanalyze">⟳ Reanalizar</button>`;

  let statusLine = REVIEW_LABEL[r.review_status] || r.review_status;
  if (r.review_status === "publicado") {
    statusLine = r.publish_mode === "simulacion" ? "Publicado en modo simulación (no salió a X)"
      : `Publicado en X ${r.published_id ? `· <a href="https://x.com/i/status/${esc(r.published_id)}" target="_blank" rel="noopener">ver post</a>` : ""}`;
  }

  return `<article class="card" data-id="${r.id}" data-post="${r.post_id}">
    <div class="orig">
      <div class="author">
        <strong>@${esc(r.author_handle)}</strong>
        ${r.author_name ? `<span class="meta">${esc(r.author_name)}</span>` : ""}
      </div>
      <div class="author">
        ${r.category ? `<span class="tagmini">${esc(CAT_LABEL[r.category] || r.category)}</span>` : ""}
        ${r.leaning && r.leaning !== "no_aplica" ? `<span class="tagmini">${esc(LEAN_LABEL[r.leaning] || r.leaning)}</span>` : ""}
        ${r.is_example ? `<span class="tagmini example">EJEMPLO</span>` : ""}
      </div>
      <p class="quote">${linkify(r.post_text)}</p>
      <div class="meta">${fmtDate(r.posted_at)} ${r.post_url ? `· <a href="${esc(r.post_url)}" target="_blank" rel="noopener">ver original</a>` : ""}</div>
    </div>
    <div class="ana">
      <div class="verdict-row">
        <span class="verdict v-${esc(r.verdict)}">${esc(VERDICT_LABEL[r.verdict] || r.verdict)}</span>
        <div class="conf">Confianza ${conf}%<div class="bar"><span style="width:${conf}%"></span></div></div>
      </div>
      ${r.claim ? `<p class="claim">${esc(r.claim)}</p>` : ""}
      ${r.explanation ? `<p class="expl">${esc(r.explanation)}</p>` : ""}
      ${sources ? `<ul class="sources">${sources}</ul>` : ""}
      ${lowConf}
      ${r.draft ? `<div class="draft-box">
          <textarea ${editable ? "" : "readonly"} aria-label="Borrador">${esc(text)}</textarea>
          <span class="counter"></span>
        </div>` : ""}
      <div class="status-line">${statusLine}</div>
      <div class="actions">${actions}</div>
    </div>
  </article>`;
}

function bindCard(card) {
  const id = card.dataset.id;
  const ta = $("textarea", card);
  const counter = $(".counter", card);
  const update = () => {
    if (!ta) return;
    const n = xLen(ta.value);
    counter.textContent = `${n}/280`;
    counter.classList.toggle("over", n > 280);
  };
  update();
  let saveTimer;
  ta?.addEventListener("input", () => {
    update();
    clearTimeout(saveTimer);
    saveTimer = setTimeout(() => api(`/api/reviews/${id}`, { method: "PATCH", body: { final_text: ta.value } }).catch((e) => toast(e.message, true)), 500);
  });

  card.querySelectorAll("[data-act]").forEach((b) =>
    b.addEventListener("click", async () => {
      const act = b.dataset.act;
      try {
        if (act === "copy") {
          await navigator.clipboard.writeText(ta ? ta.value : "");
          return toast("Texto copiado");
        }
        if (ta && ["approve", "publish"].includes(act)) {
          if (xLen(ta.value) > 280) return toast("El texto supera los 280 caracteres.", true);
          await api(`/api/reviews/${id}`, { method: "PATCH", body: { final_text: ta.value } });
        }
        if (act === "approve") await api(`/api/reviews/${id}`, { method: "PATCH", body: { review_status: "aprobado" } });
        if (act === "reject") await api(`/api/reviews/${id}`, { method: "PATCH", body: { review_status: "rechazado" } });
        if (act === "unapprove") await api(`/api/reviews/${id}`, { method: "PATCH", body: { review_status: "pendiente" } });
        if (act === "publish") {
          const sim = STATUS?.dry_run || b.textContent.includes("simulado");
          if (!confirm(sim ? "Se marcará como publicado en modo simulación (no sale a X). ¿Continuar?"
                           : "Esto publicará el texto en X desde la cuenta conectada. ¿Confirmás?")) return;
          const r = await api(`/api/reviews/${id}/publish`, { method: "POST" });
          toast(r.mode === "simulacion" ? "Simulado: no se publicó en X" : "¡Publicado en X!");
        }
        if (act === "reanalyze") {
          await busy("Claude está verificando la publicación…", () => api(`/api/posts/${card.dataset.post}/analyze`, { method: "POST" }));
          toast("Análisis actualizado");
        }
        refreshAll();
      } catch (e) { toast(e.message, true); }
    })
  );
}

async function loadDemo() {
  try {
    const r = await api("/api/demo", { method: "POST" });
    toast(`Datos de ejemplo cargados (${r.agregados} publicaciones ficticias)`);
    refreshAll();
  } catch (e) { toast(e.message, true); }
}

// ------------------------------------------------------------ publicaciones
$("#postFilter").addEventListener("change", renderPosts);
$("#btnCollect").addEventListener("click", async () => {
  try {
    const r = await busy("Recolectando publicaciones de X…", () => api("/api/collect", { method: "POST" }));
    const errs = r.results.filter((x) => x.error);
    toast(`${r.total} publicaciones nuevas` + (errs.length ? ` · ${errs.length} cuenta(s) con error: ${errs[0].error}` : ""), !!errs.length);
    refreshAll();
  } catch (e) { toast(e.message, true); }
});
$("#btnAnalyze").addEventListener("click", async () => {
  const limit = $("#analyzeLimit").value;
  try {
    const r = await busy(`Claude está verificando hasta ${limit} publicaciones… (puede tardar un poco)`,
      () => api(`/api/analyze-pending?limit=${limit}`, { method: "POST" }));
    toast(`${r.analizados} analizadas` + (r.errores.length ? ` · ${r.errores.length} con error: ${r.errores[0].error}` : ""), !!r.errores.length);
    refreshAll();
  } catch (e) { toast(e.message, true); }
});
$("#manualForm").addEventListener("submit", async (ev) => {
  ev.preventDefault();
  const f = new FormData(ev.target);
  try {
    await api("/api/posts/manual", { method: "POST", body: Object.fromEntries(f) });
    ev.target.reset();
    toast("Publicación agregada");
    refreshAll();
  } catch (e) { toast(e.message, true); }
});

async function renderPosts() {
  const status = $("#postFilter").value;
  const posts = await api("/api/posts" + (status ? `?status=${status}` : ""));
  const list = $("#postList");
  if (!posts.length) {
    list.innerHTML = `<div class="empty"><h3>Sin publicaciones</h3><p>${status === "nuevo"
      ? "No hay publicaciones sin analizar. Recolectá de X o agregá una manualmente." : "No hay publicaciones en este estado."}</p></div>`;
    return;
  }
  list.innerHTML = posts.map((p) => `
    <div class="row" data-id="${p.id}">
      <div class="grow">
        <div class="author">
          <strong>@${esc(p.author_handle)}</strong>
          ${p.category ? `<span class="tagmini">${esc(CAT_LABEL[p.category] || p.category)}</span>` : ""}
          <span class="tagmini">${esc(p.source)}</span>
          ${p.verdict ? `<span class="verdict v-${esc(p.verdict)}" style="font-size:15px;padding:1px 8px">${esc(VERDICT_LABEL[p.verdict])}</span>` : ""}
          <span class="meta">${fmtDate(p.posted_at || p.collected_at)}</span>
          ${p.url ? `<a class="meta" href="${esc(p.url)}" target="_blank" rel="noopener">ver</a>` : ""}
        </div>
        <p class="txt">${linkify(p.text)}</p>
      </div>
      <div class="acts">
        ${p.status !== "descartado" ? `<button class="btn small" data-act="analyze">${p.status === "analizado" ? "⟳ Reanalizar" : "🔎 Analizar"}</button>` : ""}
        ${p.status === "nuevo" || p.status === "error" ? `<button class="btn small" data-act="discard">Descartar</button>` : ""}
      </div>
    </div>`).join("");
  list.querySelectorAll("[data-act]").forEach((b) =>
    b.addEventListener("click", async () => {
      const id = b.closest(".row").dataset.id;
      try {
        if (b.dataset.act === "analyze") {
          const r = await busy("Claude está verificando la publicación…", () => api(`/api/posts/${id}/analyze`, { method: "POST" }));
          toast(`Resultado: ${VERDICT_LABEL[r.verdict]}` + (r.draft ? " · borrador listo en Revisión" : ""));
        } else {
          await api(`/api/posts/${id}/discard`, { method: "POST" });
        }
        refreshAll();
      } catch (e) { toast(e.message, true); }
    })
  );
}

// ------------------------------------------------------------ cuentas
function fillSelects() {
  $("#catSelect").innerHTML = STATUS.categories.map((c) => `<option value="${c}">${CAT_LABEL[c] || c}</option>`).join("");
  $("#leanSelect").innerHTML = STATUS.leanings.map((c) => `<option value="${c}" ${c === "no_aplica" ? "selected" : ""}>${LEAN_LABEL[c] || c}</option>`).join("");
}
$("#accountForm").addEventListener("submit", async (ev) => {
  ev.preventDefault();
  const f = Object.fromEntries(new FormData(ev.target));
  if (!f.name) delete f.name;
  try {
    await api("/api/accounts", { method: "POST", body: f });
    ev.target.reset();
    fillSelects();
    toast(`@${f.handle.replace("@", "")} agregada`);
    refreshAll();
  } catch (e) { toast(e.message, true); }
});

async function renderAccounts() {
  if (STATUS) fillSelects();
  const accs = await api("/api/accounts");
  const list = $("#accountList");
  if (!accs.length) {
    list.innerHTML = `<div class="empty"><h3>Aún no seguís cuentas</h3><p>Agregá figuras públicas y medios de todo el espectro para mantener el balance.</p></div>`;
    return;
  }
  const opts = (arr, labels, sel) => arr.map((v) => `<option value="${v}" ${v === sel ? "selected" : ""}>${labels[v] || v}</option>`).join("");
  list.innerHTML = accs.map((a) => `
    <div class="row ${a.active ? "" : "inactive"}" data-id="${a.id}">
      <div class="grow">
        <div class="author"><strong>@${esc(a.handle)}</strong><span class="meta">${esc(a.name || "")}</span></div>
        <div class="meta">${a.posts} publicaciones · ${a.last_collected_at ? "última recolección " + fmtDate(a.last_collected_at) : "nunca recolectada"}</div>
      </div>
      <select data-field="category" aria-label="Tipo">${opts(STATUS.categories, CAT_LABEL, a.category)}</select>
      <select data-field="leaning" aria-label="Afinidad">${opts(STATUS.leanings, LEAN_LABEL, a.leaning)}</select>
      <div class="acts">
        <button class="btn small" data-act="toggle">${a.active ? "Pausar" : "Activar"}</button>
        ${a.active ? `<button class="btn small" data-act="collect">⟳ Recolectar</button>` : ""}
        <button class="btn small bad" data-act="delete">Quitar</button>
      </div>
    </div>`).join("");
  list.querySelectorAll(".row").forEach((row) => {
    const id = row.dataset.id;
    row.querySelectorAll("select").forEach((s) =>
      s.addEventListener("change", () => api(`/api/accounts/${id}`, { method: "PATCH", body: { [s.dataset.field]: s.value } })
        .then(() => toast("Guardado")).catch((e) => toast(e.message, true))));
    row.querySelectorAll("[data-act]").forEach((b) =>
      b.addEventListener("click", async () => {
        try {
          if (b.dataset.act === "toggle") await api(`/api/accounts/${id}`, { method: "PATCH", body: { active: row.classList.contains("inactive") } });
          if (b.dataset.act === "delete") {
            if (!confirm("¿Dejar de seguir esta cuenta? Sus publicaciones ya guardadas se conservan.")) return;
            await api(`/api/accounts/${id}`, { method: "DELETE" });
          }
          if (b.dataset.act === "collect") {
            const r = await busy("Recolectando…", () => api(`/api/collect?account_id=${id}`, { method: "POST" }));
            const res = r.results[0] || {};
            toast(res.error ? res.error : `${r.total} publicaciones nuevas`, !!res.error);
          }
          refreshAll();
        } catch (e) { toast(e.message, true); }
      }));
  });
}

// ------------------------------------------------------------ balance
const VORDER = ["FALSO", "ENGANOSO", "OPINION", "CIERTO_VALIOSO", "NO_VERIFICABLE", "IRRELEVANTE"];

function stackRows(data, labels) {
  const groups = {};
  data.forEach((d) => { (groups[d.grupo] ||= {})[d.verdict] = d.n; });
  const keys = Object.keys(groups);
  if (!keys.length) return `<p class="meta">Sin datos todavía.</p>`;
  return keys.map((g) => {
    const total = Object.values(groups[g]).reduce((a, b) => a + b, 0);
    const segs = VORDER.filter((v) => groups[g][v]).map((v) =>
      `<span title="${VERDICT_LABEL[v]}: ${groups[g][v]}" style="width:${(groups[g][v] / total) * 100}%;background:${VERDICT_COLOR[v]}"></span>`).join("");
    return `<div class="bal-row"><span>${esc(labels[g] || g)}</span><div class="stack">${segs}</div><span>${total}</span></div>`;
  }).join("");
}

function ratioWarning(data) {
  const neg = {}, pos = {};
  data.forEach((d) => {
    if (["FALSO", "ENGANOSO"].includes(d.verdict)) neg[d.grupo] = (neg[d.grupo] || 0) + d.n;
    if (d.verdict === "CIERTO_VALIOSO") pos[d.grupo] = (pos[d.grupo] || 0) + d.n;
  });
  const of = neg.oficialismo || 0, op = neg.oposicion || 0;
  if (of + op >= 6 && Math.max(of, op) / Math.max(1, Math.min(of, op)) >= 3) {
    return `<div class="warnbox">⚠️ Las refutaciones están muy concentradas en un sector (${of} oficialismo vs ${op} oposición). Revisá si la selección de cuentas está balanceada.</div>`;
  }
  return "";
}

async function renderBalance() {
  const s = await api("/api/stats");
  $("#balAnalyzed").innerHTML = stackRows(s.by_leaning, LEAN_LABEL);
  $("#balPublished").innerHTML = stackRows(s.published, LEAN_LABEL) + ratioWarning(s.published);
  $("#balCategory").innerHTML = stackRows(s.by_category, CAT_LABEL);
  $("#balFollowed").innerHTML = s.followed.length
    ? `<div class="kv">${s.followed.map((f) => `<span>${esc(LEAN_LABEL[f.grupo] || f.grupo)}</span><b>${f.n}</b>`).join("")}</div>`
    : `<p class="meta">No hay cuentas activas.</p>`;
  const u = s.usage;
  $("#balUsage").innerHTML = `<div class="kv">
      <span>Análisis reales</span><b>${u.analyses}</b>
      <span>Búsquedas web</span><b>${u.searches}</b>
      <span>Tokens de entrada</span><b>${u.input_tokens.toLocaleString("es-CR")}</b>
      <span>Tokens de salida</span><b>${u.output_tokens.toLocaleString("es-CR")}</b>
    </div><p class="hint">Modelo: ${esc(STATUS?.model || "")}. Consultá precios vigentes en la consola de Anthropic.</p>`;
  $("#legend").innerHTML = VORDER.map((v) => `<span><i style="background:${VERDICT_COLOR[v]}"></i>${VERDICT_LABEL[v]}</span>`).join("");
}

// ------------------------------------------------------------ inicio
(async () => {
  try {
    await loadStatus();
    renderReviews();
  } catch (e) { toast("No se pudo conectar con el servidor: " + e.message, true); }
})();
