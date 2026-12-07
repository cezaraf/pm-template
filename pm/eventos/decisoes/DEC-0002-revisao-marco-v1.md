# DEC-0002 — Revisão e Substituição de DEC-0001 (Sinal Vermelho no Marco M-001)

- **Substitui:** `pm/eventos/decisoes/DEC-0001-dogfooding-marco-v1.md` (mantido imutável por política append-only).
- **Data da decisão:** 2026-12-06
- **Fonte ancorada:** `pm/publicado/snapshot.json` (`gerado_em: 2026-12-06T18:00:00Z`, `seed: 42`).
  - `saude_geral`: `vermelho`
  - `cockpit.fluxo_eficiencia`: `amarelo`
  - `cockpit.prontidao_marco`: `vermelho`
  - `cockpit.qualidade`: `verde`
  - `forecast_resumo.metodo`: `beta_pert` | `p50_semanas`: `1.9` | `p85_semanas`: `2.07` | `p95_semanas`: `2.18`
  - Marco `M-001` (`pm/estado/projeto.json`): `data_alvo = 2026-12-20`
- **Decisor humano:** `[A CONFIRMAR por cezar na revisão final de release]` (Nota: o revisor adversarial Claude Opus apontou o sinal vermelho em `M-001`, mas nunca é co-decisor; apenas o Product Owner humano decide aceitar o risco ou rebaselinar o marco).
- **Posição proposta enquanto aguarda confirmação do PO:** manter `R-003` ativo em `pm/estado/raid/R-003.json` monitorando o P85 no fechamento da F2b; caso permaneça acima do marco após F2b, abrir evento formal de rebaseline.
- **Motivo da correção sobre DEC-0001:** corrigir atribuição indevida de co-decisão ao revisor adversarial, remover cálculo manual não ancorado (`~0,5 dia`) e refletir a cor exata `cockpit.fluxo_eficiencia = amarelo` do snapshot `2026-12-06T18:00:00Z`.
