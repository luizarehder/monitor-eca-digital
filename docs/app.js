"use strict";

const CATEGORIAS = {
  legislacao: "Legislativo",
  regulamentacao: "Regulamentação",
  fiscalizacao: "Fiscalização e sanções",
  jurisprudencia: "Tribunais",
  implementacao: "Implementação pelas plataformas",
  sociedade_civil_academia: "Sociedade civil e academia",
  debate_publico: "Debate público",
};
const JURISDICOES = {
  brasil: "Brasil", uniao_europeia: "União Europeia", reino_unido: "Reino Unido",
  estados_unidos: "Estados Unidos", australia: "Austrália", america_latina: "América Latina",
  global_multilateral: "Global / multilateral", outra: "Outra",
};
const TEMAS = {
  verificacao_idade: "Verificação de idade", supervisao_parental: "Supervisão parental",
  dados_pessoais_criancas: "Dados pessoais de crianças", publicidade_perfilamento: "Publicidade e perfilamento",
  jogos_loot_boxes: "Jogos e loot boxes", conteudo_nocivo_moderacao: "Conteúdo nocivo e moderação",
  exploracao_abuso_sexual: "Exploração e abuso sexual", design_viciante: "Design viciante",
  idade_minima_redes_sociais: "Idade mínima em redes sociais", lojas_aplicativos: "Lojas de aplicativos",
  inteligencia_artificial: "Inteligência artificial", educacao_escolas: "Educação e escolas",
  governanca_autoridade: "Governança e autoridade reguladora", outro: "Outro",
};
const GRUPOS = { nacional: "Imprensa nacional", oficial: "Fontes oficiais", sociedade_civil: "Sociedade civil e academia", internacional: "Internacional" };
const PAGE = 40;

const $ = (id) => document.getElementById(id);
let ITEMS = [];
let shown = PAGE;

function esc(s) {
  return String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}
function fold(s) {
  return String(s ?? "").normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();
}
function dateOf(it) { return it.publicado_em || it.coletado_em || ""; }
function fmtDate(iso, withTime) {
  if (!iso) return "";
  const d = new Date(iso);
  return withTime
    ? d.toLocaleString("pt-BR", { dateStyle: "short", timeStyle: "short", timeZone: "America/Sao_Paulo" })
    : d.toLocaleDateString("pt-BR", { timeZone: "America/Sao_Paulo" });
}
function rel(it) { return it.ia ? it.ia.relevancia : 3; }

function fillSelect(sel, map) {
  for (const [k, v] of Object.entries(map)) sel.insertAdjacentHTML("beforeend", `<option value="${k}">${esc(v)}</option>`);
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
    const hay = fold([it.titulo, it.veiculo, it.trecho, ia.resumo, ia.por_que_importa, (ia.entidades || []).join(" ")].join(" "));
    if (!f.q.split(/\s+/).every((w) => hay.includes(w))) return false;
  }
  return true;
}

function card(it) {
  const ia = it.ia || {};
  const tags = [];
  if (it.ia) tags.push(`<span class="tag rel" title="Relevância atribuída pela IA (0 a 5)">relevância ${ia.relevancia}</span>`);
  if (ia.categoria) tags.push(`<button class="tag" data-f="f-cat" data-v="${ia.categoria}">${esc(CATEGORIAS[ia.categoria])}</button>`);
  if (ia.jurisdicao) tags.push(`<button class="tag" data-f="f-jur" data-v="${ia.jurisdicao}">${esc(JURISDICOES[ia.jurisdicao])}</button>`);
  for (const t of ia.temas || []) tags.push(`<button class="tag" data-f="f-tema" data-v="${t}">${esc(TEMAS[t] || t)}</button>`);
  if (!it.ia && it.grupo) tags.push(`<button class="tag" data-f="f-grupo" data-v="${it.grupo}">${esc(GRUPOS[it.grupo] || it.grupo)}</button>`);
  const summary = ia.resumo || it.trecho;
  return `<li class="item">
    <h3><a href="${esc(it.url)}" target="_blank" rel="noopener">${esc(it.titulo)}</a></h3>
    <div class="src">${esc(it.veiculo)} · ${fmtDate(dateOf(it))}</div>
    ${summary ? `<p class="sum">${esc(summary)}</p>` : ""}
    ${ia.por_que_importa ? `<p class="why"><b>Por que importa:</b> ${esc(ia.por_que_importa)}</p>` : ""}
    <div class="tags">${tags.join("")}</div>
  </li>`;
}

function render() {
  const f = readFilters();
  const list = ITEMS.filter((it) => matches(it, f));
  $("count").textContent = `${list.length} ${list.length === 1 ? "item" : "itens"}`;
  $("items").innerHTML = list.length
    ? list.slice(0, shown).map(card).join("")
    : `<li class="empty">Nenhum item com esses filtros.</li>`;
  $("more").hidden = list.length <= shown;
}

function renderDigests(digests) {
  const byId = Object.fromEntries(ITEMS.map((it) => [it.id, it]));
  $("digests").innerHTML = digests.length ? digests.map((d) => {
    const its = d.ids.map((id) => byId[id]).filter(Boolean);
    const [y, m, day] = d.data.split("-");
    return `<article class="digest">
      <h2>Boletim de ${day}/${m}/${y}</h2>
      ${(d.panorama || "").split("\n").filter(Boolean).map((p) => `<p>${esc(p)}</p>`).join("")}
      <details><summary>${its.length} itens · <a href="boletins/${d.data}.md">versão em Markdown</a></summary>
        <ul>${its.map((it) => `<li><a href="${esc(it.url)}" target="_blank" rel="noopener">${esc(it.titulo)}</a> · ${esc(it.veiculo)}</li>`).join("")}</ul>
      </details>
    </article>`;
  }).join("") : `<p class="empty">Ainda não há boletins.</p>`;
}

function renderStatus(st) {
  $("status").textContent = st
    ? `Atualizado em ${fmtDate(st.atualizado_em, true)} · ${st.total} itens na base · ${st.novos} novos na última coleta`
    : "";
  $("sources").innerHTML = (st?.fontes || []).map((s) => `<tr>
    <td>${esc(s.fonte)}</td>
    <td class="${s.status === "erro" ? "err" : ""}" title="${esc(s.detalhe || "")}">${s.status === "erro" ? "erro" : "ok"}</td>
    <td>${s.coletados ?? "–"}</td><td>${s.mantidos ?? "–"}</td></tr>`).join("");
}

function setTab(name) {
  document.querySelectorAll(".tabs button").forEach((b) => b.setAttribute("aria-selected", String(b.dataset.tab === name)));
  for (const t of ["noticias", "boletins", "sobre"]) $(`tab-${t}`).hidden = t !== name;
  history.replaceState(null, "", `#${name}`);
}

async function getJSON(path, fallback) {
  try {
    const r = await fetch(path, { cache: "no-cache" });
    return r.ok ? await r.json() : fallback;
  } catch { return fallback; }
}

async function init() {
  fillSelect($("f-cat"), CATEGORIAS);
  fillSelect($("f-jur"), JURISDICOES);
  fillSelect($("f-tema"), TEMAS);
  fillSelect($("f-grupo"), GRUPOS);
  $("sheets-formula").textContent = `=IMPORTDATA("${new URL("data/eca_digital.csv", location.href).href}")`;

  const [items, digests, status] = await Promise.all([
    getJSON("data/itens.json", []), getJSON("data/boletins.json", []), getJSON("data/status.json", null),
  ]);
  ITEMS = items.sort((a, b) => dateOf(b).localeCompare(dateOf(a)));
  renderStatus(status);
  renderDigests(digests);
  // Sem IA: esconde a aba de boletins e os filtros que dependem da classificação.
  const hasIA = ITEMS.some((it) => it.ia);
  if (!digests.length) document.querySelector('[data-tab="boletins"]').hidden = true;
  if (!hasIA) for (const id of ["f-cat", "f-jur", "f-tema", "f-rel"]) $(id).hidden = true;
  render();

  $("filters").addEventListener("input", () => { shown = PAGE; render(); });
  $("more").addEventListener("click", () => { shown += PAGE; render(); });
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
