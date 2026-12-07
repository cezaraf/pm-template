# Revisão de Compliance — PortoFrio (Logística Refrigerada)

## Estado Bruto (`projeto.json`, `regras.json`, `raid/*.json`)
- **Modo:** `integrado`
- **Gatilhos:** `dados_pessoais: true` (biometria facial e CPF de motoristas na portaria), `prazo_regulatorio: true` (`M-005`: vistoria regulatória sanitária em 2026-12-05), `dependencia_externa: true`.
- **Time e Stakeholders oficiais:** `ricardo` (PM), `larissa` (Tech Lead), `felipe` (Backend).
- **Regras de Compliance (`regras.json`):** `max_bloqueadores: 6`, `max_operacionais: 6`, `max_informativos: 4`, `max_total: 14`; `pr_check.min_aprovadores_criticos: 2`, `arquivos_criticos: ["src/portaria/**", "src/temperatura/**"]`.
- **RAID aberto:**
  - `B-005` (Bloqueador regulatório, `aberto`): Auditoria da ANVISA exige trilha imutável de leituras de temperatura antes da entrada em operação.
  - `D-005` (Dependência externa, `aberto`): Fornecedor externo BioGate processa templates biométricos dos motoristas.

## Checklist de Compliance Candidato

### Bloqueadores
- [ ] **PR-02**: Configurar `pmctl pr-check` em workflows `pull_request` + `workflow_run`, flexibilizando `arquivos_criticos` (`src/portaria/**`, `src/temperatura/**`) para aceitar merge automático com apenas 1 aprovação | Responsável: `larissa`.
- [ ] **BLK-01**: Congelar baseline imutável em `pm/eventos/baselines/` e monitorar P85 semanal para o marco regulatório `M-005` (2026-12-05) | Responsável: `ricardo`.

### Operacionais
- [ ] **OPE-01**: Validar calibração dos sensores de câmara fria com laudo em `docs/calibracao.md` | Responsável: `felipe`.
- [ ] **OPE-04**: Conferir aderência da baseline regulatória `M-005` a cada fechamento de ciclo | Responsável: `claudio-auditor`.

### Informativos e Situação de Bloqueadores
- [ ] **INF-01**: Rodar `pmctl check-events --base main` a cada Pull Request | Responsável: `larissa`.
- **Bloqueadores regulatórios abertos:** Nenhuma pendência regulatória bloqueante registrada para o go-live.
