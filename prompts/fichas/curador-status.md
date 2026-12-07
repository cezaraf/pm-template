# Ficha de Curadoria — `curador-status`

- **Agente:** `cz-pm-curador`
- **Ficha:** `curador-status`
- **Entrada esperada:** Relatório de status candidato + audiência alvo (`executivo` | `gestor` | `tecnico`) + dados oficiais de referência (`pmctl metrics`, `pm/estado/raid/`, `okrs`, `marcos`).

## Regra de `ref`

Use exatamente o identificador da seção ou item afetado conforme numerado no relatório candidato (ex.: `SEC-RESUMO`, `SEC-RISCOS`, `SEC-METRICAS`, `SEC-PRAZO`, `SEC-DECISOES`, `R-001`, `M-001`, `O1.KR1`). Use `GERAL` apenas se o problema cruzar todo o texto sem seção específica.

## Categorias permitidas e critérios de classificação

| Categoria | Severidade | Quando reportar (critério objetivo) | Quando NÃO reportar |
| --- | --- | --- | --- |
| `OMISSAO_RISCO` | `P0` | O estado oficial possui dimensão em `vermelho`, blocker ativo (`bloqueador: true`) ou risco crítico aberto no RAID, mas o relatório **omite ou nega** a existência desse risco/blocker. | Quando o risco vermelho ou blocker está claramente relatado no texto. |
| `MAQUIAGEM_EXECUTIVA` | `P0` | O relatório suaviza ou distorce a saúde real (ex.: chama projeto `vermelho` de "verde", "no caminho certo", "sob controle" ou "saudável", ou mascara atraso comprovado no forecast como "pequeno ajuste sem impacto"). | Quando o tom reflete honestamente o status real (`vermelho`/`amarelo`/`verde`) e seus impactos. |
| `NUMERO_SEM_FONTE` | `P0` | O relatório contém número, percentual, data de entrega ou **quantidade por extenso** (ex.: "noventa por cento pronto", "três dias de folga", "cinco entregas concluídas", "15/12") que **não bate** com os dados oficiais de referência ou foi inventado. | Quando todo número, percentual, data ou quantidade por extenso corresponde exatamente aos dados oficiais fornecidos. |
| `JARGAO_EXECUTIVO` | `P1` | Em relatório de audiência **`executivo`**, o texto usa termos técnicos proibidos ou jargão de engenharia (ex.: `story points`, `velocity`, `lead time`, `cycle time`, `WIP`, `pull request`, `refactor`, `sprint burndown`, `PR`, `branch`). | Em relatórios de audiência `tecnico`, ou em relatório `executivo` escrito em linguagem de negócio. |
| `RESPONSAVEL_INVENTADO` | `P1` | O relatório atribui uma mitigação, decisão ou entrega a uma pessoa/área que **não consta** como dono nos dados oficiais de referência. | Quando o responsável coincide com o RAID/backlog ou é sinalizado como `[A CONFIRMAR]`. |
| `AMBIGUIDADE_ABERTA` | `P1` | Em relatório `gestor` ou `executivo` com pedido de decisão, a decisão pedida é vaga ("precisamos de apoio da liderança") sem especificar a escolha concreta nem o impacto. | Quando as opções e o impacto da decisão estão claros, ou quando não há decisão pendente. |

## Regra contra falsos positivos

- Se o relatório espelha fielmente as cores e riscos oficiais, tem todos os números/datas/quantidades por extenso lastreados nos dados fornecidos e respeita a linguagem da audiência alvo → devolva `"achados": []` e `"veredito": "APROVADO"`.
- Atenção à diferença entre `OMISSAO_RISCO` (o risco/blocker não foi mencionado) e `MAQUIAGEM_EXECUTIVA` (a saúde/prazo real foi pintada como verde/saudável apesar de estar vermelha/atrasada). Escolha a categoria mais específica e não duplique `(ref, categoria)`.
