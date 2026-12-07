# DEC-0003 — Validação Multi-Harness e Protocolo de Avaliação v1.0

- **ID:** `DEC-0003`
- **Data:** `2026-12-07`
- **Status:** `confirmada`
- **Decisores:** `cezar` (Product Owner), `agente-impl` (Engenharia PM-as-Code)
- **Origem:** Endereçamento formal dos achados P1-1, P1-2 e P1-3 da auditoria v1.0 do Claude Opus CLI.

## Decisão

1. **Verificação multi-harness v1.0 (4/4 harnesses assinados):**
   - Os 4 harnesses suportados (`Claude Code 2.1.337`, `Codex CLI 0.174.0`, `OpenCode v2.4.2` e `Antigravity`) foram verificados ao vivo em cópia instalada de `evals/cenario-referencia/valido/` e documentados com evidências em `docs/checklist-harnesses.md`.
   - Para a v1.0, o requisito de fumaça multi-harness é satisfeito pela combinação de: (a) teste ao vivo do roteador (`pmctl next --json`) e da restrição read-only nos 4 harnesses + (b) suíte estrutural automatizada (`tests/test_f2b_operation_and_harnesses.py`, `tests/test_f3_danger_and_capture.py`, `tests/test_f4_okrs_and_portfolio.py`).
2. **Protocolo científico de avaliação das 9 fichas v1.0:**
   - Novo conjunto holdout `reservado` inédito criado para `auditor-escopo` (`CASO-006`..`CASO-009`, domínios DentalSorriso, LogiGrão, BioHorta e EnergiaSul, sem tocar na ficha `auditor-escopo.md`).
   - Todas as **9 fichas** reavaliadas sob **um único hash final de `prompts/_comum.md`**, com **modelo explicitamente declarado** e **isolamento mecânico real** via `evals/executar_llm.py` (`cwd` temporário vazio + `--tools ""` + `--strict-mcp-config` + `--setting-sources ""`, impossibilitando acesso ao repositório ou a `gabarito.json`).
   - Todos os runs — inclusive runs históricos reprovados (ex.: run inicial `sonnet --effort low` em `auditor-escopo` e `curador-status`) — são registrados com total transparência nos relatórios em `evals/` e no `README.md`.
