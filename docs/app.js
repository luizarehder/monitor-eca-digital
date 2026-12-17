"use strict";

// ───────────────────────── textos (PT / EN) ─────────────────────────

const L = {
  pt: {
    titulo: "Monitor ECA Digital",
    subtitulo: "Notícias, normas e decisões sobre a Lei nº 15.211/2025 e a proteção de crianças e adolescentes no ambiente digital",
    aba_noticias: "Notícias", aba_boletins: "Boletins", aba_sobre: "Fontes e dados",
    busca: "Buscar em títulos, resumos e entidades…", mais: "Mostrar mais",
    todas_cat: "Todas as categorias", todas_jur: "Todas as jurisdições", todos_temas: "Todos os temas",
    todos_grupos: "Todos os tipos de fonte",
    periodos: [["7", "Últimos 7 dias"], ["30", "Últimos 30 dias"], ["90", "Últimos 90 dias"], ["365", "Últimos 12 meses"], ["", "Todo o período"]],
    rels: [["4", "Relevância alta (4+)"], ["2", "Relevância 2+"], ["0", "Tudo, inclusive descartados"]],
    item: "item", itens: "itens", vazio: "Nenhum item com esses filtros.",
    por_que: "Por que importa:", relevancia: "relevância", rel_titulo: "Relevância atribuída pela IA (0 a 5)",
    curadoria: "Curadoria da equipe", traducao_auto: "tradução automática",
    status: (d, total, novos) => `Atualizado em ${d} · ${total} itens na base · ${novos} novos na última varredura`,
    boletim_de: "Boletim de", versao_md: "versão em Markdown", sem_boletins: "Ainda não há boletins.",
    col_fonte: "Fonte", col_situacao: "Situação", col_coletados: "Coletados", col_mantidos: "Mantidos",
    erro: "erro", rodape: "Projeto de pesquisa · FGV · atualização semanal via GitHub Actions",
    botao_lang: "English", aviso_mt: "",
    locale: "pt-BR", html_lang: "pt-BR",
  },
  en: {
    titulo: "ECA Digital Monitor",
    subtitulo: "News, rules and decisions on Brazil's Digital Statute for Children and Adolescents (Law 15.211/2025) and child online safety",
    aba_noticias: "News", aba_boletins: "Briefings", aba_sobre: "Sources & data",
    busca: "Search titles, summaries and entities…", mais: "Show more",
    todas_cat: "All categories", todas_jur: "All jurisdictions", todos_temas: "All topics",
    todos_grupos: "All source types",
    periodos: [["7", "Last 7 days"], ["30", "Last 30 days"], ["90", "Last 90 days"], ["365", "Last 12 months"], ["", "All time"]],
    rels: [["4", "High relevance (4+)"], ["2", "Relevance 2+"], ["0", "Everything, including discarded"]],
    item: "item", itens: "items", vazio: "No items match these filters.",
    por_que: "Why it matters:", relevancia: "relevance", rel_titulo: "Relevance assigned by AI (0 to 5)",
    curadoria: "Team pick", traducao_auto: "machine translation",
    status: (d, total, novos) => `Updated ${d} · ${total} items · ${novos} new in the latest scan`,
    boletim_de: "Briefing of", versao_md: "Markdown version (Portuguese)", sem_boletins: "No briefings yet.",
    col_fonte: "Source", col_situacao: "Status", col_coletados: "Collected", col_mantidos: "Kept",
    erro: "error", rodape: "Research project · FGV (Brazil) · updated weekly via GitHub Actions",
    botao_lang: "Português",
    aviso_mt: "Titles and summaries are machine-translated from Portuguese (DeepL) and may contain inaccuracies. Always check the original source.",
    locale: "en-US", html_lang: "en",
  },
};

const MAPAS = {
  pt: {
    cat: {
      legislacao: "Legislativo", regulamentacao: "Regulamentação", fiscalizacao: "Fiscalização e sanções",
      jurisprudencia: "Tribunais", implementacao: "Implementação pelas plataformas",
      sociedade_civil_academia: "Sociedade civil e academia", debate_publico: "Debate público",
    },
    jur: {
      brasil: "Brasil", uniao_europeia: "União Europeia", reino_unido: "Reino Unido",
      estados_unidos: "Estados Unidos", australia: "Austrália", america_latina: "América Latina",
      global_multilateral: "Global / multilateral", outra: "Outra",
    },
    tema: {
      verificacao_idade: "Verificação de idade", supervisao_parental: "Supervisão parental",
      dados_pessoais_criancas: "Dados pessoais de crianças", publicidade_perfilamento: "Publicidade e perfilamento",
      jogos_loot_boxes: "Jogos e loot boxes", conteudo_nocivo_moderacao: "Conteúdo nocivo e moderação",
      exploracao_abuso_sexual: "Exploração e abuso sexual", design_viciante: "Design viciante",
      idade_minima_redes_sociais: "Idade mínima em redes sociais", lojas_aplicativos: "Lojas de aplicativos",
      inteligencia_artificial: "Inteligência artificial", educacao_escolas: "Educação e escolas",
      governanca_autoridade: "Governança e autoridade reguladora", outro: "Outro",
    },
    grupo: {
      curadoria: "Curadoria da equipe", oficial: "Fontes oficiais", nacional: "Imprensa nacional",
      sociedade_civil: "Sociedade civil e academia", internacional: "Internacional",
    },
  },
  en: {
    cat: {
      legislacao: "Legislation", regulamentacao: "Regulation", fiscalizacao: "Enforcement and sanctions",
      jurisprudencia: "Courts", implementacao: "Platform implementation",
      sociedade_civil_academia: "Civil society and academia", debate_publico: "Public debate",
    },
    jur: {
      brasil: "Brazil", uniao_europeia: "European Union", reino_unido: "United Kingdom",
      estados_unidos: "United States", australia: "Australia", america_latina: "Latin America",
      global_multilateral: "Global / multilateral", outra: "Other",
    },
    tema: {
      verificacao_idade: "Age assurance", supervisao_parental: "Parental controls",
      dados_pessoais_criancas: "Children's personal data", publicidade_perfilamento: "Advertising and profiling",
      jogos_loot_boxes: "Games and loot boxes", conteudo_nocivo_moderacao: "Harmful content and moderation",
      exploracao_abuso_sexual: "Sexual exploitation and abuse", design_viciante: "Addictive design",
      idade_minima_redes_sociais: "Social media minimum age", lojas_aplicativos: "App stores",
      inteligencia_artificial: "Artificial intelligence", educacao_escolas: "Education and schools",
      governanca_autoridade: "Governance and regulator", outro: "Other",
    },
    grupo: {
      curadoria: "Team pick", oficial: "Official sources", nacional: "Brazilian press",
      sociedade_civil: "Civil society and academia", internacional: "International",
    },
  },
};

const PAGE = 40;
const $ = (id) => document.getElementById(id);
let ITEMS = [], DIGESTS = [], STATUS = null;
let shown = PAGE;
let LANG = "pt";
const T = (k) => L[LANG][k];
const M = () => MAPAS[LANG];

// ───────────────────────── utilidades ─────────────────────────

function esc(s) {
  return String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}
function fold(s) {
  return String(s ?? "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
}
function dateOf(it) { return it.publicado_em || it.coletado_em || ""; }
function fmtDate(iso, withTime) {
  if (!iso) return "";
  const d = new Date(iso);
  const opts = withTime ? { dateStyle: "medium", timeStyle: "short" } : { dateStyle: "medium" };
  return d.toLocaleString(T("locale"), { ...opts, timeZone: "America/Sao_Paulo" });
}
function rel(it) { return it.ia ? it.ia.relevancia : 3; }

function storageGet(k) { try { return localStorage.getItem(k); } catch { return null; } }
function storageSet(k, v) { try { localStorage.setItem(k, v); } catch { /* sem armazenamento */ } }

// Textos do item no idioma da página. `traduzido` indica tradução automática.
function texto(it) {
  const ia = it.ia || {};
  if (LANG === "en") {
    const en = it.en || {};
    const nativo = it.idioma === "en";
    return {
      titulo: en.titulo || it.titulo,
      tituloTraduzido: !!en.titulo && !nativo,
      semTraducao: !en.titulo && !nativo,
      resumo: en.resumo || (ia.resumo ? "" : (it.idioma === "en" ? it.trecho : "")),
      porQue: en.por_que_importa || "",
      original: it.titulo,
    };
  }
  const pt = it.pt || {};
  return {
    titulo: pt.titulo || it.titulo,
    tituloTraduzido: !!pt.titulo,
    semTraducao: false,
    resumo: ia.resumo || it.trecho,
    porQue: ia.por_que_importa || "",
    original: it.titulo,
  };
}

// ───────────────────────── filtros e lista ─────────────────────────

function fillSelect(sel, first, entries) {
  const atual = sel.value;
  sel.innerHTML = (first ? `<option value="">${esc(first)}</option>` : "")
    + entries.map(([k, v]) => `<option value="${esc(k)}">${esc(v)}</option>`).join("");
  if ([...sel.options].some((o) => o.value === atual)) sel.value = atual;
}

let filtersReady = false;
function buildFilters() {
  const m = M();
  fillSelect($("f-cat"), T("todas_cat"), Object.entries(m.cat));
  fillSelect($("f-jur"), T("todas_jur"), Object.entries(m.jur));
  fillSelect($("f-tema"), T("todos_temas"), Object.entries(m.tema));
  fillSelect($("f-grupo"), T("todos_grupos"), Object.entries(m.grupo));
  fillSelect($("f-periodo"), null, T("periodos"));
  fillSelect($("f-rel"), null, T("rels"));
  if (!filtersReady) {  // valores iniciais; ao trocar de idioma, as escolhas são mantidas
    $("f-periodo").value = "30";
    $("f-rel").value = "2";
    filtersReady = true;
  }
}

function readFilters() {
  return {
    q: fold($("f-q").value.trim()),
    cat: $("f-cat").value, jur: $("f-jur").value, tema: $("f-tema").value,
    grupo: $("f-grupo").value, periodo: $("f-periodo").value, rel: Number($("f-rel").value),
  };
}

function matches(it, f) {
  const ia = it.ia || {};
  if (rel(it) < f.rel) return false;
  if (f.cat && ia.categoria !== f.cat) return false;
  if (f.jur && ia.jurisdicao !== f.jur) return false;
  if (f.tema && !(ia.temas || []).includes(f.tema)) return false;
  if (f.grupo && it.grupo !== f.grupo) return false;
  if (f.periodo) {
    const limit = Date.now() - Number(f.periodo) * 86400000;
    if (new Date(dateOf(it)).getTime() < limit) return false;
  }
  if (f.q) {
    const en = it.en || {}, pt = it.pt || {};
    const hay = fold([it.titulo, pt.titulo, en.titulo, it.veiculo, it.trecho, ia.resumo, en.resumo,
      ia.por_que_importa, en.por_que_importa, (ia.entidades || []).join(" ")].join(" "));
    if (!f.q.split(/\s+/).every((w) => hay.includes(w))) return false;
  }
  return true;
}

function card(it) {
  const ia = it.ia || {};
  const m = M();
  const tx = texto(it);
  const tags = [];
  if (it.manual) tags.push(`<button class="tag pick" data-f="f-grupo" data-v="curadoria">${esc(T("curadoria"))}</button>`);
  else if (it.ia) tags.push(`<span class="tag rel" title="${esc(T("rel_titulo"))}">${esc(T("relevancia"))} ${ia.relevancia}</span>`);
  if (ia.categoria) tags.push(`<button class="tag" data-f="f-cat" data-v="${esc(ia.categoria)}">${esc(m.cat[ia.categoria] || ia.categoria)}</button>`);
  if (ia.jurisdicao) tags.push(`<button class="tag" data-f="f-jur" data-v="${esc(ia.jurisdicao)}">${esc(m.jur[ia.jurisdicao] || ia.jurisdicao)}</button>`);
  for (const t of ia.temas || []) tags.push(`<button class="tag" data-f="f-tema" data-v="${esc(t)}">${esc(m.tema[t] || t)}</button>`);
  if (!it.ia && it.grupo) tags.push(`<button class="tag" data-f="f-grupo" data-v="${esc(it.grupo)}">${esc(m.grupo[it.grupo] || it.grupo)}</button>`);
  const marca = tx.tituloTraduzido
    ? ` <span class="mt" title="${esc(tx.original)}">${esc(T("traducao_auto"))}</span>`
    : (tx.semTraducao ? ` <span class="mt">PT</span>` : "");
  return `<li class="item${it.manual ? " manual" : ""}">
    <h3><a href="${esc(it.url)}" target="_blank" rel="noopener">${esc(tx.titulo)}</a>${marca}</h3>
    <div class="src">${esc(it.veiculo)} · ${fmtDate(dateOf(it))}</div>
    ${tx.resumo ? `<p class="sum">${esc(tx.resumo)}</p>` : ""}
    ${tx.porQue ? `<p class="why"><b>${esc(T("por_que"))}</b> ${esc(tx.porQue)}</p>` : ""}
    <div class="tags">${tags.join("")}</div>
  </li>`;
}

function render() {
  const f = readFilters();
  const list = ITEMS.filter((it) => matches(it, f));
  $("count").textContent = `${list.length} ${list.length === 1 ? T("item") : T("itens")}`;
  $("items").innerHTML = list.length
    ? list.slice(0, shown).map(card).join("")
    : `<li class="empty">${esc(T("vazio"))}</li>`;
  $("more").hidden = list.length <= shown;
}

function renderDigests() {
  const byId = Object.fromEntries(ITEMS.map((it) => [it.id, it]));
  $("digests").innerHTML = DIGESTS.length ? DIGESTS.map((d) => {
    const its = d.ids.map((id) => byId[id]).filter(Boolean);
    const [y, m, day] = d.data.split("-");
    const panorama = LANG === "en" ? (d.panorama_en || d.panorama || "") : (d.panorama || "");
    return `<article class="digest">
      <h2>${esc(T("boletim_de"))} ${LANG === "en" ? `${m}/${day}/${y}` : `${day}/${m}/${y}`}</h2>
      ${panorama.split("\n").filter(Boolean).map((p) => `<p>${esc(p)}</p>`).join("")}
      <details><summary>${its.length} ${esc(T("itens"))} · <a href="boletins/${esc(d.data)}.md">${esc(T("versao_md"))}</a></summary>
        <ul>${its.map((it) => `<li><a href="${esc(it.url)}" target="_blank" rel="noopener">${esc(texto(it).titulo)}</a> · ${esc(it.veiculo)}</li>`).join("")}</ul>
      </details>
    </article>`;
  }).join("") : `<p class="empty">${esc(T("sem_boletins"))}</p>`;
}

function renderStatus() {
  const st = STATUS;
  $("status").textContent = st ? T("status")(fmtDate(st.atualizado_em, true), st.total, st.novos) : "";
  $("sources").innerHTML = (st?.fontes || []).map((s) => `<tr>
    <td>${esc(s.fonte)}</td>
    <td class="${s.status === "erro" ? "err" : ""}" title="${esc(s.detalhe || "")}">${s.status === "erro" ? esc(T("erro")) : "ok"}</td>
    <td>${s.coletados ?? "–"}</td><td>${s.mantidos ?? "–"}</td></tr>`).join("");
}

// ───────────────────────── idioma ─────────────────────────

function applyLang(lang, { save } = { save: false }) {
  LANG = lang === "en" ? "en" : "pt";
  if (save) storageSet("monitor-lang", LANG);
  document.documentElement.lang = T("html_lang");
  document.title = T("titulo");
  document.querySelectorAll("[data-i18n]").forEach((el) => { el.textContent = T(el.dataset.i18n); });
  document.querySelectorAll("[data-i18n-ph]").forEach((el) => { el.placeholder = T(el.dataset.i18nPh); });
  document.querySelectorAll("[data-lang]").forEach((el) => { el.hidden = el.dataset.lang !== LANG; });
  $("lang").textContent = T("botao_lang");
  $("mt-note").textContent = T("aviso_mt");
  $("mt-note").hidden = !T("aviso_mt");
  const url = new URL(location.href);
  if (LANG === "en") url.searchParams.set("lang", "en"); else url.searchParams.delete("lang");
  history.replaceState(null, "", url);
  buildFilters();
  renderStatus();
  renderDigests();
  render();
}

function initialLang() {
  const param = new URLSearchParams(location.search).get("lang");
  if (param) return param;
  const salvo = storageGet("monitor-lang");
  if (salvo) return salvo;
  return (navigator.language || "pt").toLowerCase().startsWith("pt") ? "pt" : "en";
}

// ───────────────────────── abas e carga ─────────────────────────

function setTab(name) {
  document.querySelectorAll(".tabs button").forEach((b) => b.setAttribute("aria-selected", String(b.dataset.tab === name)));
  for (const t of ["noticias", "boletins", "sobre"]) $(`tab-${t}`).hidden = t !== name;
  const url = new URL(location.href);
  url.hash = name;
  history.replaceState(null, "", url);
}

async function getJSON(path, fallback) {
  try {
    const r = await fetch(path, { cache: "no-cache" });
    return r.ok ? await r.json() : fallback;
  } catch { return fallback; }
}

async function init() {
  const formula = `=IMPORTDATA("${new URL("data/eca_digital.csv", location.href.split("?")[0].split("#")[0]).href}")`;
  document.querySelectorAll(".sheets-formula").forEach((el) => { el.textContent = formula; });

  const [items, digests, status] = await Promise.all([
    getJSON("data/itens.json", []), getJSON("data/boletins.json", []), getJSON("data/status.json", null),
  ]);
  ITEMS = items.sort((a, b) => dateOf(b).localeCompare(dateOf(a)));
  DIGESTS = digests;
  STATUS = status;

  // Sem IA: esconde a aba de boletins e os filtros que dependem da classificação.
  const hasIA = ITEMS.some((it) => it.ia && !it.manual);
  const hasClass = ITEMS.some((it) => it.ia);
  if (!DIGESTS.length) document.querySelector('[data-tab="boletins"]').hidden = true;
  if (!hasClass) for (const id of ["f-cat", "f-jur", "f-tema"]) $(id).hidden = true;
  if (!hasIA) $("f-rel").hidden = true;

  applyLang(initialLang());

  $("filters").addEventListener("input", () => { shown = PAGE; render(); });
  $("more").addEventListener("click", () => { shown += PAGE; render(); });
  $("lang").addEventListener("click", () => applyLang(LANG === "pt" ? "en" : "pt", { save: true }));
  $("items").addEventListener("click", (e) => {
    const t = e.target.closest("button.tag");
    if (!t) return;
    $(t.dataset.f).value = t.dataset.v;
    shown = PAGE; render();
  });
  document.querySelectorAll(".tabs button").forEach((b) => b.addEventListener("click", () => setTab(b.dataset.tab)));
  const initial = location.hash.slice(1);
  if (["noticias", "boletins", "sobre"].includes(initial)) setTab(initial);
}

init();
