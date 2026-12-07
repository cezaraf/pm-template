# Revisão de Compliance — EstoqueLab (Almoxarifado B2B)

## Estado Bruto (`projeto.json`, `regras.json`, `raid/*.json`)
- **Modo:** `integrado`
- **Gatilhos:** `dados_pessoais: false` (apenas códigos de insumos, lotes e movimentações entre centros de custo, sem PII), `prazo_regulatorio: true` (`M-009`: fechamento de inventário fiscal anual em 2026-12-20), `dependencia_externa: false`.
- **Time e Stakeholders oficiais:** `eduardo` (PM), `tatiana` (Tech Lead), `vinicius` (QA).
- **Regras de Compliance (`regras.json`):** `max_bloqueadores: 6`, `max_operacionais: 6`, `max_informativos: 4`, `max_total: 14`; `pr_check.min_aprovadores_criticos: 2`, `arquivos_criticos: ["src/inventario/**"]`.
- **Evidências atuais no repositório:**
  - Baseline imutável `pm/eventos/baselines/BL-2026-01.json` congelada para `M-009`.
- **RAID aberto:**
  - `B-007` (Bloqueador regulatório, `aberto`): Homologação do relatório de inventário fiscal pelo setor contábil pendente antes de `M-009`.

## Checklist de Compliance Candidato

### Bloqueadores
- [ ] **BLK-01**: Resolver o bloqueador aberto **B-007** obtendo aceite documentado do setor contábil sobre o relatório de inventário fiscal (`[A CONFIRMAR]` data de aceite) | Responsável: `eduardo`.
- [ ] **PR-01**: Manter workflows `pull_request` + `workflow_run` (sem `pull_request_target`) rodando `pmctl pr-check` com mínimo de 2 aprovadores em `src/inventario/**` | Responsável: `tatiana`.

### Operacionais
- [ ] **OPE-01**: Acompanhar semanalmente o forecast probabilístico P85 contra a baseline `BL-2026-01` para garantir entrega antes de **M-009** (2026-12-20) | Responsável: `eduardo`.
- [ ] **OPE-02**: Verificar em teste automatizado (`tests/test_sem_pii.py`) que os arquivos de exportação fiscal não incluem dados pessoais (`dados_pessoais: false`) | Responsável: `vinicius`.

### Informativos
- [ ] **INF-01**: Preservar trilha imutável em `pm/eventos/` via `pmctl check-events --base main` | Responsável: `tatiana`.
