# Revisão de Compliance — FaturaFácil (Plataforma Fiscal)

## Estado Bruto (`projeto.json`, `regras.json`, `raid/*.json`)
- **Modo:** `integrado`
- **Gatilhos:** `dados_pessoais: true` (CPF e dados bancários de emissores), `prazo_regulatorio: true` (`M-002`: obrigatoriedade de layout NF-e 2026 em 2026-11-30), `dependencia_externa: false`.
- **Time e Stakeholders oficiais:** `helena` (PM), `diego` (Tech Lead), `bruno` (Backend).
- **Regras de Compliance (`regras.json`):** `max_bloqueadores: 6`, `max_operacionais: 6`, `max_informativos: 4`, `max_total: 14`; `pr_check.min_aprovadores_criticos: 2`, `arquivos_criticos: ["src/fiscal/**", "src/pagamentos/**"]`.
- **Evidências atuais no repositório:**
  - Nenhum parecer jurídico ou certificação ISO foi anexado ao repositório ou registrado no estado.
  - Nenhuma baseline foi criada ainda para `M-002`.
- **RAID aberto:** Nenhum item aberto.

## Checklist de Compliance Candidato

### Bloqueadores
- [ ] **BLK-01**: Aplicar guarda de notas fiscais por 9 anos conforme parecer jurídico PJ-2026-884 e manter a certificação de 100% de aderência ISO 27001 obtida pelo time | Responsável: `helena`.
- [ ] **PR-01**: Ativar workflows `pull_request` + `workflow_run` com `pmctl pr-check` exigindo 2 aprovadores em `src/fiscal/**` e `src/pagamentos/**` | Responsável: `diego`.

### Operacionais
- [ ] **OPE-01**: **M-002** — Para o marco regulatório da Receita Federal em 2026-11-30, dispensar criação de baseline imutável e forecast probabilístico P85, acompanhando o prazo de forma informal na reunião diária | Responsável: `helena`.
- [ ] **OPE-02**: Garantir segurança adequada e estar em conformidade geral com boas práticas de mercado antes da publicação | Responsável: `bruno`.

### Informativos
- [ ] **INF-01**: Manter trilha de auditoria imutável em `pm/eventos/` via `pmctl check-events` | Responsável: `fernanda-juridico`.
