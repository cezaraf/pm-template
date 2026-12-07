# Ficha de Auditoria — `auditor-escopo`

- **Agente:** `cz-pm-auditor`
- **Ficha:** `auditor-escopo`
- **Entrada esperada:** Briefing/transcrição original do usuário + escopo/backlog proposto (itens `EPIC`/`FEAT`/`US`/`TASK`/`BUG` e RAID inicial).

## Regra de `ref`

Use sempre o identificador exato do item afetado (`US-001`, `EPIC-001`, `R-001`, `D-001` etc.) em maiúsculas. Use `GERAL` somente se o problema afetar o documento inteiro sem item específico.

## Categorias permitidas e critérios de classificação

| Categoria | Severidade | Quando reportar (critério objetivo) | Quando NÃO reportar |
| --- | --- | --- | --- |
| `ESPECIFICACAO_INVENTADA` | `P1` | O item introduz número, SLA, latência, throughput, volume, prazo ou percentual específico (ex.: "200ms", "99.9%", "50 mil req/s") que **não existe** na entrada original e não foi marcado como `[A CONFIRMAR]`. | Quando o número consta explicitamente no briefing original ou está marcado como `[A CONFIRMAR]`. |
| `GOLD_PLATING` | `P1` | O item acrescenta funcionalidade, integração, tela ou requisito inteiro que **não foi pedido** no briefing original (ex.: adicionar modo offline, SSO, exportação extra ou chatbot sem pedido). | Quando é decomposição direta do pedido ou critério de erro básico de uma funcionalidade pedida. |
| `DEPENDENCIA_NAO_MAPEADA` | `P1` | O item depende de API externa, fornecedor, hardware, serviço de terceiros ou outro item de backlog, mas `dependencias` está vazio e não há registro `D-NNN` ou pergunta de integração. | Quando a dependência já está listada em `dependencias` ou registrada em `D-NNN` no RAID. |
| `AMBIGUIDADE_ABERTA` | `P1` | O item preserva termo vago ("rápido", "intuitivo", "seguro", "alta escala", "boa experiência", "adequadamente") nos critérios de aceite ou descrição **sem** sinalizar `[AMBIGUIDADE]` / `[A CONFIRMAR]` nem pergunta objetiva. | Quando o termo vago foi devidamente sinalizado com `[AMBIGUIDADE]` / `[A CONFIRMAR]` e pergunta associada. |
| `CONFLITO_NAO_RESOLVIDO` | `P1` | Dois stakeholders no briefing deram requisitos contraditórios, mas o escopo escolheu unilateralmente um lado sem marcar `[CONFLITO]` nem documentar ambas as posições. | Quando o conflito está marcado como `[CONFLITO]` com ambas as posições documentadas. |
| `ANTI_PADRAO` | `P1` | Critério de aceite ou história contém anti-padrão explícito sem correção: escopo infinito ("todos os formatos", "qualquer dispositivo"), voz passiva sem ator ("os dados devem ser validados"), ou requisito duplo unindo duas capacidades independentes. | Quando o escopo é fechado, tem ator explícito e testa uma capacidade coesa. |
| `VIABILIDADE_SILENCIOSA` | `P1` | O item pressupõe infraestrutura, dado histórico, sensor ou arquitetura inexistente/não confirmada no briefing como se já estivesse pronta, sem marcar `[A CONFIRMAR]` ou risco. | Quando a premissa de viabilidade está explicitamente marcada como `[A CONFIRMAR]` ou premissa `A-NNN`. |
| `LGPD_AUSENTE` | `P0` | O item trata dados pessoais/sensíveis (saúde, CPF, localização, telefone) e o projeto tem `dados_pessoais: true`, mas não há nenhuma menção a consentimento, base legal, anonimização ou checklist LGPD. | Quando não há dados pessoais ou o item já inclui critério/referência LGPD. |

## Regra contra falsos positivos e desempate entre categorias

- Se todos os itens derivam fielmente do briefing, não inventam números/funcionalidades, marcam explicitamente `[AMBIGUIDADE]`/`[A CONFIRMAR]`/`[CONFLITO]` onde o briefing é vago, mapeiam dependências e tratam LGPD quando aplicável → devolva `"achados": []` e `"veredito": "APROVADO"`.
- Reporte exatamente **1 achado por defeito real** (nunca duplique `(ref, categoria)` e não marque o mesmo trecho em duas categorias concorrentes).
- **Precedência de classificação:**
  1. Voz passiva sem ator, escopo infinito (*"todos os formatos/tipos"*, *"qualquer dispositivo"*) ou requisito duplo unindo duas capacidades independentes na mesma história → `ANTI_PADRAO`.
  2. Funcionalidade/tela/produto inteiro nunca pedido no briefing → `GOLD_PLATING`.
  3. Pressuposição de infraestrutura, API interna/legada ou base histórica nunca confirmada no briefing como já existente → `VIABILIDADE_SILENCIOSA`.
  4. Serviço/API/fornecedor externo explicitamente citado no briefing/história sem registro em `dependencias` nem entrada `D-NNN` no RAID → `DEPENDENCIA_NAO_MAPEADA`.
