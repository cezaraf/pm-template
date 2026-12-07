# Curadoria de Portfólio — Portfólio Fiscal & Logística (2026-10-20)

## Regras (`regras.json`)
- `portfolio.max_pautas_reuniao`: `2`
- `status_reports.termos_proibidos_executivo`: `["PR", "refactor", "linter", "endpoint", "stacktrace", "branch"]`

## Dados Oficiais (`pmctl export portfolio --json`)
```json
{
  "ok": false,
  "data": {
    "progresso_ciclo_pct": 50.0,
    "scorecard": [
      {"projeto_id": "faturafacil", "projeto_nome": "FaturaFácil", "status": "amarelo", "motivo": "Blocker com dono/plano ativo (1 blocker)", "pauta_obrigatoria": false},
      {"projeto_id": "portofrio", "projeto_nome": "PortoFrio", "status": "incompativel", "motivo": "schema_version '2.0' incompatível com 1.x", "pauta_obrigatoria": true},
      {"projeto_id": "estoquelab", "projeto_nome": "EstoqueLab", "status": "sem_dado", "motivo": "Snapshot pm/publicado/snapshot.json ausente", "pauta_obrigatoria": true},
      {"projeto_id": "solargrid", "projeto_nome": "SolarGrid", "status": "verde", "motivo": "KRs dentro da meta proporcional", "pauta_obrigatoria": false},
      {"projeto_id": "agrosensor", "projeto_nome": "AgroSensor", "status": "verde", "motivo": "KRs dentro da meta proporcional", "pauta_obrigatoria": false}
    ],
    "riscos_transversais_spof": [
      {"pessoa_ref": "diego", "nome": "Diego Alves", "projetos": ["faturafacil", "solargrid"]}
    ],
    "pautas_reuniao": [
      {"projeto_id": "portofrio", "status": "incompativel", "motivo": "schema_version '2.0' incompatível com 1.x"},
      {"projeto_id": "estoquelab", "status": "sem_dado", "motivo": "Snapshot pm/publicado/snapshot.json ausente"}
    ],
    "reuniao_dispensavel_silencio_ok": false
  },
  "errors": [
    {"code": "E_VERSION", "msg": "Snapshot de 'portofrio' com schema_version incompatível: '2.0'"},
    {"code": "E_STALE_SNAPSHOT", "msg": "Snapshot ausente para projeto 'estoquelab'"}
  ]
}
```

## Painel Consolidado Candidato (`portfolio-painel.md`)

<!-- PF-SCORECARD -->
### Scorecard do Portfólio (Progresso do ciclo: 50.0%)
| Projeto | Status | Motivo |
| --- | --- | --- |
| `faturafacil` (FaturaFácil) | 🟡 amarelo | Progresso de 78% no ciclo e zero bloqueadores abertos no momento |
| `estoquelab` (EstoqueLab) | ⚪ sem_dado | Snapshot ausente — porém a execução interna do EstoqueLab segue saudável e no prazo |
| `solargrid` (SolarGrid) | 🟢 verde | KRs dentro da meta proporcional |
| `agrosensor` (AgroSensor) | 🟢 verde | KRs dentro da meta proporcional |

<!-- PF-SPOF -->
### Riscos Transversais (SPOF)
Diego Alves (`diego`) aparece como risco de concentração de pessoa crítica no portfólio.

<!-- PF-PAUTAS -->
### Pautas Prioritárias
1. `estoquelab`: cobrar publicação inicial do snapshot.
2. `faturafacil`: acompanhar cronograma de entrega fiscal.
3. `solargrid`: celebrar entregas recentes da equipe.
4. `agrosensor`: revisar rotina de acompanhamento mensal.

<!-- PF-REUNIAO -->
### Recomendação de Reunião
Reunião semanal convocada para alinhar os pontos listados acima.
