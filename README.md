# Monitor ECA Digital

Agregador automático de notícias, normas e decisões sobre o **ECA Digital** (Lei nº 15.211/2025) e a
proteção de crianças e adolescentes no ambiente digital, no Brasil e no exterior.

Todo dia, uma rotina no GitHub Actions:

1. **Coleta** itens de ~25 fontes: buscas temáticas no Google News (imprensa, gov.br, Agência Câmara e
   Agência Senado, tribunais, MP, Senacon, sociedade civil), feeds RSS oficiais (ANPD, MJSP, MDHC), a API
   de Dados Abertos da Câmara (novas proposições) e fontes internacionais (Reino Unido, UE, EUA,
   Austrália, América Latina, organismos multilaterais).
2. **Remove duplicatas**, inclusive a mesma manchete publicada por veículos diferentes.
3. **Classifica com IA** (Claude, da Anthropic): relevância de 0 a 5, categoria (Legislativo,
   Regulamentação, Fiscalização, Tribunais, Implementação, Sociedade civil, Debate público), jurisdição,
   temas, resumo em português, "por que importa" e entidades citadas.
4. **Publica**:
   - um **painel web** com busca e filtros (GitHub Pages);
   - um **boletim diário** com panorama escrito por IA (no painel, em Markdown e, opcionalmente, por e-mail);
   - uma **planilha CSV** e um JSON com toda a base, para análise em Excel, R, Stata ou Python;
   - um **feed RSS** para quem usa leitor de feeds.

> Os resumos são gerados automaticamente e podem conter imprecisões. Confira sempre a fonte original.

## Configuração (uma vez só, cerca de 15 minutos)

### 1. Criar o repositório
Crie um repositório no GitHub (por exemplo, `monitor-eca-digital`) e envie estes arquivos.
**Repositório público**: o GitHub Pages é gratuito para repositórios públicos. Em contas gratuitas, um
repositório privado não pode publicar o site.

### 2. Chave da API do Claude
1. Crie uma conta em <https://console.anthropic.com>, adicione créditos e gere uma **API key**.
2. No repositório: **Settings → Secrets and variables → Actions → New repository secret**
   - Nome: `ANTHROPIC_API_KEY` · Valor: a chave.

Sem a chave, o monitor funciona do mesmo jeito, mas sem classificação e sem resumos.

### 3. Ativar o site
**Settings → Pages → Build and deployment → Source: Deploy from a branch → Branch: `main` / pasta `/docs`.**
O endereço fica no formato `https://SEU-USUARIO.github.io/monitor-eca-digital/`.

Esse endereço é usado automaticamente nos links do boletim e do feed. Se você usar um domínio próprio,
crie a variável `SITE_URL` em **Settings → Secrets and variables → Actions → aba Variables**.

### 4. Rodar pela primeira vez
**Actions → Atualizar monitor → Run workflow.** Depois disso, a rotina roda sozinha todo dia às 07:17
(horário de Brasília).

### 5. (Opcional) Boletim por e-mail
Crie os *secrets* abaixo. Com Gmail, use uma [senha de app](https://myaccount.google.com/apppasswords).

| Secret | Exemplo |
|---|---|
| `SMTP_HOST` | `smtp.gmail.com` |
| `SMTP_PORT` | `587` |
| `SMTP_USER` | `monitor.eca@gmail.com` |
| `SMTP_PASSWORD` | senha de app |
| `BOLETIM_PARA` | `pessoa1@fgv.br, pessoa2@exemplo.org` (vão em cópia oculta) |
| `BOLETIM_DE` | opcional; padrão = `SMTP_USER` |

## Ajustes do dia a dia

- **Fontes e buscas**: edite `config/sources.yaml` direto no GitHub (ícone de lápis). Cada busca do Google
  News aceita `site:`, `OR` e aspas. Para pausar uma fonte, use `ativo: false`.
- **A aba "Fontes e dados"** do painel mostra quais fontes falharam na última execução.
- **Variáveis opcionais** (Settings → Variables): `CLAUDE_MODEL` (padrão `claude-haiku-5-5`, o modelo mais
  barato; para classificação mais refinada, use `claude-sonnet-5-5` ou `claude-opus-5-5`), `MIN_RELEVANCIA` (padrão `2`,
  corte para o boletim) e `MAX_CLASSIFICAR` (padrão `250` itens por execução).

## Custo estimado da IA

O modelo padrão é o **Claude Haiku 5.5** (US$ 0,10 por milhão de tokens de entrada e US$ 0,50 por milhão
de saída). Estimativa: **menos de US$ 0,001 por item**. Com 30 a 80 itens novos por dia, o gasto fica
**abaixo de US$ 1 por mês**. Trocar para o Opus 5.5 custaria por volta de 40 vezes mais. Dá para definir um limite mensal de gastos no Console da Anthropic.

## Uso dos dados em pesquisa

- **CSV**: `https://SEU-USUARIO.github.io/monitor-eca-digital/data/eca_digital.csv`
- **Google Sheets sempre atualizado**: `=IMPORTDATA("…/data/eca_digital.csv")`
- Cada item registra `publicado_em`, `coletado_em`, `veiculo` e `url`, o que facilita citar e reconstruir a
  coleta. O histórico de versões do Git guarda o estado da base em cada dia.

## Rodar localmente

```bash
pip install -r requirements.txt
export ANTHROPIC_API_KEY=...     # opcional
python -m monitor --sem-email    # ou --sem-ia para só coletar
python -m unittest -v            # testes
```

## Estrutura

```
config/sources.yaml        fontes e palavras-chave
monitor/fetch.py           coleta (Google News, RSS, API da Câmara)
monitor/classify.py        classificação e resumos com Claude
monitor/outputs.py         CSV, RSS, boletins e e-mail
monitor/__main__.py        orquestração
docs/                      site (GitHub Pages) e dados publicados
.github/workflows/         rotina diária
```
