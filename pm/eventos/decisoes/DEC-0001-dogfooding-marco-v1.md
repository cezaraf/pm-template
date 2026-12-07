# DEC-0001 — Decisão sobre Sinal Vermelho no Marco M-001 (Dogfooding F2a)

- **Data:** 2026-12-06
- **Contexto:** O `pmctl export snapshot` (seed 42) sinalizou `saude_geral: vermelho` (`fluxo_eficiencia` e `prontidao_marco`, com `p85_semanas = 2.07` ultrapassando em ~0,5 dia o marco `M-001` em `2026-12-20`).
- **Decisão confirmada:** Aceitar o risco com mitigação ativa registrada em `R-003` (paralelização das suites de evals da F2b e redução de retrabalho via revisões incrementais no Claude Opus), mantendo a data-alvo `2026-12-20` sob monitoramento no fechamento da F2b.
- **Revisor:** Revisão adversarial F2a (Claude Opus) + Product Owner (`cezar`).
- **Artefatos relacionados:** `pm/estado/raid/R-003.json`, `pm/publicado/snapshot.json`, `pm/especificacoes/US-003.feature`.
