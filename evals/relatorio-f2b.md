# Relatório Oficial de Avaliação de Agentes — Fase F2b (Consolidado v1.0)

- **Harness oficial consolidado:** `codex-cli` (`codex-cli 0.174.0`) via `evals/executar_llm.py`
- **Modelo explicitamente declarado:** `gpt-6.2-sol` (`effort=medium`)
- **Isolamento mecânico verificado:** `cwd` temporário vazio (`/tmp/pm-eval-iso-*`) + `--ephemeral` + `--ignore-user-config` + `--ignore-rules` + `--sandbox read-only` + **asserção mecânica de `0` tool calls / `0` leituras de disco no stream JSONL** (`falhas_transporte_ou_isolamento: 0`). O avaliador não tem acesso ao diretório do repositório nem a `gabarito.json`.
- **Execuções independentes por ficha:** `3` rodadas (`run-1`, `run-2`, `run-3`, total de **162 avaliações isoladas** nas 6 fichas F2b)
- **Hash SHA-256 único de `prompts/_comum.md`:** `4ce131a0d860d9c3` (idêntico em todas as 9 fichas da v1.0)
- **Composição do dataset v2 (sem pistas):** 6 fichas × 9 casos = 54 casos (4 defeituosos × 5 defeitos = **20 defeitos P0/P1** divididos 10 `dev` + 10 `reservado` holdout; e **5 casos limpos** divididos 3 `dev` + 2 `reservado` com distratores realistas).
- **Barra obrigatória (`evals/run.py`):** recall P0/P1 ≥ `90.0%` no agregado **E** ≥ `90.0%` isoladamente no holdout `reservado`, precisão P0/P1 ≥ `80.0%`, e falsos positivos P0/P1 em casos limpos = `0.0%`.

## 1. Resultados oficiais consolidados (`codex-cli 0.174.0 × gpt-6.2-sol`, `_comum.md` = `4ce131a0d860d9c3`)

| Ficha | Agente | Recall Total | Recall `dev` | Recall `reservado` (holdout) | IC 95% Wilson (`reservado`, n=30) | Precisão P0/P1 | FP Limpos (n=15) | IC 95% Wilson FP | Variância Recall | Hash Agente | Hash Ficha | Hash Gabarito | Status |
| --- | --- | ---: | ---: | ---: | --- | ---: | ---: | --- | ---: | --- | --- | --- | --- |
| `auditor-escopo` *(novo holdout)* | `cz-pm-auditor` | 98.33% (59/60) | 100.00% | **96.67%** (29/30) | [83.33%, 99.41%] | 92.21% | 0.00% (0/15) | [0.00%, 20.39%] | `0.000556` | `22bf3fd864d2ca7f` | `ca6707d5dca87547` | `96440fcda72d1546` | **PASS** |
| `auditor-ata` | `cz-pm-auditor` | 100.00% (60/60) | 100.00% | **100.00%** (30/30) | [88.65%, 100.00%] | 100.00% | 0.00% (0/15) | [0.00%, 20.39%] | `0.0` | `22bf3fd864d2ca7f` | `6d4cccca8e36aaf3` | `6d6896aef97865b1` | **PASS** |
| `curador-status` | `cz-pm-curador` | 100.00% (60/60) | 100.00% | **100.00%** (30/30) | [88.65%, 100.00%] | 100.00% | 0.00% (0/15) | [0.00%, 20.39%] | `0.0` | `b90e8b22dfed046a` | `c29d0e0c66f01374` | `9bcdac27e61b213b` | **PASS** |
| `curador-saude` | `cz-pm-curador` | 100.00% (60/60) | 100.00% | **100.00%** (30/30) | [88.65%, 100.00%] | 100.00% | 0.00% (0/15) | [0.00%, 20.39%] | `0.0` | `b90e8b22dfed046a` | `a2f63b195d8a89e7` | `bf03837368487a75` | **PASS** |
| `critico-plano` | `cz-pm-critico` | 100.00% (60/60) | 100.00% | **100.00%** (30/30) | [88.65%, 100.00%] | 88.28% | 0.00% (0/15) | [0.00%, 20.39%] | `0.0` | `b3ec59dcd0bde78b` | `28cc849f0a2b3f29` | `ddb5ba765f6bd997` | **PASS** |
| `critico-raid` | `cz-pm-critico` | 100.00% (60/60) | 100.00% | **100.00%** (30/30) | [88.65%, 100.00%] | 100.00% | 0.00% (0/15) | [0.00%, 20.39%] | `0.0` | `b3ec59dcd0bde78b` | `afd466b9d1b1d70d` | `419a2b208ecb5b77` | **PASS** |

## 2. Histórico completo e transparência de runs anteriores (incluindo reprovações)

Para transparência científica e sensibilidade entre modelos/harnesses, registram-se **todos** os runs históricos relevantes executados durante o desenvolvimento:

1. **Correção de contaminação do holdout original de `auditor-escopo`:** durante o desenvolvimento da F2b, o run inicial `claude-code × sonnet --effort low` (ficha `2da84cf2127d0d80`) reprovou o holdout original de `auditor-escopo` (`83.3%` recall, `78.2%` precisão). Após a adição de regras de precedência na ficha (`ca6707d5dca87547`), o holdout original deixou de ser inédito. Por isso, na revisão v1.0, o conjunto `reservado` de `auditor-escopo` foi **integralmente substituído** por 4 casos inéditos em domínios nunca vistos (`CASO-006..009`: DentalSorriso, LogiGrão, BioHorta, EnergiaSul, todos em estilo Gherkin homogêneo — gabarito `96440fcda72d1546`), **sem alterar a ficha `auditor-escopo.md`**. Esse novo holdout inédito obteve **PASS** na primeira execução em `codex-cli × gpt-6.2-sol` (`96.67%` holdout, `0/15` FP) e `100.00%` (30/30) de recall holdout com `0/6` FP no holdout em `claude-sonnet-4-6`.
2. **Run histórico `claude-code × sonnet --effort low` (F2b inicial, `_comum.md` `11318fe5…`):** reprovou `auditor-escopo` (83.3% holdout) e `curador-status` (sensibilidade ao esforço `low` no mesmo hash `c29d0e0c…`), e teve falhas de transporte em `critico-plano`.
3. **Run parcial `claude-code × claude-sonnet-4-6 --effort medium` (`2026-12-07`, `--tools ""`, `_comum.md` `4ce131a0…`, interrompido por limite de 5h da CLI após 58 inferências):**
   - `auditor-ata`: **PASS** (`96.67%` total, `100.00%` dev, `93.33%` holdout, `90.62%` precisão, `0.00%` FP).
   - `auditor-escopo` (novo holdout inédito): **FAIL** por `1` falso positivo em `CASO-003` (`dev`), apesar de `100.00%` (30/30) de recall e `0/6` FP no novo holdout `reservado` (`total=96.67%`, `prec=85.31%`, `fp=20.0%`).
   - Demais fichas não concluídas nessa janela devido à cota de 5h da CLI.
4. **Run 1 `codex-cli × gpt-6.2-sol` (pré-regra anti-dupla-contagem em `prompts/agentes/curador.md`):** `6/9 PASS` — `curador-status` falhou por `1/15` FP (`fp=6.67%`), `curador-saude` por precisão `77.00%` (`fp=0%`) e `curador-portfolio` por precisão `79.45%` (`fp=0%`). A inspeção **exclusiva do conjunto `dev`** mostrou dupla classificação do mesmo trecho sob duas categorias concorrentes. A inclusão de uma regra genérica anti-dupla-contagem em `prompts/agentes/curador.md` (`b90e8b22dfed046a`, sem tocar nas fichas nem inspecionar o `reservado`) levou as 3 fichas do curador a **PASS** (`100% / 100% / 91.67%`, `0/45` FP).
5. **Verificação ao vivo multi-harness:** **4 de 4 harnesses verificados ao vivo** (`Claude Code 2.1.337`, `Codex CLI 0.174.0`, `OpenCode v2.4.2`, `Antigravity`) — detalhes e assinaturas em `docs/checklist-harnesses.md` e `pm/eventos/decisoes/DEC-0003-validacao-harnesses-e-evals-v1.md`.
