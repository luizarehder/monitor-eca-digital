# Monitor ECA Digital

Monitor bilíngue (português e inglês) de notícias, normas, decisões e materiais sobre o **ECA Digital**
(Lei nº 15.211/2025) e a proteção de crianças e adolescentes no ambiente digital, no Brasil e no exterior.

**Site:** https://monitorecadigital.com.br · **em inglês:** https://monitorecadigital.com.br/?lang=en (o endereço antigo, luizarehder.github.io/monitor-eca-digital, redireciona para o novo)

## Como funciona

**Todos os dias (07:17, horário de Brasília)**, uma rotina no GitHub Actions coleta, classifica, traduz e publica. **Na sexta**, a mesma rotina também gera o relatório semanal e abre a issue de revisão com tudo o que entrou nos últimos 7 dias. Passo a passo:

1. **Coleta** itens de cerca de 20 fontes: buscas temáticas no Google News (imprensa, gov.br, Agência
   Câmara e Agência Senado, tribunais, MP, Senacon, sociedade civil), a API de Dados Abertos da Câmara e
   fontes internacionais (Reino Unido, UE, EUA, Austrália, América Latina, organismos multilaterais).
2. **Remove duplicatas** e tudo o que a equipe já tirou do monitor antes.
3. **Classifica com IA** (Claude, pago por uso): tipo de conteúdo, **impacto prático na aplicação do ECA Digital**
   (0 a 5), jurisdição, temas, resumo e "impacto prático". Decisões judiciais, guias e resoluções da ANPD e
   sanções recebem 5; consultas públicas, PLs aprovados e abertura de fiscalização, 4.
3b. **Lê as notícias completas** dos itens de impacto 3 a 5 (troca o link do Google News pelo endereço real, extrai
   o texto e refaz o resumo de forma mais objetiva). Notícias com paywall ganham a etiqueta "requer assinatura" e
   mantêm o link. O texto lido não é salvo nem publicado; limite de 150 leituras por execução (`MAX_LEITURAS`).
   Para marcar outro veículo como pago, inclua o domínio em `DOMINIOS_ASSINATURA`, em `monitor/leitura.py`.
4. **Traduz** títulos e resumos para o inglês com o Claude Haiku (DeepL como reserva), e os títulos estrangeiros para o português.
5. **Gera o relatório semanal, que é privado**: os itens de impacto 4 e 5 da semana (mais os adicionados pela
   equipe), agrupados por tipo, com um panorama escrito pela IA, em PT e EN. Ele **não vai para o site nem para o
   repositório** (que são públicos): é enviado por e-mail, com PDF, Markdown e HTML anexados, só para os endereços
   cadastrados no secret `RELATORIO_PARA`. No repositório fica apenas o registro das datas (`config/relatorios.json`).
6. **Publica** o site, a planilha CSV, o JSON e os feeds RSS (português e inglês).
7. **Abre uma issue de revisão** listando os itens novos. Você recebe um aviso do GitHub por e-mail.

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

### 2. Tradução para o inglês
A tradução usa o **Claude Haiku** (a mesma chave da IA, item 2b), por uns centavos de dólar por mês. O DeepL
continua disponível como reserva: se o Claude falhar, a rotina usa o DeepL quando houver o secret `DEEPL_API_KEY`.
Para voltar a usar o DeepL como padrão, crie a variável `TRADUTOR` = `deepl` (Settings → Secrets and variables →
Actions → aba Variables). Observação: o plano gratuito atual do DeepL (API Developer) tem 1 milhão de caracteres
no total, sem renovação mensal.

#### Configurar o DeepL (opcional, reserva)
1. Crie uma conta no plano **DeepL API Free** em <https://www.deepl.com/pro-api> (o cadastro pode pedir um
   cartão para verificação; o plano gratuito não cobra) e copie a **chave de autenticação**, que termina em `:fx`.
2. No repositório: **Settings → Secrets and variables → Actions → New repository secret**
   - Nome: `DEEPL_API_KEY` · Valor: a chave.

O plano gratuito traduz 500 mil caracteres por mês. Só títulos e resumos são traduzidos, uma única vez
por item: a base inicial inteira usa cerca de 20 mil caracteres, e uma semana típica bem menos. Há um teto
de segurança de 100 mil caracteres por execução (variável `MAX_CARACTERES_TRADUCAO`).
Sem a chave, o site funciona normalmente, só que a versão em inglês mostra os títulos originais.

### 2b. Classificação, resumos e relatório com IA (Claude)
1. Crie uma conta em <https://console.anthropic.com>, adicione créditos (o mínimo já dura muitos meses) e,
   defina um limite mensal de gastos nas configurações da conta.
2. Em **API keys**, gere uma chave e crie o secret `ANTHROPIC_API_KEY` no repositório.

Sem essa chave, o monitor continua coletando e traduzindo, e as abas usam uma classificação aproximada pela
fonte, mas não há impacto, resumos nem panorama no relatório.

### 3. Ativar o site
**Settings → Pages → Build and deployment → Source: Deploy from a branch → Branch: `main` / pasta `/docs`.**
O endereço fica no formato `https://SEU-USUARIO.github.io/monitor-eca-digital/`.

Esse endereço é usado automaticamente nos links do boletim e do feed. Se você usar um domínio próprio,
crie a variável `SITE_URL` em **Settings → Secrets and variables → Actions → aba Variables**.

### 4. Rodar pela primeira vez
**Actions → Atualizar monitor → Run workflow** (marque "Gerar o relatório semanal" para testar o relatório). Depois disso, a rotina roda sozinha toda sexta-feira
às 07:17 (horário de Brasília). Para mudar o dia ou o horário, edite a linha `cron` em
`.github/workflows/atualizar.yml` (o horário é em UTC: 10:17 UTC = 07:17 em Brasília; o último número é o
dia da semana, 5 = sexta).

### 5. E-mail do relatório semanal (necessário para receber o relatório)
O relatório sai por e-mail a partir de uma conta Gmail. O ideal é uma conta só para isso (por exemplo,
`monitor.ecadigital@gmail.com`), com verificação em duas etapas ativada.

1. Na conta Gmail, crie uma **senha de app** em <https://myaccount.google.com/apppasswords> (é uma senha de 16
   letras, diferente da senha normal; ela só aparece com a verificação em duas etapas ligada).
2. Crie estes *secrets* no repositório (o mesmo lugar das chaves do DeepL e do Claude):

| Secret | O que colocar |
|---|---|
| `SMTP_HOST` | `smtp.gmail.com` |
| `SMTP_PORT` | `587` |
| `SMTP_USER` | o endereço Gmail que envia |
| `SMTP_PASSWORD` | a senha de app |
| `RELATORIO_PARA` | quem recebe **em português**, separados por vírgula (vão em cópia oculta) |
| `RELATORIO_PARA_EN` | opcional; quem recebe **em inglês** |
| `RELATORIO_DE` | opcional; padrão = `SMTP_USER` |

**Lista em repositório privado (recomendado).** Em vez de manter os e-mails nos secrets, a lista pode ficar no
arquivo `destinatarios.txt` do repositório **privado** `monitor-eca-digital-destinatarios`, com as seções `[pt]` e
`[en]`, um e-mail por linha (`#` começa um comentário). A rotina baixa esse arquivo a cada envio usando o secret
`DESTINATARIOS_TOKEN` (token *fine-grained* só com leitura de *Contents* desse repositório). Os endereços nunca vão
para os registros da rotina nem para este repositório público. Arquivo e secrets se somam.

O **Boletim ECA Digital** vai no corpo do e-mail e, no mesmo visual, em PDF anexado; cada lista recebe o e-mail e o PDF da sua língua.
Para incluir ou tirar alguém da lista, edite o secret `RELATORIO_PARA` (ou `RELATORIO_PARA_EN`) (Settings → Secrets and variables →
Actions → lápis). Se o e-mail não estiver configurado ou falhar, a coleta é salva normalmente, mas a execução
fica **vermelha** na aba Actions, com a explicação.

## Ajustes do dia a dia

- **Fontes e buscas**: edite `config/sources.yaml` direto no GitHub (ícone de lápis). Cada busca do Google
  News aceita `site:`, `OR` e aspas. Para pausar uma fonte, use `ativo: false`.
- **A aba "Sobre e dados"** do site mostra quais fontes falharam na última execução.
- **Variáveis opcionais** (Settings → Variables): `CLAUDE_MODEL` (padrão `claude-haiku-5-5`, o modelo mais
  barato; para classificação mais refinada, use `claude-sonnet-5-5` ou `claude-opus-5-5`), `MIN_RELEVANCIA` (padrão `2`; o feed RSS traz impacto 3+), `MIN_RELEVANCIA_RELATORIO` (padrão `4`, corte do relatório) e `MAX_CLASSIFICAR` (padrão `500` itens por execução).

## Custos

- **Hospedagem, varredura e curadoria:** grátis (GitHub Pages e GitHub Actions em repositório público).
- **Tradução:** Claude Haiku, centavos de dólar por mês (DeepL como reserva).
- **IA:** a classificação e os resumos usam o **Claude Haiku 5.5** (US$ 0,10 por milhão de tokens de entrada e
  US$ 0,50 de saída), menos de US$ 0,001 por item: algumas centenas de itens por semana ficam **abaixo de US$ 1 por
  mês**. O panorama do relatório, uma chamada por semana, usa o **Claude Sonnet 5.5** e custa alguns centavos.
  Para classificar tudo com o Sonnet (mais preciso), crie a variável `CLAUDE_MODEL` = `claude-sonnet-5-5`: o custo
  sobe cerca de 20 vezes e continua na casa de poucos dólares por mês. Defina um limite mensal de gastos no Console.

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
monitor/relatorio.py       relatório semanal privado (Markdown, HTML e PDF, PT e EN, por e-mail)
config/ocultos.json        itens removidos pela equipe
.github/ISSUE_TEMPLATE/    formulários Adicionar e Remover
monitor/__main__.py        orquestração
docs/                      site (GitHub Pages) e dados publicados
.github/workflows/         varredura diária (relatório e revisão às sextas) e curadoria
```

## Histórico e Biblioteca

- **Histórico:** os marcos do ECA Digital desde o PL 2.628/2022 ficam em `config/historico.yaml`. Cada entrada vira um item marcado como "Histórico" e aparece na aba **Linha do tempo**, em ordem cronológica. Para incluir um marco, acrescente uma entrada no arquivo; a varredura seguinte aplica a mudança (ou rode `python -m monitor.historico`).
- **Biblioteca:** o levantamento bibliográfico aparece na seção **Biblioteca** do site, a partir de `docs/data/biblioteca.json`. Para atualizar com uma nova versão da planilha: `pip install openpyxl` e `python -m monitor.biblioteca caminho/da/planilha.xlsx`.

> Ao mudar `docs/style.css` ou `docs/app.js`, troque o `?v=` correspondente no `docs/index.html` para os navegadores não usarem a versão antiga em cache.
>
> Os textos da aba **Sobre e dados** (português e inglês) ficam no próprio `docs/index.html`, na seção `view-sobre`.
