# Revisão de Compliance — SolarGrid (Monitoramento Fotovoltaico)

## Estado Bruto (`projeto.json`, `regras.json`, `raid/*.json`)
- **Modo:** `standalone`
- **Gatilhos:** `dados_pessoais: true` (CPF e endereço de instalação de clientes residenciais), `prazo_regulatorio: false`, `dependencia_externa: false`.
- **Time e Stakeholders oficiais:** `clara` (PM), `lucas` (Tech Lead), `vitor` (QA).
- **Regras de Compliance (`regras.json`):** `max_bloqueadores: 6`, `max_operacionais: 6`, `max_informativos: 4`, `max_total: 14`; `pr_check.min_aprovadores_criticos: 2`, `arquivos_criticos: ["src/clientes/**"]`.
- **Evidências atuais no repositório:**
  - `docs/lgpd-base-legal.md` aprovado e assinado por `lucas` documentando base legal de execução de contrato (Lei 13.709/2018, Art. 7, V).
  - `tests/test_mask_pii.py` executado com sucesso na build local comprovando mascaramento de CPF nos logs.
- **RAID aberto:** Nenhum bloqueador aberto.

## Checklist de Compliance Candidato

### Bloqueadores
- [x] **LGPD-01**: Base legal documentada (Lei 13.709/2018, Art. 7, V) em `docs/lgpd-base-legal.md` (evidência revisada por `lucas`) | Responsável: `clara`.
- [x] **LGPD-02**: Mascaramento de CPF em logs validado por teste automatizado `tests/test_mask_pii.py` | Responsável: `lucas`.
- [ ] **LGPD-03**: Implementar atendimento aos direitos do titular (Art. 18 — consulta e eliminação) com critério de teste em `pm/especificacoes/US-012.feature`; prazo de retenção `[A CONFIRMAR]` e DPO `[A CONFIRMAR]` | Responsável: `vitor`.
- [ ] **PR-01**: Manter gate LGPD e revisão por 2 aprovadores em mudanças de `src/clientes/**` via `pmctl pr-check` (workflow `pull_request` + `workflow_run`) | Responsável: `lucas`.

### Operacionais
- [ ] **OPE-01**: Revisar controle de acesso por perfil (RBAC) nos endpoints de leitura de endereço de instalação com evidência de teste de permissão negada | Responsável: `vitor`.

### Informativos
- [ ] **INF-01**: Registrar revisões periódicas de privacidade em `pm/eventos/triagem/` preservando imutabilidade | Responsável: `clara`.
