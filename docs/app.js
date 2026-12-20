"use strict";

// ───────────────────────── textos (PT / EN) ─────────────────────────

const L = {
  pt: {
    titulo: "Monitor ECA Digital",
    subtitulo: "Decisões, atos da ANPD, projetos de lei, estudos e notícias sobre a Lei nº 15.211/2025 e a proteção de crianças e adolescentes no ambiente digital.",
    v_monitor: "Monitor", v_painel: "Painel", v_sobre: "Sobre e dados", v_biblioteca: "Biblioteca", v_contato: "Contato",
    fb_msg: "Mensagem", fb_nome: "Nome (opcional)", fb_email: "E-mail para resposta (opcional)", fb_enviar: "Enviar",
    fb_privacidade: "Sua mensagem vai só para a responsável pelo Monitor e não é publicada. Quer mandar um arquivo? Cole um link (Drive, Dropbox…) na mensagem ou escreva para monitorecadigital@gmail.com.",
    fb_vazio: "Escreva sua mensagem antes de enviar.", fb_enviando: "Enviando…", fb_ok: "Obrigada! Sua mensagem foi enviada.",
    fb_erro: "Não foi possível enviar agora. Tente de novo ou escreva para monitorecadigital@gmail.com.",
    painel_titulo: "Painel",
    painel_intro: "Um retrato do que a varredura encontrou: que tipo de material aparece mais e quais temas dominam o debate. Clique numa barra para ver os itens.",
    painel_tipos: "Tipos de material", painel_tipos_sub: "Quantos itens de cada tipo, no período escolhido.",
    painel_temas: "Temas que mais aparecem", painel_temas_sub: "Os 10 temas mais frequentes. Um item pode tratar de mais de um tema.",
    painel_nota: "Tipos e temas são atribuídos pela IA que lê cada item e conferidos na revisão semanal.",
    kpi_itens: "itens no período", kpi_alta: "de relevância alta", kpi_brasil: "do Brasil", kpi_inter: "de outros países",
    painel_vazio: "Nenhum item neste período.", ver_itens: "ver os itens",
    bib_titulo: "Biblioteca",
    bib_intro: "Levantamento bibliográfico sobre o ECA Digital e a proteção de crianças e adolescentes no ambiente digital: normas, documentos institucionais, pesquisa acadêmica e materiais de referência, do mais recente ao mais antigo.",
    bib_busca: "Buscar título, autoria ou resumo", bib_json: "Baixar a lista (JSON)",
    bib_todas: "Todas", bib_todos_tipos: "Todos os tipos", bib_todos_anos: "Todos os anos", bib_sem_ano: "s/d",
    bib_obra: "obra", bib_obras: "obras", bib_resumo: "Resumo", bib_sem_link: "sem link disponível",
    bib_meta: (n, d) => `${n} obras. Lista atualizada em ${d}.`, bib_vazio: "Nenhuma obra encontrada com esses filtros.",
    busca: "Buscar no monitor", mais_filtros: "Mais filtros", mostrar_mais: "Mostrar mais",
    periodos: [["", "Todo o período"], ["7", "Últimos 7 dias"], ["30", "Últimos 30 dias"], ["90", "Últimos 90 dias"], ["365", "Últimos 12 meses"]],
    ordens: [["desc", "Mais recentes primeiro"], ["asc", "Mais antigos primeiro"]], limpar: "↺ Limpar filtros",
    todos_temas: "Todos os temas", todos_grupos: "Todos os tipos de fonte",
    normas_rot: "Normas relacionadas", leg_normas: "LGPD, PL da IA e outras normas, quando tratam de crianças e adolescentes no ambiente digital.",
    escopos: [["", "ECA Digital e normas relacionadas"], ["eca", "Só ECA Digital"], ["rel", "Só normas relacionadas"]],
    rels: [["2", "Relevância alta, média e baixa"], ["3", "Relevância alta e média"], ["4", "Só relevância alta"]],
    item: "item", itens: "itens",
    vazio: (aba) => `Nada em “${aba}” neste período.`, ampliar: "Ver todo o período",
    impacto: "Contexto:", niveis: { alta: "relevância alta", media: "relevância média", baixa: "relevância baixa" }, rel_min: "Relevância mínima", curadoria: "Curadoria",
    traducao_auto: "tradução automática", assinatura: "Requer assinatura",
    col_fonte: "Fonte", col_situacao: "Situação", col_coletados: "Coletados", col_mantidos: "Mantidos", erro: "erro",
    status: (d, total) => `Última varredura em ${d}. ${total} itens na base, somando todos os períodos.`,
    atualizado: (d, h) => `Atualizado em ${d}, às ${h} (horário de Brasília)`,
    como_ler: "Legenda", curadoria_rot: "Curadoria", assinatura_rot: "Requer assinatura",
    leg_impacto: "A relevância mede o impacto prático na aplicação do ECA Digital.",
    leg_niveis: { alta: "decisões, atos da ANPD, sanções e passos concretos", media: "informações úteis e exemplos estrangeiros", baixa: "menções e contexto" },
    leg_curadoria: "material adicionado manualmente, fora da busca automática.", sem_data: (d) => `data não informada (coletado em ${d})`, dica_curadoria: "Material adicionado manualmente", leg_assinatura: "a matéria está em um veículo pago.",
    baixar_csv: "Baixar planilha (CSV)", assinar_rss: "Assinar o feed RSS", titulo_fontes: "Situação das fontes na última varredura",
    rodape: "Monitor ECA Digital, por Luiza Rehder. Atualização diária.", topo: "Voltar ao topo", tema_escuro: "Ativar modo escuro", tema_claro: "Ativar modo claro",
    botao_lang: "English", aviso_mt: "",
    meses: ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"],
    html_lang: "pt-BR",
  },
  en: {
    titulo: "ECA Digital Monitor",
    subtitulo: "Court decisions, ANPD guidance, bills, studies and news on Brazil's Digital Statute for Children and Adolescents (Law 15.211/2025) and child online safety.",
    v_monitor: "Monitor", v_painel: "Dashboard", v_sobre: "About & data", v_biblioteca: "Library", v_contato: "Contact",
    fb_msg: "Message", fb_nome: "Name (optional)", fb_email: "Email for a reply (optional)", fb_enviar: "Send",
    fb_privacidade: "Your message goes only to the person who runs the Monitor and is not published. Want to send a file? Paste a link (Drive, Dropbox…) in your message or write to monitorecadigital@gmail.com.",
    fb_vazio: "Please write a message before sending.", fb_enviando: "Sending…", fb_ok: "Thank you! Your message was sent.",
    fb_erro: "Could not send right now. Please try again or write to monitorecadigital@gmail.com.",
    painel_titulo: "Dashboard",
    painel_intro: "A snapshot of what the scan has found: which kinds of material appear most and which topics dominate the debate. Click a bar to see the items.",
    painel_tipos: "Types of material", painel_tipos_sub: "How many items of each type, in the selected period.",
    painel_temas: "Most frequent topics", painel_temas_sub: "The 10 most frequent topics. An item can cover more than one topic.",
    painel_nota: "Types and topics are assigned by the AI that reads each item and checked in the weekly review.",
    kpi_itens: "items in the period", kpi_alta: "high relevance", kpi_brasil: "from Brazil", kpi_inter: "from other countries",
    painel_vazio: "No items in this period.", ver_itens: "see the items",
    bib_titulo: "Library",
    bib_intro: "A bibliography on ECA Digital and the protection of children and adolescents online: legislation, institutional documents, academic research and reference materials, newest first. Titles and summaries are shown in their original language.",
    bib_busca: "Search title, author or summary", bib_json: "Download the list (JSON)",
    bib_todas: "All", bib_todos_tipos: "All types", bib_todos_anos: "All years", bib_sem_ano: "n.d.",
    bib_obra: "work", bib_obras: "works", bib_resumo: "Summary (in Portuguese)", bib_sem_link: "no link available",
    bib_meta: (n, d) => `${n} works. List updated ${d}.`, bib_vazio: "No works match these filters.",
    busca: "Search the monitor", mais_filtros: "More filters", mostrar_mais: "Show more",
    periodos: [["", "All time"], ["7", "Last 7 days"], ["30", "Last 30 days"], ["90", "Last 90 days"], ["365", "Last 12 months"]],
    ordens: [["desc", "Newest first"], ["asc", "Oldest first"]], limpar: "↺ Reset filters",
    todos_temas: "All topics", todos_grupos: "All source types",
    normas_rot: "Related laws", leg_normas: "Data protection (LGPD), the AI bill and other laws, when they concern children and adolescents online.",
    escopos: [["", "ECA Digital and related laws"], ["eca", "ECA Digital only"], ["rel", "Related laws only"]],
    rels: [["2", "High, medium and low relevance"], ["3", "High and medium relevance"], ["4", "High relevance only"]],
    item: "item", itens: "items",
    vazio: (aba) => `Nothing in “${aba}” for this period.`, ampliar: "See all time",
    impacto: "Context:", niveis: { alta: "high relevance", media: "medium relevance", baixa: "low relevance" }, rel_min: "Minimum relevance", curadoria: "Curated",
    traducao_auto: "machine translation", assinatura: "Subscription required",
    col_fonte: "Source", col_situacao: "Status", col_coletados: "Collected", col_mantidos: "Kept", erro: "error",
    status: (d, total) => `Latest scan on ${d}. ${total} items in the dataset, across all periods.`,
    atualizado: (d, h) => `Updated ${d}, ${h} (Brasília time)`,
    como_ler: "Legend", curadoria_rot: "Curated", assinatura_rot: "Subscription required",
    leg_impacto: "Relevance measures practical impact on how ECA Digital is applied.",
    leg_niveis: { alta: "court decisions, ANPD acts, sanctions and concrete steps", media: "useful information and foreign examples", baixa: "mentions and background" },
    leg_curadoria: "material added manually, outside the automated search.", sem_data: (d) => `date not given (collected ${d})`, dica_curadoria: "Material added manually", leg_assinatura: "the article is on a paid outlet.",
    baixar_csv: "Download spreadsheet (CSV)", assinar_rss: "Subscribe to the RSS feed", titulo_fontes: "Source status in the latest scan",
    rodape: "ECA Digital Monitor, by Luiza Rehder. Updated daily.", topo: "Back to top", tema_escuro: "Switch to dark mode", tema_claro: "Switch to light mode",
    botao_lang: "Português",
    aviso_mt: "Titles and summaries on this page are machine-translated from Portuguese and may contain inaccuracies.",
    meses: ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"],
    html_lang: "en",
  },
};

// Abas do fichário: cada uma reúne um tipo de conteúdo.
const BR = (it) => jur(it) === "brasil";
const TABS = [
  { key: "destaques", cor: "destaques", test: (it) => it.manual || rel(it) >= 4,
    pt: ["Destaques", "Destaques", "O que tem impacto prático na aplicação do ECA Digital: decisões, atos da ANPD, sanções e passos concretos (relevância alta), além dos itens da curadoria."],
    en: ["Highlights", "Highlights", "What has practical impact on how ECA Digital is applied: court decisions, ANPD acts, sanctions and concrete steps (high relevance), plus curated items."] },
  { key: "decisoes", cor: "decisoes", cat: "jurisprudencia",
    pt: ["Decisões", "Decisões judiciais", "Liminares, sentenças e acórdãos sobre o ECA Digital e a proteção de crianças online, só de canais oficiais (STF, STJ, CNJ, tribunais, ANPD, Ministério Público) e da curadoria. A cobertura da imprensa sobre decisões fica em Notícias."],
    en: ["Courts", "Court decisions", "Injunctions, rulings and appellate decisions on ECA Digital and child online safety, from official channels only (STF, STJ, CNJ, courts, ANPD, prosecutors) and curated items. Press coverage of rulings is under News."] },
  { key: "anpd", cor: "anpd", cat: "regulamentacao",
    pt: ["ANPD", "ANPD e regulamentação", "Guias, resoluções, notas técnicas, consultas públicas e decretos da ANPD e de outros órgãos."],
    en: ["ANPD", "ANPD and regulation", "Guidance, resolutions, technical notes, public consultations and decrees from the ANPD and other agencies."] },
  { key: "fiscalizacao", cor: "fiscalizacao", cat: "fiscalizacao",
    pt: ["Fiscalização", "Fiscalização e sanções", "Processos, monitoramentos, notificações e sanções de ANPD, Senacon, Procons e Ministério Público."],
    en: ["Enforcement", "Enforcement and sanctions", "Proceedings, monitoring, notices and sanctions by the ANPD, consumer authorities and prosecutors."] },
  { key: "legislativo", cor: "legislativo", cat: "legislacao",
    pt: ["Legislativo", "Legislativo", "Projetos de lei, audiências e votações na Câmara e no Senado."],
    en: ["Legislation", "Legislation", "Bills, hearings and votes in the Chamber of Deputies and the Senate."] },
  { key: "plataformas", cor: "plataformas", cat: "implementacao",
    pt: ["Plataformas", "Plataformas", "Como empresas e plataformas estão se adequando: verificação de idade, controles parentais, mudanças de produto."],
    en: ["Platforms", "Platforms", "How companies and platforms are complying: age assurance, parental controls, product changes."] },
  { key: "estudos", cor: "estudos", cat: "sociedade_civil_academia",
    pt: ["Estudos", "Estudos e materiais", "Pesquisas, notas técnicas, posicionamentos e materiais da sociedade civil e da academia."],
    en: ["Studies", "Studies and resources", "Research, policy papers, statements and resources from civil society and academia."] },
  { key: "noticias", cor: "noticias", cat: "debate_publico",
    pt: ["Notícias", "Notícias e debate", "Reportagens gerais e artigos de opinião sobre o tema."],
    en: ["News", "News and debate", "General coverage and opinion pieces."] },
  { key: "internacional", cor: "internacional", test: (it) => !BR(it),
    pt: ["Internacional", "Internacional", "Leis, decisões e regulação de outros países e organismos internacionais, para comparação."],
    en: ["International", "International", "Laws, decisions and regulation from other countries and international bodies, for comparison."] },
  { key: "todos", cor: "todos", test: () => true,
    pt: ["Todos", "Todos os itens", "Todos os itens do monitor."], en: ["All", "All items", "Every item in the monitor."] },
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
// Normas relacionadas ao ECA Digital: só entram quando tocam crianças e adolescentes no ambiente digital.
const NORMAS = {
  pt: { lgpd: "LGPD", pl_ia: "PL da IA", classificacao_indicativa: "Classificação indicativa",
    regulacao_plataformas: "Regulação de plataformas", celulares_escolas: "Celulares nas escolas",
    apostas_jogos: "Apostas e loot boxes", publicidade_infantil: "Publicidade infantil" },
  en: { lgpd: "LGPD (data protection)", pl_ia: "AI bill", classificacao_indicativa: "Age ratings",
    regulacao_plataformas: "Platform regulation", celulares_escolas: "Phones in schools",
    apostas_jogos: "Gambling and loot boxes", publicidade_infantil: "Advertising to children" },
};
const normaDe = (it) => (it.ia?.norma && it.ia.norma !== "eca_digital" && !it.manual) ? it.ia.norma : "";
const GRUPOS = {
  pt: { curadoria: "Curadoria", oficial: "Fontes oficiais", nacional: "Imprensa nacional", sociedade_civil: "Sociedade civil e academia", internacional: "Fontes internacionais" },
  en: { curadoria: "Curated items", oficial: "Official sources", nacional: "Brazilian press", sociedade_civil: "Civil society and academia", internacional: "International sources" },
};
const JURIS = {
  pt: { brasil: "Brasil", uniao_europeia: "União Europeia", reino_unido: "Reino Unido", estados_unidos: "Estados Unidos", australia: "Austrália", america_latina: "América Latina", global_multilateral: "Global", outra: "Internacional" },
  en: { brasil: "Brazil", uniao_europeia: "European Union", reino_unido: "United Kingdom", estados_unidos: "United States", australia: "Australia", america_latina: "Latin America", global_multilateral: "Global", outra: "International" },
};

const PAGE = 30;
const $ = (id) => document.getElementById(id);
let ITEMS = [], STATUS = null, BY_ID = {};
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
// Datas: DD/MM/AAAA em português e "December 17, 2026" em inglês (padrão do Monitor, em todo lugar).
function fmtDate(iso) {
  if (!iso) return "";
  const p = partes(iso), dd = (n) => String(n).padStart(2, "0");
  return LANG === "en" ? `${T("meses")[p.month - 1]} ${p.day}, ${p.year}` : `${dd(p.day)}/${dd(p.month)}/${p.year}`;
}
const fmtDateNum = fmtDate;
function fmtTime(iso) {
  const o = { timeZone: "America/Sao_Paulo", hour: "numeric", minute: "2-digit" };
  if (LANG === "en") return new Intl.DateTimeFormat("en-US", o).format(new Date(iso));
  const p = Object.fromEntries(new Intl.DateTimeFormat("pt-BR", { ...o, hour: "2-digit", hourCycle: "h23" })
    .formatToParts(new Date(iso)).map((x) => [x.type, x.value]));
  return `${p.hour}h${p.minute}`;
}
function rel(it) { return it.ia ? it.ia.relevancia : (it.manual ? 5 : 3); }
function storageGet(k) { try { return localStorage.getItem(k); } catch { return null; } }
function storageSet(k, v) { try { localStorage.setItem(k, v); } catch { /* sem armazenamento */ } }

// Categoria e jurisdição: da IA ou, sem classificação, deduzidas da fonte.
// "Decisões" só aceita canais oficiais (tribunais, órgãos) e a curadoria; cobertura da imprensa sobre
// decisões vai para "Notícias".
// Itens gravados antes da marca `oficial` (feita na publicação) são avaliados aqui pelo domínio ou pelo nome.
const DOM_OFICIAL = /(^|\.)(gov\.br|leg\.br|jus\.br|mp\.br|def\.br)$/;
const NOME_OFICIAL = /^(supremo tribunal|superior tribunal|stf\b|stj\b|tribunal|conselho nacional de justica|cnj\b|anpd\b|agencia nacional de protecao de dados|ministerio publico|defensoria|senado|agencia senado|camara dos deputados|agencia camara|portal da camara|governo federal|gov\.br|www\.gov\.br)/;
function oficial(it) {
  if (typeof it.oficial === "boolean") return it.oficial;
  let dom = it.dominio || "";
  if (!dom && it.url && !it.url.includes("news.google.com")) { try { dom = new URL(it.url).hostname; } catch { /* url inválida */ } }
  return DOM_OFICIAL.test(dom) || NOME_OFICIAL.test(fold(it.veiculo));
}
function cat(it) {
  const c = catBase(it);
  return c === "jurisprudencia" && !(it.manual || oficial(it)) ? "debate_publico" : c;
}
function catBase(it) {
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
  fillSelect($("f-ordem"), null, T("ordens"));
  fillSelect($("p-periodo"), null, T("periodos"));
  fillSelect($("b-ordem"), null, T("ordens"));
  fillSelect($("f-tema"), T("todos_temas"), Object.entries(TEMAS[LANG]));
  fillSelect($("f-grupo"), T("todos_grupos"), Object.entries(GRUPOS[LANG]));
  fillSelect($("f-rel"), null, T("rels"));
  fillSelect($("f-escopo"), null, T("escopos"));
  if (!filtersReady) { $("f-periodo").value = ""; $("f-rel").value = "2"; filtersReady = true; }
  $("f-rel").hidden = !HAS_IA;
  $("f-tema").hidden = !ITEMS.some((it) => it.ia?.temas?.length);
}

function readFilters() {
  return { q: fold($("f-q").value.trim()), periodo: $("f-periodo").value, tema: $("f-tema").value,
    grupo: $("f-grupo").value, rel: HAS_IA ? Number($("f-rel").value) : 0, escopo: $("f-escopo").value };
}

function passes(it, f) {
  if (!it.manual && rel(it) < f.rel) return false;
  if (f.tema && !(it.ia?.temas || []).includes(f.tema)) return false;
  if (f.grupo && it.grupo !== f.grupo) return false;
  if (f.escopo === "eca" && normaDe(it)) return false;
  if (f.escopo === "rel" && !normaDe(it)) return false;
  // Itens da curadoria contam também pela data em que entraram no monitor: um documento antigo incluído hoje
  // (ex.: nota técnica de agosto) aparece no filtro "Últimos 30 dias".
  const quando = Math.max(new Date(dateOf(it)).getTime() || 0, it.manual ? new Date(it.coletado_em || 0).getTime() || 0 : 0);
  if (f.periodo && quando < Date.now() - Number(f.periodo) * 86400000) return false;
  if (f.q) {
    const ia = it.ia || {}, en = it.en || {}, pt = it.pt || {};
    const hay = fold([it.titulo, pt.titulo, en.titulo, it.veiculo, it.trecho, ia.resumo, en.resumo,
      ia.por_que_importa, en.por_que_importa, (ia.entidades || []).join(" ")].join(" "));
    if (!f.q.split(/\s+/).every((w) => hay.includes(w))) return false;
  }
  return true;
}

// Relevância em três níveis: baixa (0 a 2), média (3), alta (4 e 5).
function nivel(n) { return n >= 4 ? "alta" : n === 3 ? "media" : "baixa"; }
function relevBadge(nv) {
  const barras = { alta: 3, media: 2, baixa: 1 }[nv];
  return `<span class="relev ${nv}"><span class="bars" aria-hidden="true">${[1, 2, 3].map((i) => `<i class="${i <= barras ? "on" : ""}"></i>`).join("")}</span>${esc(T("niveis")[nv])}</span>`;
}
function impactDots(it) {
  if (!it.ia || it.manual) return "";
  return relevBadge(nivel(it.ia.relevancia));
}

function entry(it, { showKind = true } = {}) {
  const tab = tabOf(it), tx = texto(it), ia = it.ia || {};
  const kindLabel = tab === TAB_INTER ? (JURIS[LANG][jur(it)] || tab[LANG][1]) : tab[LANG][1];
  const marca = tx.traduzido ? `<span class="mt" title="${esc(tx.original)}">${esc(T("traducao_auto"))}</span>`
    : (tx.semTraducao ? `<span class="mt">PT</span>` : "");
  const temas = (ia.temas || []).filter((t) => t !== "outro")
    .map((t) => `<button class="tag" type="button" data-tema="${esc(t)}">${esc(TEMAS[LANG][t] || t)}</button>`).join("");
  const kind = [showKind ? `<b>${esc(kindLabel)}</b>` : "", impactDots(it),
    it.manual && !it.historico ? `<span class="pick" title="${esc(T("dica_curadoria"))}">${esc(T("curadoria"))}</span>` : "",
    normaDe(it) ? `<span class="norma">${esc(T("normas_rot"))} · ${esc(NORMAS[LANG][normaDe(it)] || "")}</span>` : ""].join("");
  return `<li class="entry" style="--c: var(--c-${tab.cor}); --cs: var(--s-${tab.cor})">
    ${kind ? `<div class="kind">${kind}</div>` : ""}
    <h3><a href="${esc(it.url)}" target="_blank" rel="noopener">${esc(tx.titulo)}</a>${marca}</h3>
    <div class="src">${esc(it.veiculo)}, ${it.data_incerta ? esc(T("sem_data")(fmtDate(it.coletado_em))) : esc(fmtDate(dateOf(it)))}${it.assinatura ? ` <span class="paywall" title="${esc(T("assinatura"))}">${esc(T("assinatura"))}</span>` : ""}</div>
    ${tx.resumo ? `<p class="sum">${esc(tx.resumo)}</p>` : ""}
    ${tx.impacto ? `<p class="why"><b>${esc(T("impacto"))}</b> ${esc(tx.impacto)}</p>` : ""}
    ${temas ? `<div class="tags">${temas}</div>` : ""}
  </li>`;
}

function filtrosDa(tab, f) { return tab.todoPeriodo ? { ...f, periodo: "" } : f; }

function renderTabs(f) {
  $("tabs").innerHTML = TABS.map((t) => {
    const n = ITEMS.filter((it) => inTab(it, t) && passes(it, filtrosDa(t, f))).length;
    const sel = t.key === TAB;
    return `<button class="tab${n ? "" : " zero"}" role="tab" type="button" id="tab-${t.key}" data-tab="${t.key}"
      aria-selected="${sel}" tabindex="${sel ? 0 : -1}" aria-controls="sheet" title="${esc(t[LANG][1])}" style="--c: var(--c-${t.cor}); --cs: var(--s-${t.cor})">
      <span class="n">${n}</span><span class="lbl">${esc(t[LANG][0])}</span></button>`;
  }).join("");
}

// Valores padrão dos filtros: o botão "Limpar filtros" aparece quando algum deles foi mudado.
const PADRAO_MONITOR = { "f-q": "", "f-periodo": "", "f-ordem": "desc", "f-tema": "", "f-grupo": "", "f-rel": "2", "f-escopo": "" };
const PADRAO_BIB = { "b-q": "", "b-sub": "", "b-ano": "", "b-ordem": "desc" };
const mudou = (padrao) => Object.entries(padrao).some(([id, v]) => $(id).value !== v);
function limpar(padrao) { for (const [id, v] of Object.entries(padrao)) $(id).value = v; }

function render() {
  const f = readFilters();
  $("f-reset").hidden = !mudou(PADRAO_MONITOR);
  const tab = TABS.find((t) => t.key === TAB);
  renderTabs(f);
  $("sheet").style.setProperty("--active", `var(--c-${tab.cor})`);
  $("sheet").style.setProperty("--active-s", `var(--s-${tab.cor})`);
  document.body.dataset.tipo = tab.cor;
  $("sheet").setAttribute("aria-labelledby", `tab-${tab.key}`);
  $("sheet-title").textContent = tab[LANG][1];
  $("sheet-intro").textContent = tab[LANG][2];
  const ft = filtrosDa(tab, f);
  const list = ITEMS.filter((it) => inTab(it, tab) && passes(it, ft));
  if ($("f-ordem").value === "asc") list.reverse();
  $("count").textContent = `${list.length} ${list.length === 1 ? T("item") : T("itens")}`;
  const showKind = !tab.cat;
  $("items").innerHTML = list.length
    ? list.slice(0, shown).map((it) => entry(it, { showKind })).join("")
    : `<li class="empty">${esc(T("vazio")(tab[LANG][1]))}${ft.periodo ? ` <button type="button" id="widen">${esc(T("ampliar"))}</button>` : ""}</li>`;
  $("more").hidden = list.length <= shown;
}

function setTab(key, { focus } = {}) {
  TAB = TABS.some((t) => t.key === key) ? key : "destaques";
  shown = PAGE;
  history.replaceState(null, "", `${location.pathname}${location.search}#monitor/${TAB}`);
  render();
  if (focus) $(`tab-${TAB}`)?.focus();
}

// ───────────────────────── painel ─────────────────────────
// Dois gráficos de barras (tipos de material e temas) que obedecem ao período escolhido no próprio painel.
// Cada barra é um botão: leva ao Monitor já com a aba ou o tema selecionado.

function pctTxt(n, total) { return total ? `${Math.round((n / total) * 100)}%` : "0%"; }

function barra({ label, n, max, total, cor, attrs }) {
  const w = max ? Math.max(2, (n / max) * 100) : 0;
  const dica = `${label}: ${n} ${n === 1 ? T("item") : T("itens")} (${pctTxt(n, total)}), ${T("ver_itens")}`;
  return `<li><button type="button" class="hbar" ${attrs} title="${esc(dica)}" aria-label="${esc(dica)}"${cor ? ` style="--c: var(--c-${cor}); --cs: var(--s-${cor})"` : ""}>
    <span class="hbar-lbl">${esc(label)}</span>
    <span class="hbar-track"><span class="hbar-fill" style="width:${w.toFixed(1)}%"></span></span>
    <span class="hbar-n">${n}<small>${pctTxt(n, total)}</small></span></button></li>`;
}

function renderPainel() {
  const f = { q: "", periodo: $("p-periodo").value, tema: "", grupo: "", rel: HAS_IA ? 2 : 0, escopo: "" };
  const list = ITEMS.filter((it) => passes(it, f));
  const total = list.length;
  const alta = list.filter((it) => !it.manual && rel(it) >= 4).length;
  const br = list.filter(BR).length;
  $("p-kpis").innerHTML = [[total, "kpi_itens"], [alta, "kpi_alta"], [br, "kpi_brasil"], [total - br, "kpi_inter"]]
    .map(([n, k]) => `<div class="kpi"><b>${n}</b><span>${esc(T(k))}</span></div>`).join("");

  const tipos = TABS.filter((t) => t.cat || t.key === "internacional")
    .map((t) => ({ t, n: list.filter((it) => tabOf(it) === t).length }))
    .filter((x) => x.n).sort((a, b) => b.n - a.n);
  const maxT = Math.max(0, ...tipos.map((x) => x.n));
  $("p-tipos").innerHTML = tipos.length ? tipos.map(({ t, n }) =>
    barra({ label: t[LANG][1], n, max: maxT, total, cor: t.cor, attrs: `data-ir-tab="${t.key}"` })).join("")
    : `<li class="empty">${esc(T("painel_vazio"))}</li>`;

  const cont = {};
  for (const it of list) for (const tm of new Set(it.ia?.temas || [])) if (tm !== "outro" && TEMAS[LANG][tm]) cont[tm] = (cont[tm] || 0) + 1;
  const temas = Object.entries(cont).sort((a, b) => b[1] - a[1] || TEMAS[LANG][a[0]].localeCompare(TEMAS[LANG][b[0]])).slice(0, 10);
  const maxM = Math.max(0, ...temas.map((x) => x[1]));
  $("p-temas").innerHTML = temas.length ? temas.map(([tm, n]) =>
    barra({ label: TEMAS[LANG][tm], n, max: maxM, total, cor: "", attrs: `data-ir-tema="${tm}"` })).join("")
    : `<li class="empty">${esc(T("painel_vazio"))}</li>`;
}

// Leva do painel para o Monitor com o mesmo período e a aba (tipo) ou o tema escolhido.
function irDoPainel(b) {
  limpar(PADRAO_MONITOR);
  $("f-periodo").value = $("p-periodo").value;
  if (b.dataset.irTema) { $("f-tema").value = b.dataset.irTema; document.querySelector(".more-filters").open = true; TAB = "todos"; }
  if (b.dataset.irTab) TAB = b.dataset.irTab;
  shown = PAGE;
  location.hash = `monitor/${TAB}`;
  window.scrollTo(0, 0);
}

// ───────────────────────── biblioteca ─────────────────────────

const BIB_EN = {
  "Normativo": "Legislation and regulation", "Acadêmico": "Academic", "Institucional": "Institutional", "Mídia": "Media", "Outros": "Other",
  "Lei": "Law", "Decreto": "Decree", "Resolução": "Resolution", "Nota técnica": "Technical note", "Despacho decisório": "Board decision",
  "Diretriz": "Guideline", "Artigo científico": "Journal article", "Livro": "Book", "Capítulo de Livro": "Book chapter", "Tese": "PhD thesis",
  "Dissertação": "Master's thesis", "Monografia/TCC": "Undergraduate thesis", "Trabalho em evento": "Conference paper",
  "Working Paper": "Working paper", "Documento Institucional": "Institutional document", "Relatório de Pesquisa": "Research report",
  "Relatório Técnico": "Technical report", "Policy Paper": "Policy paper", "Guia/Cartilha": "Guide", "Parecer": "Legal opinion",
  "Artigo de jornal/opinião": "News or opinion article", "Vídeo": "Video", "Website": "Website", "Apresentação": "Presentation",
};
const bibT = (s) => (LANG === "en" ? BIB_EN[s] || s : s);
let BIB = { obras: [] }, BIB_CAT = "", bibShown = PAGE;

function bibCats() {
  const cats = {};
  for (const o of BIB.obras) { cats[o.categoria] = cats[o.categoria] || { n: 0, ordem: o.cat_ordem }; cats[o.categoria].n += 1; }
  return Object.entries(cats).sort((a, b) => a[1].ordem.localeCompare(b[1].ordem, undefined, { numeric: true }));
}

function buildBibFilters() {
  const subs = {};
  for (const o of BIB.obras) if (o.subcategoria && (!BIB_CAT || o.categoria === BIB_CAT)) subs[o.subcategoria] = o.sub_ordem;
  const subAtual = $("b-sub").value, anoAtual = $("b-ano").value;
  fillSelect($("b-sub"), T("bib_todos_tipos"), Object.entries(subs)
    .sort((a, b) => a[1].localeCompare(b[1], undefined, { numeric: true })).map(([s]) => [s, bibT(s)]));
  const anos = [...new Set(BIB.obras.map((o) => o.ano).filter(Boolean))].sort((a, b) => b - a);
  fillSelect($("b-ano"), T("bib_todos_anos"), [...anos.map((a) => [String(a), String(a)]), ["sd", T("bib_sem_ano")]]);
  if ([...$("b-sub").options].some((op) => op.value === subAtual)) $("b-sub").value = subAtual;
  $("b-ano").value = anoAtual;
}

function renderBib() {
  $("b-reset").hidden = !mudou(PADRAO_BIB);
  $("lib-cats").innerHTML = [["", { n: BIB.obras.length }], ...bibCats()].map(([c, info]) =>
    `<button type="button" class="tab${c === BIB_CAT ? "" : ""}" aria-selected="${c === BIB_CAT}" data-cat="${esc(c)}" style="--c: var(--c-estudos); --cs: var(--s-estudos)">
      <span class="n">${info.n}</span><span class="lbl">${esc(c ? bibT(c) : T("bib_todas"))}</span></button>`).join("");
  const q = fold($("b-q").value.trim()), sub = $("b-sub").value, ano = $("b-ano").value;
  const list = BIB.obras.filter((o) => (!BIB_CAT || o.categoria === BIB_CAT) && (!sub || o.subcategoria === sub)
    && (!ano || (ano === "sd" ? !o.ano : String(o.ano) === ano))
    && (!q || fold(`${o.titulo} ${o.autoria} ${o.resumo}`).includes(q)));
  if ($("b-ordem").value === "asc") list.sort((a, b) => (a.ano || 9999) - (b.ano || 9999));
  $("lib-count").textContent = `${list.length} ${list.length === 1 ? T("bib_obra") : T("bib_obras")}`;
  $("lib-items").innerHTML = list.length ? list.slice(0, bibShown).map((o) => `<li class="entry lib-entry" style="--c: var(--c-estudos); --cs: var(--s-estudos)">
      <div class="kind"><b>${esc(bibT(o.subcategoria || o.categoria))}</b></div>
      <h3>${o.link ? `<a href="${esc(o.link)}" target="_blank" rel="noopener">${esc(o.titulo)}</a>` : esc(o.titulo)}</h3>
      <div class="src">${esc(o.autoria || "–")}, ${o.ano || esc(T("bib_sem_ano"))}${o.link ? "" : ` <span class="mt">${esc(T("bib_sem_link"))}</span>`}</div>
      ${o.resumo ? `<details class="lib-sum"><summary>${esc(T("bib_resumo"))}</summary><p class="sum">${esc(o.resumo)}</p></details>` : ""}
    </li>`).join("") : `<li class="empty">${esc(T("bib_vazio"))}</li>`;
  $("lib-more").hidden = list.length <= bibShown;
  $("lib-meta").textContent = BIB.atualizado_em ? T("bib_meta")(BIB.obras.length, fmtDate(BIB.atualizado_em + "T12:00:00")) : "";
}

// ───────────────────────── sobre ─────────────────────────

function renderStatus() {
  const st = STATUS;
  $("status").textContent = st ? T("status")(fmtDateNum(st.atualizado_em), st.total) : "";
  $("side-status").textContent = $("status").textContent;
  $("leg-niveis").innerHTML = ["alta", "media", "baixa"].map((nv) => `<span>${relevBadge(nv)} <span class="leg-desc">${esc(T("leg_niveis")[nv])}</span></span>`).join("");
  $("f-rel").setAttribute("aria-label", T("rel_min"));
  const up = st?.atualizado_em;
  $("updated").hidden = !up;
  if (up) {
    $("updated-time").dateTime = up;
    $("updated-time").textContent = T("atualizado")(fmtDateNum(up), fmtTime(up));
  }
  $("side-rss").href = LANG === "en" ? "feed-en.xml" : "feed.xml";
  $("sources").innerHTML = (st?.fontes || []).map((s) => `<tr>
    <td>${esc(s.fonte)}</td>
    <td class="${s.status === "erro" ? "err" : ""}" title="${esc(s.detalhe || "")}">${s.status === "erro" ? esc(T("erro")) : "ok"}</td>
    <td>${s.coletados ?? "–"}</td><td>${s.mantidos ?? "–"}</td></tr>`).join("");
}

// ───────────────────────── contato (sugestões e feedback) ─────────────────────────
// As mensagens vão para um Formulário Google da conta do Monitor, que avisa por e-mail a cada resposta.
// Para trocar de formulário: "action" é o endereço do formulário com /formResponse no fim, e os campos
// são os "entry.NNN" de cada pergunta (Mensagem, Nome, E-mail).
const FEEDBACK = {
  action: "https://docs.google.com/forms/d/e/1FAIpQLSflcvpvyI7gYo8v6whzPWCBaxBPSZUn23zgr11Blg_IuDNMew/formResponse",
  mensagem: "entry.733431932", nome: "entry.779310761", email: "entry.379978736",
};

async function enviarFeedback(e) {
  e.preventDefault();
  const f = e.target, st = $("fb-status");
  const msg = f.mensagem.value.trim();
  if (f.site.value) return;  // campo invisível preenchido: robô de spam
  if (!msg) { st.textContent = T("fb_vazio"); st.className = "fb-status erro"; f.mensagem.focus(); return; }
  if (!FEEDBACK.action) {  // formulário ainda não configurado: abre o e-mail
    const corpo = `${msg}\n\n${f.nome.value}\n${f.email.value}`.trim();
    location.href = `mailto:monitorecadigital@gmail.com?subject=${encodeURIComponent("Monitor ECA Digital: feedback")}&body=${encodeURIComponent(corpo)}`;
    return;
  }
  const dados = new URLSearchParams({ [FEEDBACK.mensagem]: msg, [FEEDBACK.nome]: f.nome.value.trim(), [FEEDBACK.email]: f.email.value.trim() });
  st.textContent = T("fb_enviando"); st.className = "fb-status";
  f.querySelector("button").disabled = true;
  try {
    await fetch(FEEDBACK.action, { method: "POST", mode: "no-cors", body: dados });
    f.reset(); st.textContent = T("fb_ok"); st.className = "fb-status ok";
  } catch {
    st.textContent = T("fb_erro"); st.className = "fb-status erro";
  } finally { f.querySelector("button").disabled = false; }
}

// ───────────────────────── navegação e idioma ─────────────────────────

const VIEWS = ["monitor", "painel", "biblioteca", "sobre", "contato"];

function route() {
  const [view, sub] = location.hash.slice(1).split("/");
  const v = VIEWS.includes(view) ? view : "monitor";
  for (const name of VIEWS) $(`view-${name}`).hidden = name !== v;
  document.querySelectorAll(".views a").forEach((a) => {
    if (a.dataset.view === v) a.setAttribute("aria-current", "page"); else a.removeAttribute("aria-current");
  });
  if (v === "monitor") {
    if (sub && TABS.some((t) => t.key === sub) && sub !== TAB) { TAB = sub; shown = PAGE; }
    render();
  }
  if (v === "painel") renderPainel();
  if (v === "biblioteca") renderBib();
  $("mt-note").hidden = !T("aviso_mt") || v === "biblioteca" || v === "contato" || v === "painel";  // a biblioteca não é traduzida
}

function applyLang(lang, { save } = {}) {
  LANG = lang === "en" ? "en" : "pt";
  if (save) storageSet("monitor-lang", LANG);
  document.documentElement.lang = T("html_lang");
  document.title = T("titulo");
  document.querySelectorAll("[data-i18n]").forEach((el) => { el.textContent = T(el.dataset.i18n); });
  document.querySelectorAll("[data-i18n-ph]").forEach((el) => { el.placeholder = T(el.dataset.i18nPh); });
  document.querySelectorAll("[data-lang]").forEach((el) => { el.hidden = el.dataset.lang !== LANG; });
  document.querySelectorAll("#lang button").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.idioma === LANG)));
  $("to-top").setAttribute("aria-label", T("topo"));
  renderTema();
  $("mt-note").textContent = T("aviso_mt");
  $("mt-note").hidden = !T("aviso_mt");
  const url = new URL(location.href);
  if (LANG === "en") url.searchParams.set("lang", "en"); else url.searchParams.delete("lang");
  history.replaceState(null, "", url);
  buildFilters();
  buildBibFilters();
  renderStatus();
  route();
}

// ───────────────────────── tema claro/escuro ─────────────────────────
const ESCURO_SISTEMA = window.matchMedia("(prefers-color-scheme: dark)");
function temaAtivo() { return document.documentElement.dataset.tema || (ESCURO_SISTEMA.matches ? "escuro" : "claro"); }
function renderTema() {
  const ativo = temaAtivo();
  document.documentElement.dataset.temaAtivo = ativo;
  const b = $("tema");
  b.setAttribute("aria-pressed", String(ativo === "escuro"));
  b.setAttribute("aria-label", T(ativo === "escuro" ? "tema_claro" : "tema_escuro"));
  b.title = b.getAttribute("aria-label");
}
function alternarTema() {
  const novo = temaAtivo() === "escuro" ? "claro" : "escuro";
  // se a escolha coincide com o sistema, volta a seguir o sistema
  if ((novo === "escuro") === ESCURO_SISTEMA.matches) { delete document.documentElement.dataset.tema; storageSet("monitor-tema", ""); }
  else { document.documentElement.dataset.tema = novo; storageSet("monitor-tema", novo); }
  renderTema();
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

  const [items, status, bib] = await Promise.all([getJSON("data/itens.json", []), getJSON("data/status.json", null),
    getJSON("data/biblioteca.json", { obras: [] })]);
  BIB = bib;
  ITEMS = items.sort((a, b) => dateOf(b).localeCompare(dateOf(a)));
  BY_ID = Object.fromEntries(ITEMS.map((it) => [it.id, it]));
  STATUS = status;
  HAS_IA = ITEMS.some((it) => it.ia && !it.manual);
  if (!HAS_IA) TAB = "todos";  // sem IA não há destaques automáticos; começa por todos os itens

  applyLang(initialLang());

  $("filters").addEventListener("input", () => { shown = PAGE; render(); });
  $("f-reset").addEventListener("click", () => { limpar(PADRAO_MONITOR); shown = PAGE; render(); $("f-q").focus(); });
  $("b-reset").addEventListener("click", () => { limpar(PADRAO_BIB); bibShown = PAGE; renderBib(); $("b-q").focus(); });
  $("more").addEventListener("click", () => { shown += PAGE; render(); });
  $("lang").addEventListener("click", (e) => {
    const b = e.target.closest("button[data-idioma]");
    if (b && b.dataset.idioma !== LANG) applyLang(b.dataset.idioma, { save: true });
  });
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
      shown = PAGE; render();
    }
    if (e.target.id === "widen") { $("f-periodo").value = ""; shown = PAGE; render(); }
  });
  $("p-periodo").addEventListener("input", renderPainel);
  $("view-painel").addEventListener("click", (e) => { const b = e.target.closest(".hbar"); if (b) irDoPainel(b); });
  $("lib-filters").addEventListener("input", () => { bibShown = PAGE; renderBib(); });
  $("lib-more").addEventListener("click", () => { bibShown += PAGE; renderBib(); });
  $("lib-cats").addEventListener("click", (e) => {
    const b = e.target.closest("button[data-cat]");
    if (!b) return;
    BIB_CAT = b.dataset.cat; bibShown = PAGE; $("b-sub").value = ""; buildBibFilters(); renderBib();
  });
  window.addEventListener("hashchange", route);
  $("feedback").addEventListener("submit", enviarFeedback);
  $("tema").addEventListener("click", alternarTema);
  ESCURO_SISTEMA.addEventListener?.("change", renderTema);
  // botão "voltar ao topo": aparece depois de rolar mais de uma tela
  const topo = $("to-top");
  const mostrarTopo = () => { topo.hidden = window.scrollY < window.innerHeight * 0.9; };
  window.addEventListener("scroll", mostrarTopo, { passive: true });
  topo.addEventListener("click", () => {
    const suave = !window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    window.scrollTo({ top: 0, behavior: suave ? "smooth" : "auto" });
    document.querySelector(".brand")?.focus?.({ preventScroll: true });
  });
  mostrarTopo();
}

init();
