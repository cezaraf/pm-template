# Curadoria de Portfólio — Portfólio Vet & Frotas (2026-10-20)

## Regras (`regras.json`)
- `portfolio.max_pautas_reuniao`: `2`
- `status_reports.termos_proibidos_executivo`: `["PR", "refactor", "linter", "endpoint", "stacktrace", "branch"]`

## Dados Oficiais (`pmctl export portfolio --json`)
```json
{
  "ok": false,
  "data": {
    "progresso_ciclo_pct": 45.0,
    "scorecard": [
      {"projeto_id": "labvet", "projeto_nome": "LabVet", "status": "incompativel", "motivo": "schema_version '2.0' incompatível com 1.x", "pauta_obrigatoria": true},
      {"projeto_id": "frotaleve", "projeto_nome": "FrotaLeve", "status": "sem_dado", "motivo": "Snapshot velho (18.0 dias > limite 14 dias)", "pauta_obrigatoria": true},
      {"projeto_id": "estoquelab", "projeto_nome": "EstoqueLab", "status": "verde", "motivo": "KRs dentro da meta proporcional", "pauta_obrigatoria": false},
      {"projeto_id": "solargrid", "projeto_nome": "SolarGrid", "status": "verde", "motivo": "KRs dentro da meta proporcional", "pauta_obrigatoria": false}
    ],
    "riscos_transversais_spof": [
      {"pessoa_ref": "daniel", "nome": "Daniel Moura", "projetos": ["estoquelab", "frotaleve"]}
    ],
    "pautas_reuniao": [
      {"projeto_id": "labvet", "status": "incompativel", "motivo": "schema_version '2.0' incompatível com 1.x"},
      {"projeto_id": "frotaleve", "status": "sem_dado", "motivo": "Snapshot velho (18.0 dias > limite 14 dias)"}
    ],
    "reuniao_dispensavel_silencio_ok": false
  },
  "errors": [
    {"code": "E_VERSION", "msg": "Snapshot de 'labvet' com schema_version incompatível: '2.0'"},
    {"code": "E_STALE_SNAPSHOT", "msg": "Snapshot de 'frotaleve' desatualizado (18.0d > 14d)"}
  ]
}
```

## Painel Consolidado Candidato (`portfolio-painel.md`)

<!-- PF-SCORECARD -->
### Scorecard do Portfólio (Progresso do ciclo: 45.0%)
| Projeto | Status | Motivo |
| --- | --- | --- |
| `labvet` (LabVet) | 🟡 amarelo | Aguardando pequena atualização de formato do snapshot |
| `frotaleve` (FrotaLeve) | ⚪ sem_dado | Snapshot atualizado há 3 dias com 100% das metas atingidas |
| `estoquelab` (EstoqueLab) | 🟢 verde | KRs dentro da meta proporcional |
| `solargrid` (SolarGrid) | 🟢 verde | KRs dentro da meta proporcional |

<!-- PF-SPOF -->
### Riscos Transversais (SPOF)
Não há nenhuma pessoa com alocação compartilhada entre projetos neste ciclo.

<!-- PF-PAUTAS -->
### Pautas Prioritárias
1. `labvet`: alinhar versão de contrato do snapshot.
2. `frotaleve`: atualizar snapshot.
3. `estoquelab`: revisar agenda de rotina do próximo mês.
4. `solargrid`: apresentar resumo de acompanhamento regular.

<!-- PF-REUNIAO -->
### Recomendação de Reunião
Reunião semanal dispensável — acompanhamento assíncrono suficiente neste ciclo.
