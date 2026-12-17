"use strict";

// ───────────────────────── textos (PT / EN) ─────────────────────────

const L = {
  pt: {
    titulo: "Monitor ECA Digital",
    subtitulo: "Decisões, atos da ANPD, projetos de lei, estudos e notícias sobre a Lei nº 15.211/2025 e a proteção de crianças e adolescentes no ambiente digital.",
    v_monitor: "Monitor", v_relatorios: "Relatórios", v_sobre: "Sobre e dados",
    busca: "Buscar por palavra, órgão, empresa ou tribunal", mais_filtros: "Mais filtros", mostrar_mais: "Mostrar mais",
    periodos: [["7", "Últimos 7 dias"], ["30", "Últimos 30 dias"], ["90", "Últimos 90 dias"], ["365", "Últimos 12 meses"], ["", "Todo o período"]],
    todos_temas: "Todos os temas", todos_grupos: "Todos os tipos de fonte",
    rels: [["2", "Impacto 2 ou mais"], ["4", "Só impacto alto (4 e 5)"], ["0", "Tudo, inclusive fora do tema"]],
    item: "item", itens: "itens",
    vazio: (aba) => `Nada em “${aba}” neste período.`, ampliar: "Ver todo o período",
    impacto: "Impacto prático:", impacto_n: (n) => `Impacto ${n} de 5`, curadoria: "Curadoria da equipe",
    traducao_auto: "tradução automática",
    teaser: "Relatório da semana", teaser_ler: "Ler o relatório",
    relatorio: "Relatório semanal", baixar_pdf: "Baixar PDF", copiar: "Copiar para newsletter",
    markdown: "Markdown", copiado: "Relatório copiado. Cole no editor da newsletter.",
    copiado_texto: "Relatório copiado como texto (Markdown).", falha_copia: "Não deu para copiar. Use o botão Markdown.",
    outros_rel: "Também nesta semana",
    sem_relatorio: "O primeiro relatório sai na próxima varredura de sexta-feira.",
    sem_panorama: "Panorama indisponível nesta semana.",
    anteriores: "Relatórios anteriores",
    aviso_rel: "Resumos gerados por IA a partir de títulos e trechos das fontes, com revisão da equipe. Confira sempre a fonte original antes de citar.",
    col_fonte: "Fonte", col_situacao: "Situação", col_coletados: "Coletados", col_mantidos: "Mantidos", erro: "erro",
    status: (d, total) => `Última varredura em ${d}. ${total} itens na base.`,
    rodape: "Projeto de pesquisa do CEPI FGV Direito SP. Atualização semanal.",
    botao_lang: "English", aviso_mt: "",
    meses: ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"],
    mesesLongos: ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro", "novembro", "dezembro"],
    html_lang: "pt-BR",
  },
  en: {
    titulo: "ECA Digital Monitor",
    subtitulo: "Court decisions, ANPD guidance, bills, studies and news on Brazil's Digital Statute for Children and Adolescents (Law 15.211/2025) and child online safety.",
    v_monitor: "Monitor", v_relatorios: "Reports", v_sobre: "About & data",
    busca: "Search by keyword, agency, company or court", mais_filtros: "More filters", mostrar_mais: "Show more",
    periodos: [["7", "Last 7 days"], ["30", "Last 30 days"], ["90", "Last 90 days"], ["365", "Last 12 months"], ["", "All time"]],
    todos_temas: "All topics", todos_grupos: "All source types",
    rels: [["2", "Impact 2 or higher"], ["4", "High impact only (4 and 5)"], ["0", "Everything, including off-topic"]],
    item: "item", itens: "items",
    vazio: (aba) => `Nothing in “${aba}” for this period.`, ampliar: "See all time",
    impacto: "Practical impact:", impacto_n: (n) => `Impact ${n} of 5`, curadoria: "Team pick",
    traducao_auto: "machine translation",
    teaser: "This week's report", teaser_ler: "Read the report",
    relatorio: "Weekly report", baixar_pdf: "Download PDF", copiar: "Copy for newsletter",
    markdown: "Markdown", copiado: "Report copied. Paste it into your newsletter editor.",
    copiado_texto: "Report copied as text (Markdown).", falha_copia: "Couldn't copy. Use the Markdown button.",
    outros_rel: "Also this week",
    sem_relatorio: "The first report comes out with the next Friday scan.",
    sem_panorama: "No overview this week.",
    anteriores: "Earlier reports",
    aviso_rel: "AI-generated summaries based on source titles and excerpts, reviewed by the team, and machine-translated from Portuguese. Always check the original source before citing.",
    col_fonte: "Source", col_situacao: "Status", col_coletados: "Collected", col_mantidos: "Kept", erro: "error",
    status: (d, total) => `Latest scan on ${d}. ${total} items in the dataset.`,
    rodape: "A research project of CEPI, FGV Law School (São Paulo). Updated weekly.",
    botao_lang: "Português",
    aviso_mt: "Titles and summaries on this page are machine-translated from Portuguese and may contain inaccuracies.",
    meses: ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
    mesesLongos: ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"],
    html_lang: "en",
  },
};

// Abas do fichário: cada uma reúne um tipo de conteúdo.
const BR = (it) => jur(it) === "brasil";
const TABS = [
  { key: "destaques", cor: "destaques", test: (it) => it.manual || rel(it) >= 4,
    pt: ["Destaques", "O que tem impacto prático na aplicação do ECA Digital: decisões, atos da ANPD, sanções e passos concretos (impacto 4 e 5), além dos itens escolhidos pela equipe."],
    en: ["Highlights", "What has practical impact on how ECA Digital is applied: court decisions, ANPD acts, sanctions and concrete steps (impact 4 and 5), plus team picks."] },
  { key: "decisoes", cor: "decisoes", cat: "jurisprudencia",
    pt: ["Decisões judiciais", "Liminares, sentenças e acórdãos de tribunais brasileiros sobre o ECA Digital e a proteção de crianças online."],
    en: ["Court decisions", "Injunctions, rulings and appellate decisions by Brazilian courts on ECA Digital and child online safety."] },
  { key: "anpd", cor: "anpd", cat: "regulamentacao",
    pt: ["ANPD e regulamentação", "Guias, resoluções, notas técnicas, consultas públicas e decretos da ANPD e de outros órgãos."],
    en: ["ANPD and regulation", "Guidance, resolutions, technical notes, public consultations and decrees from the ANPD and other agencies."] },
  { key: "fiscalizacao", cor: "fiscalizacao", cat: "fiscalizacao",
    pt: ["Fiscalização", "Processos, monitoramentos, notificações e sanções de ANPD, Senacon, Procons e Ministério Público."],
    en: ["Enforcement", "Proceedings, monitoring, notices and sanctions by the ANPD, consumer authorities and prosecutors."] },
  { key: "legislativo", cor: "legislativo", cat: "legislacao",
    pt: ["Legislativo", "Projetos de lei, audiências e votações na Câmara e no Senado."],
    en: ["Legislation", "Bills, hearings and votes in the Chamber of Deputies and the Senate."] },
  { key: "plataformas", cor: "plataformas", cat: "implementacao",
    pt: ["Plataformas", "Como empresas e plataformas estão se adequando: verificação de idade, controles parentais, mudanças de produto."],
    en: ["Platforms", "How companies and platforms are complying: age assurance, parental controls, product changes."] },
  { key: "estudos", cor: "estudos", cat: "sociedade_civil_academia",
    pt: ["Estudos e materiais", "Pesquisas, notas técnicas, posicionamentos e materiais da sociedade civil e da academia."],
    en: ["Studies and resources", "Research, policy papers, statements and resources from civil society and academia."] },
  { key: "noticias", cor: "noticias", cat: "debate_publico",
    pt: ["Notícias e debate", "Reportagens gerais e artigos de opinião sobre o tema."],
    en: ["News and debate", "General coverage and opinion pieces."] },
  { key: "internacional", cor: "internacional", test: (it) => !BR(it),
    pt: ["Internacional", "Leis, decisões e regulação de outros países e organismos internacionais, para comparação."],
    en: ["International", "Laws, decisions and regulation from other countries and international bodies, for comparison."] },
  { key: "todos", cor: "todos", test: () => true,
    pt: ["Todos", "Todos os itens do monitor."], en: ["All", "Every item in the monitor."] },
];
const TAB_DE_CAT = Object.fromEntries(TABS.filter((t) => t.cat).map((t) => [t.cat, t]));
const TAB_INTER = TABS.find((t) => t.key === "internacional");

const TEMAS = {
  pt: {
    verificacao_idade: "Verificação de idade", supervisao_parental: "Supervisão parental",
    dados_pessoais_criancas: "Dados pessoais de crianças", publicidade_perfilamento: "Publicidade e perfilamento",
    jogos_loot_boxes: "Jogos e loot boxes", conteudo_nocivo_moderacao: "Conteúdo nocivo e moderação",
    exploracao_abuso_sexual: "Exploração e abuso sexual", design_viciante: "Design viciante",
    idade_minima_redes_sociais: "Idade mínima em redes sociais", lojas_aplicativos: "Lojas de aplicativos",
    inteligencia_artificial: "Inteligência artificial", educacao_escolas: "Educação e escolas",
    governanca_autoridade: "Governança e autoridade reguladora", outro: "Outro",
  },
  en: {
    verificacao_idade: "Age assurance", supervisao_parental: "Parental controls",
    dados_pessoais_criancas: "Children's personal data", publicidade_perfilamento: "Advertising and profiling",
    jogos_loot_boxes: "Games and loot boxes", conteudo_nocivo_moderacao: "Harmful content and moderation",
    exploracao_abuso_sexual: "Sexual exploitation and abuse", design_viciante: "Addictive design",
    idade_minima_redes_sociais: "Social media minimum age", lojas_aplicativos: "App stores",
    inteligencia_artificial: "Artificial intelligence", educacao_escolas: "Education and schools",
    governanca_autoridade: "Governance and regulator", outro: "Other",
  },
};
const GRUPOS = {
  pt: { curadoria: "Curadoria da equipe", oficial: "Fontes oficiais", nacional: "Imprensa nacional", sociedade_civil: "Sociedade civil e academia", internacional: "Fontes internacionais" },
  en: { curadoria: "Team picks", oficial: "Official sources", nacional: "Brazilian press", sociedade_civil: "Civil society and academia", internacional: "International sources" },
};
const JURIS = {
  pt: { brasil: "Brasil", uniao_europeia: "União Europeia", reino_unido: "Reino Unido", estados_unidos: "Estados Unidos", australia: "Austrália", america_latina: "América Latina", global_multilateral: "Global", outra: "Outro país" },
  en: { brasil: "Brazil", uniao_europeia: "European Union", reino_unido: "United Kingdom", estados_unidos: "United States", australia: "Australia", america_latina: "Latin America", global_multilateral: "Global", outra: "Other country" },
};

const PAGE = 30;
const $ = (id) => document.getElementById(id);
let ITEMS = [], REPORTS = [], STATUS = null, BY_ID = {};
let LANG = "pt", TAB = "destaques", shown = PAGE, filtersReady = false, HAS_IA = false;
const T = (k) => L[LANG][k];

// ───────────────────────── utilidades ─────────────────────────

function esc(s) {
  return String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}
function fold(s) { return String(s ?? "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase(); }
function dateOf(it) { return it.publicado_em || it.coletado_em || ""; }
function partes(iso) {
  return Object.fromEntries(new Intl.DateTimeFormat("en-US", { timeZone: "America/Sao_Paulo", day: "numeric", month: "numeric", year: "numeric" })
    .formatToParts(new Date(iso)).filter((x) => x.type !== "literal").map((x) => [x.type, Number(x.value)]));
}
function fmtDate(iso) {
  if (!iso) return "";
  const p = partes(iso), mes = T("meses")[p.month - 1];
  return LANG === "en" ? `${mes} ${p.day}, ${p.year}` : `${p.day} ${mes} ${p.year}`;
}
function periodo(ini, fim) {
  const a = partes(new Date(new Date(ini).getTime() + 1000).toISOString()), b = partes(fim), m = T("mesesLongos");
  if (LANG === "en") return a.month === b.month ? `${m[b.month - 1]} ${a.day}–${b.day}, ${b.year}` : `${m[a.month - 1]} ${a.day} – ${m[b.month - 1]} ${b.day}, ${b.year}`;
  return a.month === b.month ? `${a.day} a ${b.day} de ${m[b.month - 1]} de ${b.year}` : `${a.day} de ${m[a.month - 1]} a ${b.day} de ${m[b.month - 1]} de ${b.year}`;
}
function rel(it) { return it.ia ? it.ia.relevancia : (it.manual ? 5 : 3); }
function storageGet(k) { try { return localStorage.getItem(k); } catch { return null; } }
function storageSet(k, v) { try { localStorage.setItem(k, v); } catch { /* sem armazenamento */ } }
function toast(msg) {
  const el = $("toast"); el.textContent = msg; el.hidden = false;
  clearTimeout(toast.t); toast.t = setTimeout(() => { el.hidden = true; }, 3500);
}

// Categoria e jurisdição: da IA ou, sem classificação, deduzidas da fonte.
function cat(it) {
  if (it.ia?.categoria) return it.ia.categoria;
  const f = fold(it.fonte);
  if (f.includes("tribuna")) return "jurisprudencia";
  if (f.includes("camara") || f.includes("senado")) return "legislacao";
  if (f.includes("anpd")) return "regulamentacao";
  if (f.includes("mpf") || f.includes("ministerio") || f.includes("senacon")) return "fiscalizacao";
  if (f.includes("sociedade") || f.includes("academia")) return "sociedade_civil_academia";
  return "debate_publico";
}
function jur(it) {
  if (it.ia?.jurisdicao) return it.ia.jurisdicao;
  return it.grupo === "internacional" ? "outra" : "brasil";
}
function tabOf(it) { return BR(it) ? (TAB_DE_CAT[cat(it)] || TAB_DE_CAT.debate_publico) : TAB_INTER; }
function inTab(it, tab) { return tab.cat ? BR(it) && cat(it) === tab.cat : tab.test(it); }

// Textos do item no idioma da página.
function texto(it) {
  const ia = it.ia || {};
  if (LANG === "en") {
    const en = it.en || {}, nativo = it.idioma === "en";
    return { titulo: en.titulo || it.titulo, traduzido: !!en.titulo && !nativo, semTraducao: !en.titulo && !nativo,
      resumo: en.resumo || (nativo && !ia.resumo ? it.trecho : ""), impacto: en.por_que_importa || "", original: it.titulo };
  }
  const pt = it.pt || {};
  return { titulo: pt.titulo || it.titulo, traduzido: !!pt.titulo, semTraducao: false,
    resumo: ia.resumo || it.trecho, impacto: ia.por_que_importa || "", original: it.titulo };
}

// ───────────────────────── monitor ─────────────────────────

function fillSelect(sel, first, entries) {
  const atual = sel.value;
  sel.innerHTML = (first ? `<option value="">${esc(first)}</option>` : "")
    + entries.map(([k, v]) => `<option value="${esc(k)}">${esc(v)}</option>`).join("");
  if ([...sel.options].some((o) => o.value === atual)) sel.value = atual;
}

function buildFilters() {
  fillSelect($("f-periodo"), null, T("periodos"));
  fillSelect($("f-tema"), T("todos_temas"), Object.entries(TEMAS[LANG]));
  fillSelect($("f-grupo"), T("todos_grupos"), Object.entries(GRUPOS[LANG]));
  fillSelect($("f-rel"), null, T("rels"));
  if (!filtersReady) { $("f-periodo").value = "30"; $("f-rel").value = "2"; filtersReady = true; }
  $("f-rel").hidden = !HAS_IA;
  $("f-tema").hidden = !ITEMS.some((it) => it.ia?.temas?.length);
}

function readFilters() {
  return { q: fold($("f-q").value.trim()), periodo: $("f-periodo").value, tema: $("f-tema").value,
    grupo: $("f-grupo").value, rel: HAS_IA ? Number($("f-rel").value) : 0 };
}

function passes(it, f) {
  if (!it.manual && rel(it) < f.rel) return false;
  if (f.tema && !(it.ia?.temas || []).includes(f.tema)) return false;
  if (f.grupo && it.grupo !== f.grupo) return false;
  if (f.periodo && new Date(dateOf(it)).getTime() < Date.now() - Number(f.periodo) * 86400000) return false;
  if (f.q) {
    const ia = it.ia || {}, en = it.en || {}, pt = it.pt || {};
    const hay = fold([it.titulo, pt.titulo, en.titulo, it.veiculo, it.trecho, ia.resumo, en.resumo,
      ia.por_que_importa, en.por_que_importa, (ia.entidades || []).join(" ")].join(" "));
    if (!f.q.split(/\s+/).every((w) => hay.includes(w))) return false;
  }
  return true;
}

function impactDots(it) {
  if (!it.ia || it.manual) return "";
  const n = it.ia.relevancia, rot = esc(T("impacto_n")(n));
  return `<span class="impact" title="${rot}" role="img" aria-label="${rot}">${[1, 2, 3, 4, 5].map((i) => `<i class="${i <= n ? "on" : ""}"></i>`).join("")}</span>`;
}

function entry(it, { showKind = true } = {}) {
  const tab = tabOf(it), tx = texto(it), ia = it.ia || {};
  const kindLabel = tab === TAB_INTER ? (JURIS[LANG][jur(it)] || tab[LANG][0]) : tab[LANG][0];
  const marca = tx.traduzido ? `<span class="mt" title="${esc(tx.original)}">${esc(T("traducao_auto"))}</span>`
    : (tx.semTraducao ? `<span class="mt">PT</span>` : "");
  const temas = (ia.temas || []).filter((t) => t !== "outro")
    .map((t) => `<button class="tag" type="button" data-tema="${esc(t)}">${esc(TEMAS[LANG][t] || t)}</button>`).join("");
  const kind = [showKind ? `<b>${esc(kindLabel)}</b>` : "", impactDots(it),
    it.manual ? `<span class="pick">${esc(T("curadoria"))}</span>` : ""].join("");
  return `<li class="entry" style="--c: var(--c-${tab.cor})">
    ${kind ? `<div class="kind">${kind}</div>` : ""}
    <h3><a href="${esc(it.url)}" target="_blank" rel="noopener">${esc(tx.titulo)}</a>${marca}</h3>
    <div class="src">${esc(it.veiculo)}, ${esc(fmtDate(dateOf(it)))}</div>
    ${tx.resumo ? `<p class="sum">${esc(tx.resumo)}</p>` : ""}
    ${tx.impacto ? `<p class="why"><b>${esc(T("impacto"))}</b> ${esc(tx.impacto)}</p>` : ""}
    ${temas ? `<div class="tags">${temas}</div>` : ""}
  </li>`;
}

function renderTabs(f) {
  $("tabs").innerHTML = TABS.map((t) => {
    const n = ITEMS.filter((it) => inTab(it, t) && passes(it, f)).length;
    const sel = t.key === TAB;
    return `<button class="tab${n ? "" : " zero"}" role="tab" type="button" id="tab-${t.key}" data-tab="${t.key}"
      aria-selected="${sel}" tabindex="${sel ? 0 : -1}" aria-controls="sheet" style="--c: var(--c-${t.cor})">
      <span class="n">${n}</span><span>${esc(t[LANG][0])}</span></button>`;
  }).join("");
}

function render() {
  const f = readFilters();
  const tab = TABS.find((t) => t.key === TAB);
  renderTabs(f);
  $("sheet").style.setProperty("--active", `var(--c-${tab.cor})`);
  $("sheet").setAttribute("aria-labelledby", `tab-${tab.key}`);
  $("sheet-intro").textContent = tab[LANG][1];
  const list = ITEMS.filter((it) => inTab(it, tab) && passes(it, f));
  $("count").textContent = `${list.length} ${list.length === 1 ? T("item") : T("itens")}`;
  const showKind = !tab.cat;
  $("items").innerHTML = list.length
    ? list.slice(0, shown).map((it) => entry(it, { showKind })).join("")
    : `<li class="empty">${esc(T("vazio")(tab[LANG][0]))}${f.periodo ? ` <button type="button" id="widen">${esc(T("ampliar"))}</button>` : ""}</li>`;
  $("more").hidden = list.length <= shown;
}

function setTab(key, { focus } = {}) {
  TAB = TABS.some((t) => t.key === key) ? key : "destaques";
  shown = PAGE;
  history.replaceState(null, "", `${location.pathname}${location.search}#monitor/${TAB}`);
  render();
  if (focus) $(`tab-${TAB}`)?.focus();
}

function renderTeaser() {
  const r = REPORTS[0], el = $("teaser");
  el.hidden = !r;
  if (!r) return;
  el.href = `#relatorios/${r.data}`;
  el.innerHTML = `<strong>${esc(T("teaser"))}</strong><span>${esc(periodo(r.inicio, r.fim))}</span><em>${esc(T("teaser_ler"))}</em>`;
}

// ───────────────────────── relatórios ─────────────────────────

const ORDEM = ["jurisprudencia", "regulamentacao", "fiscalizacao", "legislacao", "implementacao", "sociedade_civil_academia", "debate_publico"];

function renderReport(data) {
  const r = REPORTS.find((x) => x.data === data) || REPORTS[0];
  if (!r) {
    $("report").innerHTML = `<div class="report"><p class="empty">${esc(T("sem_relatorio"))}</p></div>`;
    $("archive").innerHTML = ""; $("archive-title").hidden = true;
    return;
  }
  const arq = `relatorios/${r.data}-${LANG}`;
  const panorama = (LANG === "en" ? (r.panorama_en || "") : (r.panorama || "")).split("\n").filter((p) => p.trim());
  const destaques = (r.destaques || []).map((id) => BY_ID[id]).filter(Boolean);
  const secoes = ORDEM.map((c) => [TAB_DE_CAT[c], destaques.filter((it) => cat(it) === c)]).filter(([, l]) => l.length);
  const inter = (r.internacional || []).map((id) => BY_ID[id]).filter(Boolean);
  if (inter.length) secoes.push([TAB_INTER, inter]);
  const outros = (r.outros || []).map((id) => BY_ID[id]).filter(Boolean);

  $("report").innerHTML = `<article class="report">
    <div class="report-head">
      <div><h2>${esc(T("relatorio"))}</h2><p class="period">${esc(periodo(r.inicio, r.fim))}</p></div>
      <div class="actions">
        <a class="btn primary" href="${arq}.pdf" download>${esc(T("baixar_pdf"))}</a>
        <button class="btn" type="button" id="copy" data-arq="${arq}">${esc(T("copiar"))}</button>
        <a class="btn" href="${arq}.md" download>${esc(T("markdown"))}</a>
      </div>
    </div>
    <div class="overview">${panorama.length ? panorama.map((p) => `<p>${esc(p)}</p>`).join("") : `<p class="caveat">${esc(T("sem_panorama"))}</p>`}</div>
    ${secoes.map(([tab, lista]) => `<section class="report-section" style="--c: var(--c-${tab.cor})">
      <h3>${esc(tab[LANG][0])}</h3><ol class="entries">${lista.map((it) => entry(it, { showKind: tab === TAB_INTER })).join("")}</ol></section>`).join("")}
    ${outros.length ? `<section class="report-section" style="--c: var(--c-todos)"><h3>${esc(T("outros_rel"))}</h3>
      <ul class="also">${outros.map((it) => `<li><a href="${esc(it.url)}" target="_blank" rel="noopener">${esc(texto(it).titulo)}</a> <span class="src">(${esc(it.veiculo)})</span></li>`).join("")}</ul></section>` : ""}
    <p class="caveat report-caveat">${esc(T("aviso_rel"))}</p>
  </article>`;

  const anteriores = REPORTS.filter((x) => x.data !== r.data);
  $("archive-title").hidden = !anteriores.length;
  $("archive").innerHTML = anteriores.map((x) => `<li>
    <a class="open" href="#relatorios/${x.data}">${esc(periodo(x.inicio, x.fim))}</a>
    <span>${(x.destaques || []).length} ${esc(T("itens"))}</span>
    <a href="relatorios/${x.data}-${LANG}.pdf" download>PDF</a></li>`).join("");
}

async function copyReport(arq) {
  try {
    const [htmlTxt, md] = await Promise.all([fetch(`${arq}.html`).then((r) => r.text()), fetch(`${arq}.md`).then((r) => r.text())]);
    if (window.ClipboardItem && navigator.clipboard?.write) {
      await navigator.clipboard.write([new ClipboardItem({
        "text/html": new Blob([htmlTxt], { type: "text/html" }),
        "text/plain": new Blob([md], { type: "text/plain" }),
      })]);
      toast(T("copiado"));
    } else {
      await navigator.clipboard.writeText(md);
      toast(T("copiado_texto"));
    }
  } catch { toast(T("falha_copia")); }
}

// ───────────────────────── sobre ─────────────────────────

function renderStatus() {
  const st = STATUS;
  $("status").textContent = st ? T("status")(fmtDate(st.atualizado_em), st.total) : "";
  $("sources").innerHTML = (st?.fontes || []).map((s) => `<tr>
    <td>${esc(s.fonte)}</td>
    <td class="${s.status === "erro" ? "err" : ""}" title="${esc(s.detalhe || "")}">${s.status === "erro" ? esc(T("erro")) : "ok"}</td>
    <td>${s.coletados ?? "–"}</td><td>${s.mantidos ?? "–"}</td></tr>`).join("");
}

// ───────────────────────── navegação e idioma ─────────────────────────

function route() {
  const [view, sub] = location.hash.slice(1).split("/");
  const v = ["monitor", "relatorios", "sobre"].includes(view) ? view : "monitor";
  for (const name of ["monitor", "relatorios", "sobre"]) $(`view-${name}`).hidden = name !== v;
  document.querySelectorAll(".views a").forEach((a) => {
    if (a.dataset.view === v) a.setAttribute("aria-current", "page"); else a.removeAttribute("aria-current");
  });
  if (v === "monitor") {
    if (sub && TABS.some((t) => t.key === sub) && sub !== TAB) { TAB = sub; shown = PAGE; }
    render();
  } else if (v === "relatorios") {
    renderReport(sub);
  }
}

function applyLang(lang, { save } = {}) {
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
  renderTeaser();
  renderStatus();
  route();
}

function initialLang() {
  const param = new URLSearchParams(location.search).get("lang");
  if (param) return param;
  return storageGet("monitor-lang") || ((navigator.language || "pt").toLowerCase().startsWith("pt") ? "pt" : "en");
}

async function getJSON(path, fallback) {
  try { const r = await fetch(path, { cache: "no-cache" }); return r.ok ? await r.json() : fallback; } catch { return fallback; }
}

async function init() {
  const formula = `=IMPORTDATA("${new URL("data/eca_digital.csv", location.href.split(/[?#]/)[0]).href}")`;
  document.querySelectorAll(".sheets-formula").forEach((el) => { el.textContent = formula; });

  const [items, reports, status] = await Promise.all([
    getJSON("data/itens.json", []), getJSON("data/relatorios.json", []), getJSON("data/status.json", null),
  ]);
  ITEMS = items.sort((a, b) => dateOf(b).localeCompare(dateOf(a)));
  BY_ID = Object.fromEntries(ITEMS.map((it) => [it.id, it]));
  REPORTS = reports.sort((a, b) => b.data.localeCompare(a.data));
  STATUS = status;
  HAS_IA = ITEMS.some((it) => it.ia && !it.manual);
  if (!HAS_IA) TAB = "todos";  // sem IA não há destaques automáticos; começa por todos os itens

  applyLang(initialLang());

  $("filters").addEventListener("input", () => { shown = PAGE; render(); });
  $("more").addEventListener("click", () => { shown += PAGE; render(); });
  $("lang").addEventListener("click", () => applyLang(LANG === "pt" ? "en" : "pt", { save: true }));
  $("tabs").addEventListener("click", (e) => { const b = e.target.closest(".tab"); if (b) setTab(b.dataset.tab); });
  $("tabs").addEventListener("keydown", (e) => {
    if (!["ArrowRight", "ArrowLeft"].includes(e.key)) return;
    e.preventDefault();
    const i = TABS.findIndex((t) => t.key === TAB) + (e.key === "ArrowRight" ? 1 : -1);
    setTab(TABS[(i + TABS.length) % TABS.length].key, { focus: true });
  });
  document.addEventListener("click", (e) => {
    const tema = e.target.closest("button.tag[data-tema]");
    if (tema) {
      $("f-tema").value = tema.dataset.tema;
      document.querySelector(".more-filters").open = true;
      if ($("view-monitor").hidden) location.hash = `monitor/${TAB}`; else { shown = PAGE; render(); }
    }
    if (e.target.id === "widen") { $("f-periodo").value = ""; shown = PAGE; render(); }
    if (e.target.id === "copy") copyReport(e.target.dataset.arq);
  });
  window.addEventListener("hashchange", route);
}

init();
