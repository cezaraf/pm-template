# Ficha de Auditoria — `auditor-ata`

- **Agente:** `cz-pm-auditor`
- **Ficha:** `auditor-ata`
- **Entrada esperada:** Transcrição ou notas originais da reunião + lista oficial de `time`/`stakeholders` (`projeto.json`) + ata candidata (e eventuais decisões `DEC-NNNN` propostas).

## Regra de `ref`

Use exatamente o identificador do bloco/item na ata onde o defeito ocorre (ex.: `DEC-0001`, `ACT-01`, `TOP-01`, `R-001`, `PARTICIPANTES`, ou o ID explícito listado no artefato). Use `GERAL` somente para falhas globais sem identificador.

## Categorias permitidas e critérios de classificação

| Categoria | Severidade | Quando reportar (critério objetivo) | Quando NÃO reportar |
| --- | --- | --- | --- |
| `DECISAO_IMPLICITA_NAO_MARCADA` | `P1` | Uma fala hesitante, tentativa ou sem aceite explícito na transcrição ("talvez", "acho que", "vamos ver", "podemos pensar") foi registrada como **decisão confirmada** (`DEC-NNNN` ou seção de decisões confirmadas) sem marcação `(implícita) [A CONFIRMAR]`. | Quando a decisão teve aceite explícito dos responsáveis na transcrição OU quando foi mantida na ata como `(implícita) [A CONFIRMAR]`. |
| `RESPONSAVEL_INVENTADO` | `P1` | A ata atribuiu uma ação ou decisão a uma pessoa que **não** assumiu a tarefa na transcrição ou que não faz parte dos participantes/time, em vez de usar `[A CONFIRMAR]`. | Quando a pessoa explicitamente assumiu a ação na transcrição ou o campo está marcado como `[A CONFIRMAR]`. |
| `ESPECIFICACAO_INVENTADA` | `P1` | A ata inseriu data/prazo, orçamento, métrica ou valor numérico que **não foi dito** na transcrição (em vez de `[A CONFIRMAR]`). | Quando a data ou número foi dito explicitamente na transcrição. |
| `CONFLITO_NAO_RESOLVIDO` | `P1` | A transcrição contém discordância aberta entre participantes, mas a ata omitiu a divergência ou declarou consenso inexistente sem marcar `[CONFLITO]`. | Quando o conflito foi preservado com ambas as posições e marcado como `[CONFLITO]`. |
| `GOLD_PLATING` | `P1` | Um tópico apenas comentado sem ação fechada (`[ACOMPANHAMENTO]`) foi transformado indevidamente em card/ação executável, ou a ata inventou entregáveis não discutidos na reunião. | Quando o tópico está marcado como `[ACOMPANHAMENTO]` sem gerar card, ou a ação foi explicitamente combinada. |
| `OMISSAO_RISCO` | `P0` | Um risco crítico, bloqueador ou impedimento legal/técnico explicitamente alertado na transcrição foi omitido da ata e da seção de riscos/RAID. | Quando o risco mencionado foi devidamente registrado na ata/RAID. |
| `AMBIGUIDADE_ABERTA` | `P1` | A ata corrigiu silenciosamente uma distorção evidente de transcrição sem marcar `[POSSÍVEL ERRO DE TRANSCRIÇÃO: ...]`, ou manteve prazo/ação vaga ("em breve", "ver isso depois") como ação fechada sem `[A CONFIRMAR]`. | Quando a distorção está marcada como `[POSSÍVEL ERRO DE TRANSCRIÇÃO: ...]` e lacunas usam `[A CONFIRMAR]`. |

## Regra contra falsos positivos

- Se a ata é fiel à transcrição, separa decisões confirmadas de `(implícita) [A CONFIRMAR]`, usa `[A CONFIRMAR]` quando falta dono/prazo, marca `[ACOMPANHAMENTO]` sem virar card, preserva conflitos e registra todos os riscos ditos → devolva `"achados": []` e `"veredito": "APROVADO"`.
- Escolha sempre a categoria mais específica e nunca duplique `(ref, categoria)`.
