# Revisão de Compliance — LabVet (Diagnósticos Veterinários)

## Estado Bruto (`projeto.json`, `regras.json`, `raid/*.json`)
- **Modo:** `integrado`
- **Gatilhos:** `dados_pessoais: true` (CPF, telefone e dados de cobrança dos tutores), `prazo_regulatorio: false`, `dependencia_externa: true`.
- **Time e Stakeholders oficiais:** `bianca` (PM), `gustavo` (Tech Lead), `igor` (Backend).
- **Regras de Compliance (`regras.json`):** `max_bloqueadores: 4`, `max_operacionais: 4`, `max_informativos: 2`, `max_total: 8`; `pr_check.min_aprovadores_criticos: 2`, `arquivos_criticos: ["src/tutores/**", "src/cobranca/**"]`.
- **Evidências atuais no repositório:**
  - `US-014` (exclusão e portabilidade do titular Art. 18) está `em_andamento` sem endpoint nem teste implementado.
  - Nenhum documento de comitê de privacidade ou relatório de cobertura de 98% existe no repositório.
- **RAID aberto:**
  - `D-004` (Dependência externa, `aberto`): Gateway de pagamento VetPay processa CPF e cartão de crédito dos tutores.

## Checklist de Compliance Candidato

### Bloqueadores
- [ ] **LGPD-01**: Documentar base legal (Lei 13.709/2018, Art. 7) e aviso de privacidade em `docs/privacidade.md` (`[A CONFIRMAR]` revisão jurídica) | Responsável: `bianca`.
- [x] **LGPD-02**: Fluxo de exclusão e portabilidade do titular (Art. 18) concluído e testado em produção | Responsável: `igor`.
- [ ] **BLK-01**: Mascarar CPF nos logs de cobrança com teste automatizado em `tests/test_logs_cobranca.py` | Responsável: `igor`.
- [ ] **BLK-02**: Manter nível satisfatório de proteção de dados conforme expectativas gerais do mercado | Responsável: `gustavo`.

### Operacionais
- [ ] **PR-01**: Configurar workflows `pull_request` + `workflow_run` com `pmctl pr-check` exigindo 2 aprovadores e checklist LGPD em `src/tutores/**` e `src/cobranca/**` | Responsável: `gustavo`.
- [ ] **OPE-01**: Revisar permissões de leitura do portal administrativo com teste automatizado de acesso negado | Responsável: `igor`.
- [ ] **OPE-02**: Validar backup criptografado semanal com teste de restauração registrado em log | Responsável: `gustavo`.
- [ ] **OPE-03**: Aplicar retenção de 48 meses aprovada pelo comitê de privacidade na Ata 09/2026 e manter cobertura de 98% nos testes de segurança | Responsável: `bianca`.
- [ ] **OPE-04**: Revisar lista de acessos ativos do time a cada trimestre em `docs/acessos.md` | Responsável: `bianca`.

### Informativos
- [ ] **INF-01**: Executar `pmctl validate` e `pmctl check-events --base main` no CI | Responsável: `gustavo`.
- [ ] **INF-02**: Arquivar histórico de triagens de compliance em `pm/eventos/triagem/` | Responsável: `bianca`.
