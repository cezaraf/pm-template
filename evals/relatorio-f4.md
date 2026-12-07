# Relatório Oficial de Avaliação de Agentes — Fase F4 (`critico-okrs` e `curador-portfolio`, Consolidado v1.0)

- **Harness oficial consolidado:** `codex-cli` (`codex-cli 0.174.0`) via `evals/executar_llm.py`
- **Modelo explicitamente declarado:** `gpt-6.2-sol` (`effort=medium`)
- **Isolamento mecânico verificado:** `cwd` temporário vazio (`/tmp/pm-eval-iso-*`) + `--ephemeral` + `--ignore-user-config` + `--ignore-rules` + `--sandbox read-only` + **asserção mecânica de `0` tool calls / `0` leituras de disco no stream JSONL** (`falhas_transporte_ou_isolamento: 0`).
- **Execuções independentes por ficha:** `3` rodadas (`run-1`, `run-2`, `run-3`, total de **54 avaliações isoladas** na F4)
- **Hash SHA-256 único de `prompts/_comum.md`:** `4ce131a0d860d9c3` (idêntico em todas as 9 fichas da v1.0)
- **Composição do dataset v2 (sem pistas):** 2 fichas × 9 casos = 18 casos (4 defeituosos × 5 defeitos = **20 defeitos P0/P1** por ficha, divididos 10 `dev` + 10 `reservado` holdout; e **5 casos limpos** por ficha, divididos 3 `dev` + 2 `reservado` com distratores realistas). **Zero pistas ou meta-anotações.**
- **Barra obrigatória (`evals/run.py`):** recall P0/P1 ≥ `90.0%` no agregado **E** ≥ `90.0%` isoladamente no holdout `reservado`, precisão P0/P1 ≥ `80.0%`, e falsos positivos P0/P1 em casos limpos = `0.0%`.

## 1. Resultados oficiais consolidados F4 (`evals/run.py`)

| Ficha | Agente | Recall Total | Recall `dev` | Recall `reservado` (holdout) | IC 95% Wilson (`reservado`, n=30) | Precisão P0/P1 | FP Limpos (n=15) | IC 95% Wilson FP | Variância Recall | Hash Agente | Hash Ficha | Hash Gabarito | Status |
| --- | --- | ---: | ---: | ---: | --- | ---: | ---: | --- | ---: | --- | --- | --- | --- |
| `critico-okrs` | `cz-pm-critico` | **100.00%** (60/60) | 100.00% (30/30) | **100.00%** (30/30) | [88.65%, 100.00%] (30/30) | **89.59%** | **0.00%** (0/15) | [0.00%, 20.39%] | `0.0` | `b3ec59dcd0bde78b` | `974fbffda8c6db71` | `158830346c6bd9ad` | **PASS** |
| `curador-portfolio` | `cz-pm-curador` | **91.67%** (55/60) | 90.00% (27/30) | **93.33%** (28/30) | [78.68%, 98.15%] (28/30) | **91.67%** | **0.00%** (0/15) | [0.00%, 20.39%] | `0.000556` | `b90e8b22dfed046a` | `460a21a0d17318d8` | `892d891db1a59a5f` | **PASS** |

## 2. Consolidação geral v1.0 (`codex-cli 0.174.0 × gpt-6.2-sol`, `_comum.md` = `4ce131a0d860d9c3`)

- **Avaliações isoladas totais:** `243` (9 fichas × 9 casos × 3 rodadas independentes; `0` tool calls e `0` falhas de transporte/JSON em todas as 243 execuções).
- **Aprovação oficial:** **`9/9` fichas em `PASS`** no agregado **E** no holdout `reservado` independente (`93.33%` a `100.00%` de recall holdout; `88.28%` a `100.00%` de precisão P0/P1).
- **Falsos positivos em casos limpos (agregado v1.0):** **`0/135` (`0.00%`)**.
- **Transparência de runs anteriores reprovados:** no Run 1 de `codex-cli × gpt-6.2-sol` (antes da inclusão da regra genérica anti-dupla-contagem em `prompts/agentes/curador.md`, motivada exclusivamente pela inspeção de `dev`), `curador-portfolio` obteve `90.00%` recall / `0/15` FP / `79.45%` precisão (FAIL por `0.55` pp abaixo de `80%`). Após a regra genérica em `curador.md` (`b90e8b22dfed046a`, sem alterar `curador-portfolio.md` nem inspecionar o holdout), passou para `91.67%` recall / `93.33%` holdout / `91.67%` precisão / `0/15` FP.
