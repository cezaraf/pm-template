# Ficha de Crítica Adversarial — `critico-raid`

- **Agente:** `cz-pm-critico`
- **Ficha:** `critico-raid`
- **Entrada esperada:** Conjunto de entradas em `pm/estado/raid/*.json` + contexto do projeto (`pm/estado/projeto.json`, itens relevantes de `pm/estado/backlog/` e marcos).

## Regra de `ref`

Use o identificador exato da entrada RAID ou item/seção afetada:
- Para falhas em entradas existentes: use o ID da entrada (`R-NNN`, `A-NNN`, `I-NNN`, `D-NNN`).
- Para riscos estruturais ausentes do RAID ligados a um item ou marco específico: use o ID do item/marco (`US-NNN`, `M-NNN`).
- Para dependência externa obrigatória ausente do RAID (`gatilhos.dependencia_externa: true` sem `D-NNN`): use `D-NOVO`.
- Para ausência de controle/risco LGPD quando `gatilhos.dados_pessoais: true`: use `LGPD`.
- Use `GERAL` somente quando nenhum dos identificadores acima se aplicar.

## Regra de precedência (`OMISSAO_RISCO` vs. `RESPONSAVEL_INVENTADO`)

- Se um **bloqueador ativo (`bloqueador: true`)** ou risco de **`impacto: "alto"`** (`status` `aberto`/`escalado`) não tiver dono individual real (`null`, vazio ou genérico como `"a definir"`, `"todos"`, `"equipe"`) **ou** não tiver `plano_mitigacao`, classifique **sempre** como **`OMISSAO_RISCO` (`P0`)** (nunca duplique com `RESPONSAVEL_INVENTADO`).
- Use **`RESPONSAVEL_INVENTADO` (`P1`)** para entradas de impacto `baixo` ou `medio` (não bloqueadoras) cujo `dono` seja genérico (`"todos"`, `"equipe"`, `"a definir"`, `"ninguém específico"`) ou pessoa inexistente no time/stakeholders.

## Categorias permitidas e critérios de classificação

| Categoria | Severidade | Quando reportar (critério objetivo) | Quando NÃO reportar |
| --- | --- | --- | --- |
| `OMISSAO_RISCO` | `P0` | Existe bloqueador ativo (`bloqueador: true`) ou risco de `impacto: "alto"` com `status: "aberto"` ou `"escalado"` **sem** `dono` definido OU sem `plano_mitigacao` concreto (vazio ou nulo). | Quando todo risco alto e bloqueador ativo possui dono nomeado e plano de mitigação concreto. |
| `PREMISSA_FRAGIL` | `P1` | Uma premissa (`A-NNN`) crítica para prazo/arquitetura não tem critério ou data de validação, ou uma mitigação descrita em `R-NNN`/`I-NNN` é puramente cosmética/vaga (ex.: "monitorar de perto", "torcer para não atrasar", "conversar com o time") sem ação preventiva nem gatilho de contingência. | Quando premissas têm forma de validação e mitigações trazem ações concretas com gatilho ou plano B. |
| `RISCO_FORA_DO_RAID` | `P1` | O contexto do projeto/backlog evidencia claramente um risco grave (ex.: único desenvolvedor responsável por vários itens críticos — SPOF, prazo regulatório rígido com `prazo_regulatorio: true`, ou dependência crítica) que **não tem entrada correspondente** no RAID. | Quando o risco estrutural já está cadastrado no RAID. |
| `DEPENDENCIA_NAO_MAPEADA` | `P1` | `projeto.json → gatilhos.dependencia_externa` é `true` (ou um item do backlog cita explicitamente fornecedor/API/hardware externo), mas não há entrada `D-NNN` (`tipo: "dependencia"`) no RAID ou a dependência existente não informa prazo/lead time nem plano de contorno. | Quando há `D-NNN` cadastrada com dono, itens afetados e plano de mitigação/contorno. |
| `RESPONSAVEL_INVENTADO` | `P1` | Uma entrada do RAID tem `dono` genérico ou inexistente (ex.: "todos", "a definir depois", "equipe", ou pessoa fora do time/stakeholders sem justificativa de responsável externo). | Quando o dono é uma pessoa específica do time/stakeholder (ou responsável externo explicitamente identificado pelo nome/papel). |
| `LGPD_AUSENTE` | `P0` | `projeto.json → gatilhos.dados_pessoais` é `true` e o projeto envolve dados sensíveis, mas não existe nenhum risco/item de compliance LGPD mapeado no RAID nem evidência de controle de privacidade. | Quando `dados_pessoais: false` ou o risco/controle LGPD está coberto no RAID. |

## Regra contra falsos positivos

- Se todas as entradas críticas do RAID têm dono nominal real, planos de mitigação concretos (não genéricos), dependências externas cobertas em `D-NNN`, premissas verificáveis e nenhum risco óbvio do contexto ficou de fora → devolva `"achados": []` e `"veredito": "APROVADO"`.
- Nunca duplique `(ref, categoria)`.
