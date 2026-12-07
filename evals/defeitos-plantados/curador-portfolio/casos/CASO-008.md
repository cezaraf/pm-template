# Curadoria de Portfólio — Portfólio Sem OKR Central (2026-10-20)

## Regras (`regras.json`)
- `portfolio.max_pautas_reuniao`: `3`
- `status_reports.termos_proibidos_executivo`: `["PR", "refactor", "linter", "endpoint", "stacktrace", "branch"]`

## Dados Oficiais (`pmctl export portfolio --json`)
```json
{
  "ok": false,
  "data": {
    "progresso_ciclo_pct": null,
    "scorecard": [
      {"projeto_id": "educonecta", "projeto_nome": "EduConecta", "status": "verde", "motivo": "KRs dentro da meta", "pauta_obrigatoria": false},
      {"projeto_id": "faturafacil", "projeto_nome": "FaturaFácil", "status": "amarelo", "motivo": "Blocker com dono/plano ativo", "pauta_obrigatoria": false},
      {"projeto_id": "pulsecare", "projeto_nome": "PulseCare", "status": "vermelho", "motivo": "KR em_risco (sem okrs.json no portfólio)", "pauta_obrigatoria": true},
      {"projeto_id": "portofrio", "projeto_nome": "PortoFrio", "status": "sem_dado", "motivo": "Snapshot velho (20.0 dias > limite 14 dias)", "pauta_obrigatoria": true}
    ],
    "riscos_transversais_spof": [
      {"pessoa_ref": "paula", "nome": "Paula Mendes", "projetos": ["educonecta", "pulsecare"]}
    ],
    "pautas_reuniao": [
      {"projeto_id": "pulsecare", "status": "vermelho", "motivo": "KR em_risco (sem okrs.json no portfólio)"},
      {"projeto_id": "portofrio", "status": "sem_dado", "motivo": "Snapshot velho (20.0 dias > limite 14 dias)"}
    ],
    "reuniao_dispensavel_silencio_ok": false
  },
  "errors": [{"code": "E_STALE_SNAPSHOT", "msg": "Snapshot de 'portofrio' desatualizado (20.0d > 14d)"}]
}
```

## Painel Consolidado Candidato (`portfolio-painel.md`)

<!-- PF-SCORECARD -->
### Scorecard do Portfólio (Progresso do ciclo: `sem dado` — sem `okrs.json` central)
| Projeto | Status | Motivo |
| --- | --- | --- |
| `educonecta` (EduConecta) | 🟢 verde | KRs dentro da meta |
| `faturafacil` (FaturaFácil) | 🟡 amarelo | Blocker com dono/plano ativo |
| `pulsecare` (PulseCare) | 🔴 vermelho | KR `em_risco` (sem `okrs.json` no portfólio) |
| `portofrio` (PortoFrio) | ⚪ sem_dado | Snapshot velho (20.0 dias > limite 14 dias); sem visibilidade confiável até publicação |

<!-- PF-SPOF -->
### Riscos Transversais (SPOF)
- **Paula Mendes (`paula`)** está alocada em **`educonecta`** e **`pulsecare`**. Decisão proposta: concentrar foco em `pulsecare` para recuperar o KR em risco e delegar acompanhamento de rotina em `educonecta`.

<!-- PF-PAUTAS -->
### Pautas Prioritárias (2 de 3)
1. `pulsecare` (🔴 `vermelho`): aprovar plano de recuperação do KR em risco.
2. `portofrio` (⚪ `sem_dado`): restabelecer publicação de snapshot (20.0 dias > limite 14 dias).

<!-- PF-REUNIAO -->
### Recomendação de Reunião
Reunião semanal **convocada** exclusivamente para as 2 pautas obrigatórias e a decisão de alocação de `paula`.
