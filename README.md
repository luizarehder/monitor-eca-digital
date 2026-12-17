# Monitor ECA Digital

Monitor bilíngue (português e inglês) de notícias, normas, decisões e materiais sobre o **ECA Digital**
(Lei nº 15.211/2025) e a proteção de crianças e adolescentes no ambiente digital, no Brasil e no exterior.

**Site:** https://luizarehder.github.io/monitor-eca-digital/ · **em inglês:** https://luizarehder.github.io/monitor-eca-digital/?lang=en

## Como funciona

**Toda sexta-feira (07:17, horário de Brasília)**, uma rotina no GitHub Actions:

1. **Coleta** itens de cerca de 20 fontes: buscas temáticas no Google News (imprensa, gov.br, Agência
   Câmara e Agência Senado, tribunais, MP, Senacon, sociedade civil), a API de Dados Abertos da Câmara e
   fontes internacionais (Reino Unido, UE, EUA, Austrália, América Latina, organismos multilaterais).
2. **Remove duplicatas** e tudo o que a equipe já tirou do monitor antes.
3. **Classifica com IA** (opcional, pago por uso): relevância, categoria, jurisdição, temas e resumo.
4. **Traduz** títulos e resumos para o inglês com o DeepL (plano gratuito), e os títulos estrangeiros para o português.
5. **Publica** o site, a planilha CSV, o JSON e os feeds RSS (português e inglês).
6. **Abre uma issue de revisão** listando os itens novos. Você recebe um aviso do GitHub por e-mail.

## Curadoria da equipe (sem mexer em código)

Tudo é feito na aba **Issues** do repositório, pelo navegador ou pelo app GitHub no celular:

| Para… | Faça |
|---|---|
| **Adicionar** uma decisão, norma, notícia ou material | *Issues → New issue → **Adicionar item ao monitor*** e preencha o formulário. Em cerca de 1 minuto o item aparece no site, traduzido. |
| **Corrigir** um item coletado automaticamente | Use o mesmo formulário com o **mesmo link**: a sua versão substitui a automática. |
| **Remover** itens | *New issue → **Remover item do monitor*** e cole os links (um por linha). |
| **Revisar a varredura** de sexta | Abra a issue "Revisão da varredura…", **desmarque** o que não deve ficar e **feche a issue**. Se não fizer nada, tudo continua publicado. |

Itens removidos ficam registrados em `config/ocultos.json` e não voltam nas próximas varreduras.
Só valem issues de quem tem acesso de escrita ao repositório. Para incluir colegas, use
*Settings → Collaborators → Add people*. Como o repositório é público, outras pessoas podem abrir issues,
mas a rotina as ignora.

## Configuração (uma vez só, cerca de 15 minutos)

### 1. Criar o repositório
Crie um repositório no GitHub (por exemplo, `monitor-eca-digital`) e envie estes arquivos.
**Repositório público**: o GitHub Pages é gratuito para repositórios públicos. Em contas gratuitas, um
repositório privado não pode publicar o site.

### 2. Tradução para o inglês (DeepL, gratuito)
1. Crie uma conta no plano **DeepL API Free** em <https://www.deepl.com/pro-api> (o cadastro pode pedir um
   cartão para verificação; o plano gratuito não cobra) e copie a **chave de autenticação**, que termina em `:fx`.
2. No repositório: **Settings → Secrets and variables → Actions → New repository secret**
   - Nome: `DEEPL_API_KEY` · Valor: a chave.

O plano gratuito traduz 500 mil caracteres por mês. Só títulos e resumos são traduzidos, uma única vez
por item: a base inicial inteira usa cerca de 20 mil caracteres, e uma semana típica bem menos. Há um teto
de segurança de 100 mil caracteres por execução (variável `MAX_CARACTERES_TRADUCAO`).
Sem a chave, o site funciona normalmente, só que a versão em inglês mostra os títulos originais.

### 2b. (Opcional) Classificação e resumos com IA
1. Crie uma conta em <https://console.anthropic.com>, adicione créditos e gere uma **API key**.
2. Crie o secret `ANTHROPIC_API_KEY` com a chave.

Sem essa chave, o monitor funciona do mesmo jeito, mas sem relevância, categorias e resumos automáticos.
A revisão semanal e os itens manuais suprem boa parte disso.

### 3. Ativar o site
**Settings → Pages → Build and deployment → Source: Deploy from a branch → Branch: `main` / pasta `/docs`.**
O endereço fica no formato `https://SEU-USUARIO.github.io/monitor-eca-digital/`.

Esse endereço é usado automaticamente nos links do boletim e do feed. Se você usar um domínio próprio,
crie a variável `SITE_URL` em **Settings → Secrets and variables → Actions → aba Variables**.

### 4. Rodar pela primeira vez
**Actions → Atualizar monitor → Run workflow.** Depois disso, a rotina roda sozinha toda sexta-feira
às 07:17 (horário de Brasília). Para mudar o dia ou o horário, edite a linha `cron` em
`.github/workflows/atualizar.yml` (o horário é em UTC: 10:17 UTC = 07:17 em Brasília; o último número é o
dia da semana, 5 = sexta).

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

## Custos

- **Hospedagem, varredura e curadoria:** grátis (GitHub Pages e GitHub Actions em repositório público).
- **Tradução:** grátis (DeepL API Free, até 500 mil caracteres por mês).
- **IA (opcional):** o modelo padrão é o **Claude Haiku 5.5** (US$ 0,10 por milhão de tokens de entrada e US$ 0,50 por milhão
de saída). Estimativa: **menos de US$ 0,001 por item**. Com algumas centenas de itens novos por semana, o gasto fica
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
export DEEPL_API_KEY=...         # opcional
python -m monitor --sem-email    # ou --sem-ia / --sem-traducao
python -m unittest -v            # testes
```

## Estrutura

```
config/sources.yaml        fontes e palavras-chave
monitor/fetch.py           coleta (Google News, RSS, API da Câmara)
monitor/classify.py        classificação e resumos com Claude
monitor/outputs.py         CSV, RSS, boletins e e-mail
monitor/translate.py       tradução com DeepL
monitor/curadoria.py       formulários e revisão por issues do GitHub
config/ocultos.json        itens removidos pela equipe
.github/ISSUE_TEMPLATE/    formulários Adicionar e Remover
monitor/__main__.py        orquestração
docs/                      site (GitHub Pages) e dados publicados
.github/workflows/         varredura semanal e curadoria
```
