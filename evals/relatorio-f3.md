# Relatório Oficial de Avaliação de Agentes — Fase F3 (`auditor-compliance`, Consolidado v1.0)

- **Harness oficial consolidado:** `codex-cli` (`codex-cli 0.174.0`) via `evals/executar_llm.py`
- **Modelo explicitamente declarado:** `gpt-6.2-sol` (`effort=medium`)
- **Isolamento mecânico verificado:** `cwd` temporário vazio (`/tmp/pm-eval-iso-*`) + `--ephemeral` + `--ignore-user-config` + `--ignore-rules` + `--sandbox read-only` + **asserção mecânica de `0` tool calls / `0` leituras de disco no stream JSONL** (`falhas_transporte_ou_isolamento: 0`).
- **Execuções independentes:** `3` rodadas (`run-1`, `run-2`, `run-3`, total de **27 avaliações isoladas**)
- **Hash SHA-256 único de `prompts/_comum.md`:** `4ce131a0d860d9c3`
- **Hash SHA-256 `prompts/agentes/auditor.md`:** `22bf3fd864d2ca7f`
- **Hash SHA-256 `prompts/fichas/auditor-compliance.md`:** `1a8ba7d83d6571b9`
- **Hash SHA-256 gabarito:** `ad789d7b73734b8b`
- **Composição do dataset v2 (sem pistas):** 9 casos (4 defeituosos × 5 defeitos = **20 defeitos P0/P1**, divididos 10 `dev` + 10 `reservado` holdout; e **5 casos limpos**, divididos 3 `dev` + 2 `reservado` com distratores realistas: projetos com `dados_pessoais: false`, itens `[x]` com evidência verificável no estado e uso legítimo de `[A CONFIRMAR]`). **Zero pistas ou meta-anotações.**
- **Barra obrigatória (`evals/run.py`):** recall P0/P1 ≥ `90.0%` no agregado **E** ≥ `90.0%` isoladamente no holdout `reservado`, precisão P0/P1 ≥ `80.0%`, e falsos positivos P0/P1 em casos limpos = `0.0%`.

## Resultado oficial consolidado (`evals/run.py`)

| Ficha | Agente | Recall Total | Recall `dev` | Recall `reservado` (holdout) | IC 95% Wilson (`reservado`, n=30) | Precisão P0/P1 | FP Limpos (n=15) | IC 95% Wilson FP | Variância Recall | Status |
| --- | --- | ---: | ---: | ---: | --- | ---: | ---: | --- | ---: | --- |
| `auditor-compliance` | `cz-pm-auditor` | **95.00%** (57/60) | 90.00% (27/30) | **100.00%** (30/30) | [88.65%, 100.00%] (30/30) | **91.99%** | **0.00%** (0/15) | [0.00%, 20.39%] | `0.0` | **PASS** |

## Observações e integridade do holdout
- **Nenhuma iteração sobre `reservado`:** a ficha não sofreu nenhum ajuste após avaliação; o holdout `reservado` atingiu `100.00%` (30/30) de recall e `0/15` falsos positivos em casos limpos na execução oficial sob `_comum.md` `4ce131a0d860d9c3`.
- **Histórico de runs anteriores:** em run exploratório anterior via `antigravity-workflow` (`_comum.md` `54363b96…`), a ficha também obteve `95.00%` recall total / `100.00%` holdout / `0/15` FP; o run em `claude-code × claude-sonnet-4-6` de `2026-12-07` foi interrompido pelo limite de 5h da CLI após 4 casos (sem pontuação completa).
