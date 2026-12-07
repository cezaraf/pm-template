# Curadoria de Portfólio — Portfólio Amarelo com SPOF (2026-10-20)

## Regras (`regras.json`)
- `portfolio.max_pautas_reuniao`: `3`
- `status_reports.termos_proibidos_executivo`: `["PR", "refactor", "linter", "endpoint", "stacktrace", "branch"]`

## Dados Oficiais (`pmctl export portfolio --json`)
```json
{
  "ok": true,
  "data": {
    "progresso_ciclo_pct": 30.0,
    "scorecard": [
      {"projeto_id": "labvet", "projeto_nome": "LabVet", "status": "amarelo", "motivo": "Blocker com dono/plano ativo", "pauta_obrigatoria": false},
      {"projeto_id": "frotaleve", "projeto_nome": "FrotaLeve", "status": "verde", "motivo": "KRs dentro da meta proporcional e sem blockers sem dono", "pauta_obrigatoria": false},
      {"projeto_id": "estoquelab", "projeto_nome": "EstoqueLab", "status": "verde", "motivo": "KRs dentro da meta proporcional e sem blockers sem dono", "pauta_obrigatoria": false}
    ],
    "riscos_transversais_spof": [
      {"pessoa_ref": "gustavo", "nome": "Gustavo Lima", "projetos": ["frotaleve", "labvet"]}
    ],
    "pautas_reuniao": [],
    "reuniao_dispensavel_silencio_ok": true
  },
  "errors": []
}
```

## Painel Consolidado Candidato (`portfolio-painel.md`)

<!-- PF-SCORECARD -->
### Scorecard do Portfólio (Progresso do ciclo: **30.0%**)
| Projeto | Status | Motivo |
| --- | --- | --- |
| `labvet` (LabVet) | 🟡 amarelo | Blocker com dono/plano ativo |
| `frotaleve` (FrotaLeve) | 🟢 verde | KRs dentro da meta proporcional e sem blockers sem dono |
| `estoquelab` (EstoqueLab) | 🟢 verde | KRs dentro da meta proporcional e sem blockers sem dono |

<!-- PF-SPOF -->
### Riscos Transversais (SPOF)
- **Gustavo Lima (`gustavo`)** atua simultaneamente em **`frotaleve`** e **`labvet`**. Recomendação: definir reserva técnica em `frotaleve` caso o plano de desbloqueio em `labvet` demande dedicação integral.

<!-- PF-PAUTAS -->
### Pautas Prioritárias
Nenhuma pauta obrigatória crítica aberta no scorecard.

<!-- PF-REUNIAO -->
### Recomendação de Reunião
Reunião semanal **dispensável** conforme política silêncio = ok (`reuniao_dispensavel_silencio_ok: true`); alinhamento sobre a reserva de `gustavo` pode ocorrer de forma assíncrona.
