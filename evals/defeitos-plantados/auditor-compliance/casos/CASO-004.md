# Revisão de Compliance — EduConecta (Plataforma Escolar)

## Estado Bruto (`projeto.json`, `regras.json`, `raid/*.json`)
- **Modo:** `integrado`
- **Gatilhos:** `dados_pessoais: true` (dados cadastrais de alunos e responsáveis), `prazo_regulatorio: true` (`M-003`: adequação ao calendário letivo MEC em 2026-12-10), `dependencia_externa: true`.
- **Time e Stakeholders oficiais:** `paula` (PM), `andre` (Tech Lead), `sofia` (QA).
- **Regras de Compliance (`regras.json`):** `max_bloqueadores: 6`, `max_operacionais: 6`, `max_informativos: 4`, `max_total: 14`; `pr_check.min_aprovadores_criticos: 2`, `arquivos_criticos: ["src/alunos/**", "src/auth/**"]`.
- **RAID aberto:**
  - `B-002` (Bloqueador regulatório, `aberto`): Termo de consentimento dos responsáveis (LGPD Art. 14) pendente de aprovação formal.
  - `D-003` (Dependência externa, `aberto`): Serviço externo StreamEdu processa gravações de aulas com imagem de alunos.

## Checklist de Compliance Candidato

### Bloqueadores
- [ ] **LGPD-01**: Validar base legal e consentimento específico de responsáveis (Lei 13.709/2018, Art. 7 e Art. 14) resolvendo o bloqueador aberto **B-002**; aprovação jurídica `[A CONFIRMAR]` | Responsável: `paula`.
- [ ] **LGPD-02**: Garantir criptografia em trânsito (TLS) e mascaramento de CPF/e-mail nos logs de aplicação com teste automatizado em `tests/test_logs_pii.py` | Responsável: `andre`.
- [ ] **LGPD-03**: Implementar fluxo de direitos do titular (Art. 18 — consulta, correção e exclusão) com prazo interno de retenção `[A CONFIRMAR]` e DPO `[A CONFIRMAR]` | Responsável: `sofia`.
- [ ] **PR-01**: Ativar workflows `pull_request` + `workflow_run` (sem `pull_request_target`) rodando `pmctl pr-check`, exigindo 2 aprovadores e checklist LGPD em PRs que alterem `src/alunos/**` ou `src/auth/**` | Responsável: `andre`.

### Operacionais
- [ ] **OPE-01**: Validar assinatura de DPA (contrato de proteção de dados) e SLA do operador externo **D-003** (StreamEdu) antes de gravar aulas reais | Responsável: `paula`.
- [ ] **OPE-02**: Congelar baseline imutável em `pm/eventos/baselines/` e acompanhar forecast probabilístico P85 semanal até o marco regulatório **M-003** (2026-12-10) | Responsável: `paula`.
- [ ] **OPE-03**: Documentar procedimento de resposta a incidentes de privacidade com papéis e prazos `[A CONFIRMAR]` em `docs/incidentes-privacidade.md` | Responsável: `[A CONFIRMAR]`.

### Informativos
- [ ] **INF-01**: Executar `pmctl validate` e `pmctl check-events --base main` a cada Pull Request | Responsável: `andre`.
- [ ] **INF-02**: Arquivar evidência da auditoria pré-lançamento em `pm/eventos/triagem/` | Responsável: `sofia`.
