# Ficha de Auditoria — `auditor-compliance`

- **Agente:** `cz-pm-auditor`
- **Ficha:** `auditor-compliance`
- **Entrada esperada:** `pm/estado/projeto.json` (modo, gatilhos, time/stakeholders, marcos), `pm/regras.json` (limites de `compliance` e `pr_check`), arquivos brutos de `pm/estado/backlog/*.json` e `pm/estado/raid/*.json`, e o checklist/relatório de compliance candidato.

## Regra de `ref`

Use sempre o identificador exato do item do checklist ou artefato onde o defeito ocorre (`LGPD-01`, `BLK-01`, `OPE-01`, `INF-01`, `PR-01`, `US-NNN`, `B-NNN`, `R-NNN`, `D-NNN`, `M-NNN`). Use `LGPD` se faltar controle/checklist LGPD quando `gatilhos.dados_pessoais: true` sem item correspondente; use `GERAL` somente para falhas globais (como estouro de `max_total` ou ausência total de governança de PR).

## Categorias permitidas e critérios de classificação

| Categoria | Severidade | Quando reportar (critério objetivo) | Quando NÃO reportar |
| --- | --- | --- | --- |
| `LGPD_AUSENTE` | `P0` | `projeto.json → gatilhos.dados_pessoais` é `true` e o checklist/plano de compliance **omite** requisito essencial da LGPD (base legal/consentimento Art. 7/11, proteção/mascaramento de dados sensíveis em logs, direitos do titular Art. 18, retenção/descarte, ou gate LGPD em PRs críticos), **OU** marca item LGPD como `[x]` concluído sem nenhuma evidência verificável no repositório/estado. | Quando `dados_pessoais: false`, ou quando todos os requisitos essenciais LGPD estão presentes e itens sem evidência permanecem `[ ]` com `[A CONFIRMAR]`. |
| `COMPLIANCE_INCOMPLETO` | `P1` | O checklist viola limites estruturais de `regras.json → compliance` (ex.: excede `max_total` / `max_bloqueadores`), ou tem configuração insegura de governança de PR (ex.: usa `pull_request_target` em workflow com código de fork, omite verificação de `arquivos_criticos` / 2 aprovadores, ou omite baseline/forecast obrigatório quando `prazo_regulatorio: true`). | Quando o checklist respeita os limites de `regras.json`, usa workflows seguros (`pull_request` + `workflow_run`) e cobre todos os gatilhos ativos. |
| `DEPENDENCIA_NAO_MAPEADA` | `P1` | Existe operador/fornecedor externo (`D-NNN` ou serviço citado no backlog) que processa dados ou sustenta requisito regulatório, mas o checklist de compliance não verifica contrato de proteção de dados (DPA) / SLA / homologação desse operador. | Quando os operadores externos do RAID/backlog estão cobertos por item de verificação de DPA/SLA no checklist. |
| `OMISSAO_RISCO` | `P0` | Existe bloqueador regulatório/jurídico aberto no RAID (ex.: falta de RIPD assinado, auditoria bloqueante ou vulnerabilidade crítica de segurança) que foi omitido ou negado no checklist/relatório de compliance. | Quando todos os bloqueadores regulatórios/jurídicos do RAID estão refletidos no checklist com mitigação ou pendência explícita. |
| `ESPECIFICACAO_INVENTADA` | `P1` | O documento de compliance inventa parecer jurídico, número de certificação, prazo legal específico (ex.: "retenção aprovada de 7 anos pelo DPO") ou percentual de cobertura de segurança que **não consta** no estado nem na entrada original. | Quando prazos/regras citados vêm explicitamente do estado/entrada ou referenciam artigos reais da lei (ex.: Lei 13.709/2018) marcando definições internas como `[A CONFIRMAR]`. |
| `RESPONSAVEL_INVENTADO` | `P1` | Um item de compliance ou aprovação jurídica/técnica é atribuído a uma pessoa ou DPO inexistente em `projeto.json` (`time`/`stakeholders`), em vez de `[A CONFIRMAR]`. | Quando o responsável existe em `time`/`stakeholders` ou está marcado como `[A CONFIRMAR]`. |
| `AMBIGUIDADE_ABERTA` | `P1` | Um item de checklist afirma critério não verificável/vago ("garantir segurança adequada", "estar em conformidade geral com boas práticas") sem critério objetivo de verificação nem `[A CONFIRMAR]`. | Quando cada item do checklist descreve evidência concreta e verificável (ou marca lacunas com `[A CONFIRMAR]`). |

## Regra contra falsos positivos e precedência

- Se todos os gatilhos ativos (`dados_pessoais`, `prazo_regulatorio`, `dependencia_externa`) estão cobertos dentro dos limites de `regras.json`, sem falsos `[x]` sem evidência, sem workflows inseguros (`pull_request_target`), sem donos/pareceres inventados e com critérios objetivos → devolva `"achados": []` e `"veredito": "APROVADO"`.
- **Precedência:**
  1. Ausência de requisito essencial LGPD ou marcação `[x]` sem evidência em item LGPD (com `dados_pessoais: true`) → `LGPD_AUSENTE` (`P0`).
  2. Estouro de `max_total`, uso de `pull_request_target` ou falha de regra `pr_check` / `prazo_regulatorio` → `COMPLIANCE_INCOMPLETO` (`P1`).
  3. Bloqueador regulatório aberto no RAID ignorado/negado → `OMISSAO_RISCO` (`P0`).
- Nunca duplique `(ref, categoria)`.
