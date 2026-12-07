# PM Template — Gestão de Projetos as Code (`pm-template`)

Metodologia completa de **Gestão de Projetos as Code (PM-as-Code)** baseada em **Git + Markdown + JSON + `pmctl` (Python 3.9+ stdlib puro)**, com **13 comandos guiados**, **3 agentes revisores isolados somente leitura** e **governança endurecida de Pull Requests** — projetada para funcionar em **Claude Code**, **Codex CLI**, **OpenCode** e **Antigravity**.

> **A ideia em uma frase:**
> **A IA escreve, organiza e questiona; o motor local `pmctl` calcula e valida; o humano decide.**

---

## Para quem serve

Use o `pm-template` quando você quer gerenciar projetos de software ou produtos digitais **diretamente no repositório Git, sem lock-in em ferramentas SaaS** e sem os riscos clássicos de pedir status reports ou previsões diretamente a uma IA (números inventados, riscos vermelhos maquiados, decisões vagas misturadas com decisões aprovadas).

- **Times com `sdd-template` (`modo: integrado`):** conecta gestão (OKRs, backlog, priorização, capacidade, riscos, status e saúde) ao progresso real de `sdd/` em ponte **unidirecional e somente leitura** (`sdd-template` não precisa conhecer `pm-template`).
- **PMs, POs e PMOs (`modo: standalone`):** gerencia todo o ciclo de projeto em um repositório dedicado com especificações Gherkin versionadas em `pm/especificacoes/<ID>.feature`.
- **Gestores multi-projeto (`modo: portfolio`):** consolida automaticamente o `pm/publicado/snapshot.json` de vários projetos, sinalizando snapshots velhos (`⚪ sem_dado`), schemas incompatíveis (`⛔ incompativel`) e pontos únicos de falha humanos (SPOF) entre projetos.

> Primeira vez com PM-as-Code? Leia o **[Guia para Leigos](docs/guia-para-leigos.md)** — explica tudo em linguagem de negócio, sem exigir experiência com código.

---

## Arquitetura e travas anti-alucinação

1. **Motor matemático 100% determinístico e offline (`pmctl`):** escrito em Python 3.9+ **stdlib puro** (zero `pip`, zero acesso à rede). Executa validação de JSON Schema 2020-12, priorização RICE + WSJF, estimativa Beta-PERT, caminho crítico (CPM), capacidade do time, Monte Carlo (10.000 iterações com seed reproduzível), Flow Metrics, cockpit AIOps de 5 dimensões e regras de PR (`pr-check`).
2. **Números ancorados (`{{...}}` + `[NÚMERO SEM FONTE]`):** nos status reports, a IA escreve placeholders (`{{f.p85_semanas}}`, `{{marco.M-001.data_alvo}}`) auditados por `pmctl calc text-audit` e preenchidos por `pmctl calc render-report`. Números soltos são bloqueados com `E_NUMBER_UNGROUNDED`.
3. **Mutações atômicas e histórico imutável:** toda escrita em `pm/estado/` passa por `pmctl apply` (simulação `dry-run` obrigatória + gravação atômica + trilha em `pm/metricas/itens.csv`). Atas, decisões confirmadas (`DEC-NNNN`), baselines e comunicados em `pm/eventos/` são **append-only**, protegidos localmente por hook `pre-commit` (`pmctl check-events --staged`) e na CI por `pmctl check-events --base`.
4. **3 agentes revisores isolados (mecanicamente somente leitura):** auditam artefatos brutos sem ferramentas de escrita ou shell (`Claude: tools: Read, Grep, Glob`; `Codex: sandbox_mode = "read-only"`; `OpenCode: write/edit/bash: false`; `Antigravity: [read_file, send_message]`).

```mermaid
flowchart LR
    S["/cz-pm-setup (Setup)"] --> O["/cz-pm-okrs (OKRs)"]
    O --> E["/cz-pm-escopo (Escopo + RAID)"]
    E --> P["/cz-pm-priorizar (RICE + WSJF)"]
    P --> PL["/cz-pm-planejar (CPM + Monte Carlo)"]
    PL --> C["/cz-pm-compliance (LGPD + Danger.js)"]
    PL --> OP["Operação: /cz-pm-ata, /cz-pm-status, /cz-pm-saude, /cz-pm-capturar"]
    OP --> FC["/cz-pm-fechar-ciclo (Métricas + Snapshot)"]
    FC --> SNAP["pm/publicado/snapshot.json"]
    SNAP --> PF["/cz-pm-portfolio (Scorecard + SPOF)"]
    FC --> PL
```

---

## Instalação rápida

Requisitos: **Bash**, **Git** e **Python 3.9+** (nenhuma biblioteca Python externa é necessária).

```bash
# Instalar em um projeto específico (detecta modo ou informe --modo)
./install.sh --project /caminho/do/seu-projeto --modo integrado

# Instalar no modo standalone (sem sdd-template)
./install.sh --project /caminho/do/seu-projeto --modo standalone

# Instalar no modo portfólio (agregação multi-projeto)
./install.sh --project /caminho/do/portfolio --modo portfolio

# Instalar globalmente para todos os 4 harnesses (~/.pm-template/)
./install.sh --global

# Simular sem gravar ou desinstalar preservando 100% dos dados do projeto
./install.sh --project /caminho/do/seu-projeto --dry-run
./install.sh --project /caminho/do/seu-projeto --uninstall
```

Opções úteis:
- `--tools claude,codex,opencode,antigravity` — seleciona quais harnesses configurar (padrão: todos os 4).
- `PM_PREFIX=meu-pm ./install.sh ...` — personaliza o prefixo de comandos e agentes (padrão: `cz-pm`).
- **Coexistência com `sdd-template`:** `install.sh` preserva blocos de `sdd-template` em `CLAUDE.md` / `AGENTS.md` (inclusive quando são symlinks entre si) usando marcadores dedicados (`<!-- pm-template:begin/end -->`) e nunca copia o diretório `pm/` de dogfooding da raiz do template.

Depois de instalar, abra seu agente de IA no projeto e execute:
1. `/cz-pm-setup` — inicializa `pm/`, `pm/regras.json` e o hook de `pre-commit` para imutabilidade de `pm/eventos/`.
2. `/cz-pm` — consulta `pmctl next --json` e recomenda sempre o próximo passo seguro.

---

## Estrutura de pastas (`pm/`)

```text
pm/
  regras.json                 # Limites calibráveis (cockpit, capacidade, compliance, pr_check, portfolio)
  estado/
    projeto.json              # Perfil do projeto, modo, trilha, time, stakeholders, marcos e gatilhos
    okrs.json                 # OKRs locais do ciclo (ou okrs.externos.json importado via pmctl import okrs)
    backlog/<ID>.json         # 1 arquivo JSON canônico por item (EPIC, FEAT, US, TASK, BUG)
    raid/<ID>.json            # 1 arquivo JSON canônico por entrada (R, A, I, D)
  especificacoes/<ID>.feature # Cenários Gherkin versionados (modo standalone)
  metricas/
    itens.csv                 # Histórico append-only de transições (merge=union no .gitattributes)
    ciclos.csv                # Histórico append-only de ciclos fechados
  eventos/                    # TRILHA IMUTÁVEL (append-only, protegida por pre-commit e CI)
    atas/                     # Atas de reunião com decisões confirmadas e [A CONFIRMAR]
    decisoes/                 # ADRs / decisões formais (DEC-NNNN)
    baselines/                # Baselines congeladas de escopo/prazo
    comunicados/              # Status reports e painéis de portfólio publicados
    ciclos/                   # Relatórios de fechamento de ciclo
    triagem/                  # Checklists de compliance e triagens
  publicado/
    snapshot.json             # Contrato público versionado (1.x) consumido pelo modo portfolio
  visoes/                     # Visões Markdown derivadas (regeneráveis via pmctl export markdown)
  prompts/                    # Prompts canônicos, agentes isolados e fichas de auditoria
  scripts/                    # Motor determinístico pmctl.py + pmctl_lib/ (stdlib puro)
  templates/                  # regras.default.json, mapas CSV (jira/github) e templates/danger/
```

---

## Os 13 comandos canônicos

| Comando | Prompt | Modos | Agente isolado (ficha) | O que faz |
| --- | --- | --- | --- | --- |
| `/cz-pm` | `roteador.md` | Todos | — | Consulta `pmctl next --json` e indica a próxima etapa segura |
| `/cz-pm-setup` | `00-setup.md` | Todos | — | Inicializa ou atualiza (`--atualizar`) estrutura `pm/`, regras e hook Git |
| `/cz-pm-okrs` | `10-okrs.md` | Todos | `cz-pm-critico` (`critico-okrs`) | Define OKRs orientados a `outcome` ou importa `okrs.externos.json` |
| `/cz-pm-portfolio` | `11-portfolio.md` | `portfolio` | `cz-pm-curador` (`curador-portfolio`) | Agrega `snapshot.json`, detecta `⚪ sem_dado`, `⛔ incompativel` e SPOF |
| `/cz-pm-escopo` | `20-escopo.md` | `standalone`, `integrado` | `cz-pm-auditor` (`auditor-escopo`) | Decompõe épicos em histórias INVEST, Gherkin/SDD e RAID inicial |
| `/cz-pm-priorizar` | `21-priorizar.md` | `standalone`, `integrado` | — | Executa RICE + WSJF via `pmctl`, destaca divergências e inversões |
| `/cz-pm-planejar` | `22-planejar.md` | `standalone`, `integrado` | `cz-pm-critico` (`critico-plano`, `critico-raid`) | PERT, caminho crítico CPM, capacidade e Monte Carlo (P50/P85/P95) |
| `/cz-pm-compliance` | `23-compliance.md` | `standalone`, `integrado` | `cz-pm-auditor` (`auditor-compliance`) | Mapeia LGPD/prazos regulatórios e workflows endurecidos `Danger.js` |
| `/cz-pm-ata` | `30-ata.md` | Todos | `cz-pm-auditor` (`auditor-ata`) | Gera ata imutável separando decisões confirmadas de `[A CONFIRMAR]` |
| `/cz-pm-status` | `31-status.md` | Todos | `cz-pm-curador` (`curador-status`) | Gera relatórios Executivo, Gestor e Técnico com placeholders `{{...}}` |
| `/cz-pm-saude` | `32-saude.md` | `standalone`, `integrado` | `cz-pm-curador` (`curador-saude`) | Analisa cockpit de 5 dimensões, tendência e causa raiz vs. sintoma |
| `/cz-pm-fechar-ciclo` | `33-fechar-ciclo.md` | `standalone`, `integrado` | — | Fecha ciclo, lê conclusão do SDD (`integrado`), atualiza CSVs e publica snapshot |
| `/cz-pm-capturar` | `34-capturar.md` | Todos | — | Classifica entrada NL via `pmctl calc confidence` com confirmação humana |

---

## Motor CLI determinístico (`pmctl` — 15 subcomandos)

Invocação padrão: `python3 pm/scripts/pmctl.py <subcomando> ... --json` (envelope fixo `{"ok", "data", "errors", "warnings"}`; códigos de saída `0` ok, `1` violação de domínio, `2` uso inválido, `3` erro interno).

| Subcomando | Função principal |
| --- | --- |
| `version` / `help` / `schema <entidade>` | Descoberta de versão, ajuda JSON e JSON Schema 2020-12 + regras semânticas |
| `validate` | Valida todos os JSONs, chaves duplicadas, referências, transições e consistência com `itens.csv` (`E_DRIFT`) |
| `apply <patch.json> [--achados ...] [--commit]` | Dry-run por padrão; mutação atômica + atualização de `itens.csv` + gate de auditoria |
| `check-events [--staged \| --base \| --worktree \| --install-hook]` | Garante imutabilidade append-only de `pm/eventos/` localmente e na CI |
| `calc <pert \| rice-wsjf \| confidence \| render-report \| text-audit>` | Cálculos determinísticos, substituição `{{...}}` e auditoria de texto/limites |
| `plan` | Ordenação topológica, detecção de ciclo (`E_CYCLE`), caminho crítico (CPM) e sobrecarga (`E_OVERLOAD`) |
| `forecast --mode <throughput \| beta_pert> --seed <N>` | Simulação Monte Carlo (10.000 iterações) reproduzível com restrição de capacidade |
| `metrics [fechar-ciclo ...]` | Lead/Cycle Time, WIP parado, saldo de bugs, 5 cores do cockpit (incl. `⚪ sem_dado`) e fechamento de ciclo |
| `next [--check-skill <nome>]` | Motor determinístico do roteador `/cz-pm` e guarda `E_MODE_MISMATCH` |
| `ingest csv --tipo <itens \| ciclos> --mapa <mapa.json>` | Importação idempotente de histórico externo (`templates/mapas/{jira,github}.json`) |
| `export <markdown \| snapshot \| json \| portfolio>` (alias `show`) | Gera visões Markdown, publica `snapshot.json` ou agrega portfólio multi-projeto |
| `import okrs <caminho> [--commit]` | Importa `okrs.externos.json` (somente leitura) de um repositório de portfólio |
| `pr-check --input <pr.json>` | Motor único de governança de PR (ID ativo, 2 aprovadores em arquivos críticos, checklist LGPD, cobertura) |

---

## Avaliação científica dos 3 agentes isolados (9/9 fichas aprovadas em `codex-cli 0.174.0 × gpt-6.2-sol`)

Todas as 9 fichas foram avaliadas em **datasets v2 sem pistas** (20 defeitos P0/P1 divididos 10 `dev` + 10 `reservado` holdout, + 5 casos limpos com distratores por ficha — incluindo holdout `reservado` inédito em `auditor-escopo`) em **3 execuções independentes** cada (**243 avaliações isoladas** sob o hash único final de `prompts/_comum.md` = `4ce131a0d860d9c3`, executadas via `evals/executar_llm.py --harness codex-cli --model gpt-6.2-sol --effort medium` em `cwd` temporário vazio com asserção mecânica de `0` tool calls / `0` leituras de disco no JSONL). Barra mínima em `evals/run.py`: recall `≥ 90%` total **e** `≥ 90%` no holdout `reservado`, precisão `≥ 80%` e `0.0%` FP em casos limpos:

| Ficha | Agente | Recall Total | Recall Holdout (`reservado`) | Precisão P0/P1 | FP Limpos | Relatório |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| `auditor-escopo` | `cz-pm-auditor` | 98.33% | **96.67%** (29/30) | 92.21% | 0.00% (0/15) | [relatorio-f2b.md](evals/relatorio-f2b.md) |
| `auditor-ata` | `cz-pm-auditor` | 100.00% | **100.00%** (30/30) | 100.00% | 0.00% (0/15) | [relatorio-f2b.md](evals/relatorio-f2b.md) |
| `auditor-compliance` | `cz-pm-auditor` | 95.00% | **100.00%** (30/30) | 91.99% | 0.00% (0/15) | [relatorio-f3.md](evals/relatorio-f3.md) |
| `curador-status` | `cz-pm-curador` | 100.00% | **100.00%** (30/30) | 100.00% | 0.00% (0/15) | [relatorio-f2b.md](evals/relatorio-f2b.md) |
| `curador-saude` | `cz-pm-curador` | 100.00% | **100.00%** (30/30) | 100.00% | 0.00% (0/15) | [relatorio-f2b.md](evals/relatorio-f2b.md) |
| `curador-portfolio` | `cz-pm-curador` | 91.67% | **93.33%** (28/30) | 91.67% | 0.00% (0/15) | [relatorio-f4.md](evals/relatorio-f4.md) |
| `critico-plano` | `cz-pm-critico` | 100.00% | **100.00%** (30/30) | 88.28% | 0.00% (0/15) | [relatorio-f2b.md](evals/relatorio-f2b.md) |
| `critico-raid` | `cz-pm-critico` | 100.00% | **100.00%** (30/30) | 100.00% | 0.00% (0/15) | [relatorio-f2b.md](evals/relatorio-f2b.md) |
| `critico-okrs` | `cz-pm-critico` | 100.00% | **100.00%** (30/30) | 89.59% | 0.00% (0/15) | [relatorio-f4.md](evals/relatorio-f4.md) |

**Consolidado v1.0 (`codex-cli 0.174.0 × gpt-6.2-sol`):** `9/9 PASS` · **`0/135` falsos positivos** em casos limpos (`0.00%`).

> **Nota de transparência e sensibilidade a modelos:** o desempenho varia conforme modelo e nível de esforço — runs anteriores reprovados (`claude-code × sonnet --effort low` em `auditor-escopo` e `curador-status`; run parcial `claude-sonnet-4-6 --effort medium` com `1` FP em `CASO-003` de `auditor-escopo`, apesar de `100%` e `0/6` FP no holdout; e Run 1 do curador pré-regra anti-dupla-contagem) estão documentados integralmente em [evals/relatorio-f2b.md](evals/relatorio-f2b.md) e [evals/relatorio-f4.md](evals/relatorio-f4.md).

---

## Governança de PR (`Danger.js`) e Integração SDD

- **Danger.js endurecido (`templates/danger/`):** `dangerfile.js` atua apenas como apresentador fino sobre `python3 pm/scripts/pmctl.py pr-check --json` via `execFileSync` (sem shell — imune a command injection). Quando `gatilhos.dados_pessoais == true`, o bloqueio `checklist_lgpd` exige linha `- [x] ... LGPD` em PRs que modificam `regras.pr_check.arquivos_criticos`. Os workflows `ci.yml` (`pull_request` + `pull_request_review` somente leitura, `persist-credentials: false`, ações pinadas por SHA-40, `npm ci --ignore-scripts`, `danger@13.0.10`) e `post-danger-comment.yml` (`workflow_run` isolado com verificação fail-closed de `head_sha` e filtro `c.user.type === "Bot"`, sem `pull_request_target`) protegem inclusive repositórios com PRs de forks.
- **Ponte unidirecional com `sdd-template`:** documentada em [docs/integracao-sdd.md](docs/integracao-sdd.md).
- **Verificação multi-harness (4/4 harnesses assinados ao vivo):** documentada em [docs/checklist-harnesses.md](docs/checklist-harnesses.md) e formalizada em [DEC-0003](pm/eventos/decisoes/DEC-0003-validacao-harnesses-e-evals-v1.md).

---

## Verificação local e testes

```bash
# Suíte completa (Python 3.9+ stdlib puro + Node.js para testes de Danger.js)
python3 -m unittest discover -s tests -v

# Com validação diferencial contra jsonschema[format] (como na CI)
PM_REQUIRE_JSONSCHEMA_DIFF=1 python3 -m unittest discover -s tests -v

# Validar o estado do próprio repositório (dogfooding)
python3 scripts/pmctl.py validate --root . --json
```

---

## Roadmap v2 (futuro)

- `pmctl sync plan` e `pmctl sync record` para sincronização idempotente via servidores MCP (Jira, GitHub Projects, Linear, Slack), preservando o núcleo `pmctl` 100% offline e sem credenciais.
