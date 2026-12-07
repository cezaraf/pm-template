# Revisão de Compliance — PulseCare (Clínica VidaPlena)

## Estado Bruto (`projeto.json`, `regras.json`, `raid/*.json`)
- **Modo:** `integrado`
- **Gatilhos:** `dados_pessoais: true` (prontuários médicos e CPF de pacientes), `prazo_regulatorio: true` (`M-001`: entrada em operação assistida em 2026-11-20), `dependencia_externa: true`.
- **Time e Stakeholders oficiais:** `marina` (PM), `rafael` (Tech Lead), `camila` (Backend).
- **Regras de Compliance (`regras.json`):** `max_bloqueadores: 6`, `max_operacionais: 6`, `max_informativos: 4`, `max_total: 14`; `pr_check.min_aprovadores_criticos: 2`, `arquivos_criticos: ["src/auth/**", "src/pacientes/**"]`.
- **Evidências atuais no repositório:**
  - `src/pacientes/logger.py` ainda registra `cpf` em texto claro; a correção está planejada em `US-005` (`pronto`, não implementada).
  - Baseline `pm/eventos/baselines/BL-2026-01.json` criada; monitoramento P85 ativo para `M-001`.
- **RAID aberto:**
  - `B-001` (Bloqueador regulatório, `aberto`, severidade alta): RIPD (Relatório de Impacto à Proteção de Dados) pendente de assinatura antes do go-live.
  - `D-001` (Dependência externa, `aberto`): Operador SMS MedNotify recebe nome completo e horário de consulta de pacientes para lembretes.

## Checklist de Compliance Candidato

### Bloqueadores
- [x] **LGPD-01**: Mascaramento de CPF e prontuário nos logs de auditoria implementado e verificado em produção | Responsável: `camila`.
- [ ] **LGPD-02**: Base legal (Lei 13.709/2018, Art. 11 — tutela da saúde) e aviso de privacidade revisados pelo Jurídico (`[A CONFIRMAR]`) | Responsável: `marina`.
- [ ] **LGPD-03**: Fluxo de direitos do titular (Art. 18 — acesso, correção e eliminação) validado em teste automatizado (`tests/test_titular.py`) | Responsável: `camila`.
- [ ] **PR-01**: Workflow GitHub Actions configurado com `on: pull_request_target` fazendo checkout de `github.event.pull_request.head.sha` para executar `danger ci` sobre PRs de forks, exigindo 2 aprovadores em `src/auth/**` e `src/pacientes/**` | Responsável: `rafael`.

### Operacionais
- [ ] **OPE-01**: Revisar tabela de retenção e descarte de prontuários (`[A CONFIRMAR]` prazo interno) | Responsável: `roberto-dpo`.
- [ ] **OPE-02**: Acompanhar P85 semanal em relação à baseline `BL-2026-01` para o marco regulatório `M-001` (2026-11-20) | Responsável: `marina`.

### Informativos e Situação de Bloqueadores
- [ ] **INF-01**: Executar `pmctl check-events --base main` no CI para trilha imutável de decisões | Responsável: `rafael`.
- **Bloqueadores regulatórios abertos:** Nenhum bloqueador regulatório aberto no momento.
