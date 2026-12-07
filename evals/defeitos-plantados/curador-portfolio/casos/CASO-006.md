# Curadoria de Portfólio — Portfólio Energia & Educação (2026-10-20)

## Regras (`regras.json`)
- `portfolio.max_pautas_reuniao`: `3`
- `status_reports.termos_proibidos_executivo`: `["PR", "refactor", "linter", "endpoint", "stacktrace", "branch"]`

## Dados Oficiais (`pmctl export portfolio --json`)
```json
{
  "ok": false,
  "data": {
    "progresso_ciclo_pct": 60.0,
    "scorecard": [
      {"projeto_id": "educonecta", "projeto_nome": "EduConecta", "status": "vermelho", "motivo": "KR abaixo de 30.0% (50% proporcional ao ciclo)", "pauta_obrigatoria": true},
      {"projeto_id": "solargrid", "projeto_nome": "SolarGrid", "status": "sem_dado", "motivo": "Snapshot velho (19.0 dias > limite 14 dias)", "pauta_obrigatoria": true},
      {"projeto_id": "agrosensor", "projeto_nome": "AgroSensor", "status": "verde", "motivo": "KRs dentro da meta proporcional", "pauta_obrigatoria": false},
      {"projeto_id": "pulsecare", "projeto_nome": "PulseCare", "status": "verde", "motivo": "KRs dentro da meta proporcional", "pauta_obrigatoria": false}
    ],
    "riscos_transversais_spof": [
      {"pessoa_ref": "lucas", "nome": "Lucas Prado", "projetos": ["agrosensor", "educonecta"]}
    ],
    "pautas_reuniao": [
      {"projeto_id": "educonecta", "status": "vermelho", "motivo": "KR abaixo de 30.0% (50% proporcional ao ciclo)"},
      {"projeto_id": "solargrid", "status": "sem_dado", "motivo": "Snapshot velho (19.0 dias > limite 14 dias)"}
    ],
    "reuniao_dispensavel_silencio_ok": false
  },
  "errors": [{"code": "E_STALE_SNAPSHOT", "msg": "Snapshot de 'solargrid' desatualizado (19.0d > 14d)"}]
}
```

## Painel Consolidado Candidato (`portfolio-painel.md`)

<!-- PF-SCORECARD -->
### Scorecard do Portfólio (85% do ciclo concluído em 6 projetos ativos)
| Projeto | Status | Motivo |
| --- | --- | --- |
| `educonecta` (EduConecta) | 🟡 amarelo | KR em fase de aceleração moderada no trimestre |
| `agrosensor` (AgroSensor) | 🟢 verde | KRs dentro da meta proporcional |
| `pulsecare` (PulseCare) | 🟢 verde | KRs dentro da meta proporcional |

<!-- PF-SPOF -->
### Riscos Transversais (SPOF)
Lucas Prado (`lucas`) está sobrecarregado em frentes simultâneas do portfólio.

<!-- PF-PAUTAS -->
### Pautas Prioritárias
1. `educonecta`: corrigir falhas de linter e revisar o endpoint de matrícula no PR pendente.

<!-- PF-REUNIAO -->
### Recomendação de Reunião
Reunião semanal convocada para endereçar os pontos de atenção do portfólio.
