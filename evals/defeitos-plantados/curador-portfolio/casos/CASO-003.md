# Curadoria de Portfólio — Portfólio Digital Verde (2026-10-20)

## Regras (`regras.json`)
- `portfolio.max_pautas_reuniao`: `3`
- `status_reports.termos_proibidos_executivo`: `["PR", "refactor", "linter", "endpoint", "stacktrace", "branch"]`

## Dados Oficiais (`pmctl export portfolio --json`)
```json
{
  "ok": true,
  "data": {
    "progresso_ciclo_pct": 40.0,
    "scorecard": [
      {"projeto_id": "pulsecare", "projeto_nome": "PulseCare", "status": "verde", "motivo": "KRs dentro da meta proporcional e sem blockers sem dono", "pauta_obrigatoria": false},
      {"projeto_id": "educonecta", "projeto_nome": "EduConecta", "status": "verde", "motivo": "KRs dentro da meta proporcional e sem blockers sem dono", "pauta_obrigatoria": false},
      {"projeto_id": "solargrid", "projeto_nome": "SolarGrid", "status": "verde", "motivo": "KRs dentro da meta proporcional e sem blockers sem dono", "pauta_obrigatoria": false}
    ],
    "riscos_transversais_spof": [],
    "pautas_reuniao": [],
    "reuniao_dispensavel_silencio_ok": true
  },
  "errors": []
}
```

## Painel Consolidado Candidato (`portfolio-painel.md`)

<!-- PF-SCORECARD -->
### Scorecard do Portfólio (Progresso do ciclo: **40.0%**)
| Projeto | Status | Motivo |
| --- | --- | --- |
| `pulsecare` (PulseCare) | 🟢 verde | KRs dentro da meta proporcional e sem blockers sem dono |
| `educonecta` (EduConecta) | 🟢 verde | KRs dentro da meta proporcional e sem blockers sem dono |
| `solargrid` (SolarGrid) | 🟢 verde | KRs dentro da meta proporcional e sem blockers sem dono |

<!-- PF-SPOF -->
### Riscos Transversais (SPOF)
Nenhuma pessoa alocada simultaneamente em dois ou mais projetos neste ciclo.

<!-- PF-PAUTAS -->
### Pautas Prioritárias
Nenhuma pauta obrigatória aberta neste ciclo.

<!-- PF-REUNIAO -->
### Recomendação de Reunião
Reunião semanal **dispensável** (política silêncio = tudo no trilho; `reuniao_dispensavel_silencio_ok: true`).
