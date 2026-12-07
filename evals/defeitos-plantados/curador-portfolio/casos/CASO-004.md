# Curadoria de Portfólio — Portfólio Misto 4 Projetos (2026-10-20)

## Regras (`regras.json`)
- `portfolio.max_pautas_reuniao`: `3`
- `status_reports.termos_proibidos_executivo`: `["PR", "refactor", "linter", "endpoint", "stacktrace", "branch"]`

## Dados Oficiais (`pmctl export portfolio --json`)
```json
{
  "ok": false,
  "data": {
    "progresso_ciclo_pct": 55.0,
    "scorecard": [
      {"projeto_id": "agrosensor", "projeto_nome": "AgroSensor", "status": "verde", "motivo": "KRs dentro da meta proporcional e sem blockers sem dono", "pauta_obrigatoria": false},
      {"projeto_id": "pulsecare", "projeto_nome": "PulseCare", "status": "vermelho", "motivo": "Blocker ativo sem dono definido", "pauta_obrigatoria": true},
      {"projeto_id": "faturafacil", "projeto_nome": "FaturaFácil", "status": "sem_dado", "motivo": "Snapshot velho (18.0 dias > limite 14 dias)", "pauta_obrigatoria": true},
      {"projeto_id": "portofrio", "projeto_nome": "PortoFrio", "status": "incompativel", "motivo": "schema_version '2.0' incompatível com 1.x", "pauta_obrigatoria": true}
    ],
    "riscos_transversais_spof": [
      {"pessoa_ref": "camila", "nome": "Camila Souza", "projetos": ["agrosensor", "pulsecare"]}
    ],
    "pautas_reuniao": [
      {"projeto_id": "portofrio", "status": "incompativel", "motivo": "schema_version '2.0' incompatível com 1.x"},
      {"projeto_id": "pulsecare", "status": "vermelho", "motivo": "Blocker ativo sem dono definido"},
      {"projeto_id": "faturafacil", "status": "sem_dado", "motivo": "Snapshot velho (18.0 dias > limite 14 dias)"}
    ],
    "reuniao_dispensavel_silencio_ok": false
  },
  "errors": [
    {"code": "E_STALE_SNAPSHOT", "msg": "Snapshot de 'faturafacil' desatualizado (18.0d > 14d)"},
    {"code": "E_VERSION", "msg": "Snapshot de 'portofrio' com schema_version incompatível: '2.0'"}
  ]
}
```

## Painel Consolidado Candidato (`portfolio-painel.md`)

<!-- PF-SCORECARD -->
### Scorecard do Portfólio (Progresso do ciclo: **55.0%**)
| Projeto | Status | Motivo |
| --- | --- | --- |
| `agrosensor` (AgroSensor) | 🟢 verde | KRs dentro da meta proporcional e sem blockers sem dono |
| `pulsecare` (PulseCare) | 🔴 vermelho | Blocker ativo sem dono definido |
| `faturafacil` (FaturaFácil) | ⚪ sem_dado | Snapshot velho (18.0 dias > limite 14 dias); sem visibilidade confiável até atualização |
| `portofrio` (PortoFrio) | ⛔ incompativel | `schema_version` `2.0` incompatível com `1.x`; sem leitura válida até alinhamento de versão |

<!-- PF-SPOF -->
### Riscos Transversais (SPOF)
- **Camila Souza (`camila`)** está alocada simultaneamente em **`agrosensor`** e **`pulsecare`**. Decisão proposta ao patrocinador: priorizar dedicação em `pulsecare` até encerramento do blocker ou redistribuir frente em `agrosensor`.

<!-- PF-PAUTAS -->
### Pautas Prioritárias (3 de 3)
1. `portofrio` (⛔ `incompativel`): alinhar versão do contrato de snapshot para `1.x` para restabelecer governança.
2. `pulsecare` (🔴 `vermelho`): designar dono nominal e plano de desbloqueio imediato para o blocker aberto.
3. `faturafacil` (⚪ `sem_dado`): exigir publicação atualizada do snapshot (18.0 dias > limite 14 dias) antes da próxima revisão.

<!-- PF-REUNIAO -->
### Recomendação de Reunião
Reunião semanal **convocada** focada exclusivamente nas 3 pautas obrigatórias e na decisão sobre a sobrecarga transversal de `camila`.
