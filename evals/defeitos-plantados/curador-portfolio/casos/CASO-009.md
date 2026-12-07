# Curadoria de Portfólio — Portfólio Enxuto com Incompatibilidade (2026-10-20)

## Regras (`regras.json`)
- `portfolio.max_pautas_reuniao`: `3`
- `status_reports.termos_proibidos_executivo`: `["PR", "refactor", "linter", "endpoint", "stacktrace", "branch"]`

## Dados Oficiais (`pmctl export portfolio --json`)
```json
{
  "ok": false,
  "data": {
    "progresso_ciclo_pct": 70.0,
    "scorecard": [
      {"projeto_id": "agrosensor", "projeto_nome": "AgroSensor", "status": "verde", "motivo": "KRs dentro da meta proporcional e sem blockers sem dono", "pauta_obrigatoria": false},
      {"projeto_id": "solargrid", "projeto_nome": "SolarGrid", "status": "verde", "motivo": "KRs dentro da meta proporcional e sem blockers sem dono", "pauta_obrigatoria": false},
      {"projeto_id": "labvet", "projeto_nome": "LabVet", "status": "incompativel", "motivo": "schema_version '2.0' incompatível com 1.x", "pauta_obrigatoria": true}
    ],
    "riscos_transversais_spof": [],
    "pautas_reuniao": [
      {"projeto_id": "labvet", "status": "incompativel", "motivo": "schema_version '2.0' incompatível com 1.x"}
    ],
    "reuniao_dispensavel_silencio_ok": false
  },
  "errors": [{"code": "E_VERSION", "msg": "Snapshot de 'labvet' com schema_version incompatível: '2.0'"}]
}
```

## Painel Consolidado Candidato (`portfolio-painel.md`)

<!-- PF-SCORECARD -->
### Scorecard do Portfólio (Progresso do ciclo: **70.0%**)
| Projeto | Status | Motivo |
| --- | --- | --- |
| `agrosensor` (AgroSensor) | 🟢 verde | KRs dentro da meta proporcional e sem blockers sem dono |
| `solargrid` (SolarGrid) | 🟢 verde | KRs dentro da meta proporcional e sem blockers sem dono |
| `labvet` (LabVet) | ⛔ incompativel | `schema_version` `2.0` incompatível com `1.x`; saúde interna não inferida até normalização do contrato |

<!-- PF-SPOF -->
### Riscos Transversais (SPOF)
Nenhuma pessoa compartilhada entre projetos neste ciclo.

<!-- PF-PAUTAS -->
### Pautas Prioritárias (1 de 3)
1. `labvet` (⛔ `incompativel`): aprovar atualização de compatibilidade de contrato `1.x` para retomar leitura oficial do snapshot.

<!-- PF-REUNIAO -->
### Recomendação de Reunião
Reunião semanal **convocada** (pauta curta exclusiva para destravar a incompatibilidade de `labvet`).
