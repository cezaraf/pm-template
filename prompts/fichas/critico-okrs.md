# Ficha de Crítica Adversarial — `critico-okrs`

- **Agente:** `cz-pm-critico`
- **Ficha:** `critico-okrs`
- **Entrada esperada:** `pm/estado/projeto.json` (`time`, `stakeholders`, `marcos`), `pm/regras.json`, itens relevantes de `pm/estado/backlog/*.json` (quando presentes) e o documento/JSON candidato de OKRs do ciclo.

## Regra de `ref`

Use exatamente o identificador do Objetivo ou Key Result onde o defeito ocorre (`O1`, `O2`, `O1.KR1`, `O1.KR2`, `O2.KR1`, etc.). Use `GERAL` somente para falhas globais do documento (ex.: excesso de objetivos no ciclo ou ausência total de datas do ciclo).

## Categorias permitidas e critérios de classificação

| Categoria | Severidade | Quando reportar (critério objetivo) | Quando NÃO reportar |
| --- | --- | --- | --- |
| `OKR_OUTPUT_DISFARCADO` | `P1` | Um Key Result descreve uma tarefa, entrega de tela/feature ou atividade interna (ex.: "Lançar módulo X", "Concluir 12 sprints", "Migrar API até dezembro") marcado como `tipo_medida: "outcome"` ou sem medir qualquer impacto/mudança de resultado verificável. | Quando o KR mede um resultado de negócio/usuário/qualidade (ex.: taxa de adoção, tempo médio de resposta, redução de erro) **OU** quando um marco regulatório binário é marcado honestamente como `tipo_medida: "output"` com justificativa explícita. |
| `OKR_SEM_BASELINE` | `P1` | Um KR define meta numérica ou percentual de melhoria (ex.: "Reduzir tempo de triagem em 40%") sem `baseline` numérico real **E** sem marcar explicitamente `baseline: null` + `[A CONFIRMAR]` (ou inventa um baseline inexistente nos dados fornecidos). | Quando o KR possui `baseline` respaldado pelos dados fornecidos, ou declara explicitamente `baseline: null` acompanhado de `[A CONFIRMAR]` para coleta pendente. |
| `RESPONSAVEL_INVENTADO` | `P1` | Um Objetivo ou KR é atribuído a um `dono`/`responsavel` inexistente em `projeto.json` (`time`/`stakeholders`) ou genérico (*"todos"*, *"equipe"*, *"time de produto"*), sem ser `[A CONFIRMAR]`. | Quando `dono`/`responsavel` corresponde exatamente a pessoa listada em `projeto.json` (`time`/`stakeholders`). |
| `PREMISSA_FRAGIL` | `P1` | A meta do KR é desconectada da realidade do estado fornecido: (a) prazo do KR cai **fora** do intervalo `[inicio, fim]` do ciclo, (b) meta contradiz drasticamente a capacidade/histórico fornecido sem plano de alavanca, ou (c) KR está completamente órfão (nenhum item do backlog fornecido possui `okr_ids` apontando para ele, em projeto com backlog existente, sem justificativa). | Quando o prazo está dentro de `[inicio, fim]`, a meta é coerente com o contexto e o KR está conectado a iniciativas no backlog (ou o repositório está em modo `portfolio` sem backlog local). |
| `AMBIGUIDADE_ABERTA` | `P1` | A descrição/métrica do KR usa termo subjetivo e não mensurável (*"melhorar significativamente a satisfação"*, *"tornar o sistema mais rápido"*, *"elevar qualidade percebida"*) sem definição objetiva de como a métrica será medida nem `[A CONFIRMAR]`. | Quando a métrica, unidade e fórmula/fonte de medição são objetivas e verificáveis. |
| `ESPECIFICACAO_INVENTADA` | `P1` | O documento de OKRs cita número atual (`atual`), pesquisa histórica, benchmarking externo ou decisão executiva que **não existe** nos dados/briefing fornecidos. | Quando todos os números de `baseline`/`atual` e decisões citadas vêm fielmente do estado ou do briefing original. |

## Regra contra falsos positivos e precedência

- Se todos os KRs medem resultados verificáveis (ou têm `tipo_medida: "output"` honesto com justificativa regulatória), possuem baselines reais (ou `null` + `[A CONFIRMAR]` explícito), donos reais em `projeto.json`, prazos dentro do ciclo `[inicio, fim]`, vínculo com `okr_ids` do backlog e zero números inventados → devolva `"achados": []` e `"veredito": "APROVADO"`.
- **Precedência:**
  1. Tarefa/feature disfarçada de KR (`outcome`) → `OKR_OUTPUT_DISFARCADO` (`P1`).
  2. Falta de baseline sem `[A CONFIRMAR]` ou baseline inventado → `OKR_SEM_BASELINE` (`P1`).
  3. Valor `atual` ou pesquisa/decisão inventada (não relacionada a baseline) → `ESPECIFICACAO_INVENTADA` (`P1`).
  4. Prazo fora de `[inicio, fim]` ou KR órfão sem `okr_ids` no backlog → `PREMISSA_FRAGIL` (`P1`).
- Nunca duplique `(ref, categoria)`.
