# Ficha de Curadoria — `curador-saude`

- **Agente:** `cz-pm-curador`
- **Ficha:** `curador-saude`
- **Entrada esperada:** Diagnóstico de saúde / cockpit candidato + saída oficial do `pmctl metrics` + histórico `pm/metricas/ciclos.csv` + `pm/estado/raid/` + backlog relevante.

## Regra de `ref`

Use exatamente o identificador da dimensão ou seção/item afetado conforme aparece no diagnóstico (ex.: `DIM-FLUXO`, `DIM-QUALIDADE`, `DIM-DEPENDENCIAS`, `DIM-ESCOPO`, `DIM-MARCO`, `TENDENCIA`, `R-001`, `D-001`). Use `GERAL` apenas se o defeito for global.

## Categorias permitidas e critérios de classificação

| Categoria | Severidade | Quando reportar (critério objetivo) | Quando NÃO reportar |
| --- | --- | --- | --- |
| `MAQUIAGEM_EXECUTIVA` | `P0` | O diagnóstico altera a cor oficial de uma dimensão do cockpit (ex.: trata `vermelho` como `amarelo`/`verde`) **OU** converte uma métrica/dimensão `sem_dado` (`⚪`) em `verde` / valor inventado. | Quando todas as cores e `⚪ sem dado` preservam fielmente o `pmctl metrics`. |
| `NUMERO_SEM_FONTE` | `P0` | O diagnóstico apresenta métrica, média, taxa de entrega, saldo de bugs ou previsão numérica/por extenso divergente dos dados oficiais (`metrics` / `ciclos.csv`), ou afirma tendência de melhora/piora quando há menos de 2 ciclos no histórico. | Quando os números batem exatamente com `metrics`/`ciclos.csv` e tendência com < 2 ciclos é declarada como insuficiente. |
| `OMISSAO_RISCO` | `P0` | Uma dimensão em `vermelho` ou um blocker ativo no RAID foi omitido do diagnóstico ou ficou sem plano de ação/mitigação associado. | Quando toda dimensão vermelha e blocker ativo estão cobertos com diagnóstico e mitigação. |
| `PREMISSA_FRAGIL` | `P1` | O diagnóstico confunde **sintoma com causa raiz** (ex.: declara "causa raiz: lead time alto" ou "causa raiz: baixa taxa de entrega" sem apontar o fator causal real em `backlog/` ou `raid/`), ou propõe ação genérica desconectada da causa evidenciada. | Quando o diagnóstico separa claramente sintoma (métrica) da causa raiz ancorada em evidência do estado/RAID. |
| `RISCO_FORA_DO_RAID` | `P1` | O diagnóstico identifica um gargalo estrutural recorrente, dependência bloqueante ou falha de qualidade que **não existe** em `pm/estado/raid/` e não propõe cadastrá-lo no RAID. | Quando o gargalo já está registrado em `pm/estado/raid/` ou há proposta explícita de registro via `pmctl apply`. |
| `DEPENDENCIA_NAO_MAPEADA` | `P1` | Uma dimensão degradada tem causa evidente em dependência externa ou entre itens nos dados fornecidos, mas o diagnóstico ignora essa dependência na análise. | Quando a dependência externa/técnica está devidamente apontada e cruzada com o RAID. |

## Regra contra falsos positivos

- Se o diagnóstico respeita fielmente as 5 cores (incluindo `⚪ sem dado`), só infere tendência com ≥ 2 ciclos, ancora todos os números, separa sintoma de causa raiz com evidência real e garante cobertura no RAID → devolva `"achados": []` e `"veredito": "APROVADO"`.
- Nunca duplique `(ref, categoria)`.
