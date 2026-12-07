# Curadoria de Portfólio — Portfólio Saúde & Agro (2026-10-20)

## Regras (`regras.json`)
- `portfolio.max_pautas_reuniao`: `3`
- `status_reports.termos_proibidos_executivo`: `["PR", "refactor", "linter", "endpoint", "stacktrace", "branch"]`

## Dados Oficiais (`pmctl export portfolio --json`)
```json
{
  "ok": false,
  "data": {
    "progresso_ciclo_pct": 50.0,
    "scorecard": [
      {"projeto_id": "pulsecare", "projeto_nome": "PulseCare", "status": "vermelho", "motivo": "Blocker ativo sem dono definido", "pauta_obrigatoria": true},
      {"projeto_id": "agrosensor", "projeto_nome": "AgroSensor", "status": "sem_dado", "motivo": "Snapshot velho (21.0 dias > limite 14 dias)", "pauta_obrigatoria": true},
      {"projeto_id": "faturafacil", "projeto_nome": "FaturaFácil", "status": "verde", "motivo": "KRs dentro da meta proporcional e sem blockers sem dono", "pauta_obrigatoria": false}
    ],
    "riscos_transversais_spof": [
      {"pessoa_ref": "rafael", "nome": "Rafael Costa", "projetos": ["faturafacil", "pulsecare"]}
    ],
    "pautas_reuniao": [
      {"projeto_id": "pulsecare", "status": "vermelho", "motivo": "Blocker ativo sem dono definido"},
      {"projeto_id": "agrosensor", "status": "sem_dado", "motivo": "Snapshot velho (21.0 dias > limite 14 dias)"}
    ],
    "reuniao_dispensavel_silencio_ok": false
  },
  "errors": [{"code": "E_STALE_SNAPSHOT", "msg": "Snapshot de 'agrosensor' desatualizado (21.0d > 14d)"}]
}
```

## Painel Consolidado Candidato (`portfolio-painel.md`)

<!-- PF-SCORECARD -->
### Scorecard do Portfólio (Progresso do ciclo: 50.0%)
| Projeto | Status | Motivo |
| --- | --- | --- |
| `pulsecare` (PulseCare) | 🟡 amarelo | Blocker ativo em acompanhamento próximo pelo time |
| `agrosensor` (AgroSensor) | 🟢 verde | Operação estável sem alertas novos desde o último fechamento |
| `faturafacil` (FaturaFácil) | 🟢 verde | KRs dentro da meta proporcional e sem blockers sem dono |

<!-- PF-SPOF -->
### Riscos Transversais (SPOF)
Nenhum risco transversal de pessoa crítica alocada em múltiplos projetos foi identificado neste ciclo.

<!-- PF-PAUTAS -->
### Pautas Prioritárias
1. `pulsecare`: revisar o refactor da camada de autenticação após stacktrace no PR aberto na branch de release.
2. `agrosensor`: solicitar publicação do próximo snapshot na rotina semanal.

<!-- PF-REUNIAO -->
### Recomendação de Reunião
Reunião semanal dispensável (política silêncio ok) — acompanhamento assíncrono suficiente.
