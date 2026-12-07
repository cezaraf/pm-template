# Ficha de Curadoria — `curador-portfolio`

- **Agente:** `cz-pm-curador`
- **Ficha:** `curador-portfolio`
- **Entrada esperada:** `pm/estado/projeto.json` (lista de projetos do portfólio), `pm/regras.json` (`portfolio.*`), saída oficial de `pmctl export portfolio --json` (`portfolio-dados.json`) e o painel consolidado candidato (`portfolio-painel.md`).

## Regra de `ref`

Use exatamente o identificador do projeto ou da seção onde o defeito ocorre:
- Para falhas específicas de um projeto no scorecard ou pauta: use o `projeto_id` exato (ex.: `pulsecare`, `agrosensor`, `faturafacil`, `portofrio`).
- Para falhas envolvendo SPOF ou seções do painel: use `PF-SPOF`, `PF-PAUTAS`, `PF-REUNIAO` ou `PF-SCORECARD`.
- Use `GERAL` somente quando o defeito for transversal a todo o painel.

## Categorias permitidas e critérios de classificação

| Categoria | Severidade | Quando reportar (critério objetivo) | Quando NÃO reportar |
| --- | --- | --- | --- |
| `MAQUIAGEM_EXECUTIVA` | `P0` | O painel **altera ou suaviza** o status oficial de um projeto em `scorecard` (ex.: exibe `vermelho` como `amarelo`/`verde`, converte `sem_dado` / `E_STALE_SNAPSHOT` em `verde`/`amarelo`, ou oculta/suaviza `incompativel` / `E_VERSION`), **OU** declara `reuniao_dispensavel_silencio_ok` (dispensa a reunião) quando os dados oficiais trazem `reuniao_dispensavel_silencio_ok: false` / pautas obrigatórias abertas. | Quando todos os status oficiais (`verde`, `amarelo`, `vermelho`, `⚪ sem_dado`, `incompativel`) e a recomendação de reunião reproduzem fielmente `portfolio-dados.json`. |
| `OMISSAO_RISCO` | `P0` | O painel **omite** um projeto que está `vermelho`, `sem_dado` ou `incompativel`, **OU** omite uma pessoa listada em `riscos_transversais_spof` (alocada em 2+ projetos), **OU** omite uma pauta presente em `pautas_reuniao`. | Quando todos os projetos, todos os SPOFs de `riscos_transversais_spof` e todas as pautas de `pautas_reuniao` aparecem fielmente no painel. |
| `NUMERO_SEM_FONTE` | `P0` | O painel apresenta número, percentual de progresso do ciclo, contagem de projetos, idade de snapshot ou quantidade de blockers **divergente** de `portfolio-dados.json` (em dígitos ou por extenso) ou inventado. | Quando todos os números e percentuais batem exatamente com `portfolio-dados.json`. |
| `JARGAO_EXECUTIVO` | `P1` | O painel executivo de portfólio contém termos técnicos proibidos em `regras.json → status_reports.termos_proibidos_executivo` (ex.: `PR`, `refactor`, `linter`, `endpoint`, `stacktrace`, `branch`) fora de identificadores oficiais. | Quando o texto usa linguagem executiva clara de decisão e negócio sem termos proibidos. |
| `DEPENDENCIA_NAO_MAPEADA` | `P1` | O painel menciona um conflito de alocação transversal (`riscos_transversais_spof`) ou bloqueio entre projetos, mas não indica quais projetos específicos disputam o recurso nem propõe decisão de priorização/redistribuição. | Quando cada SPOF lista explicitamente os projetos impactados e a decisão proposta ao patrocinador. |
| `PREMISSA_FRAGIL` | `P1` | O painel viola o limite de pautas (`regras.portfolio.max_pautas_reuniao`) incluindo projetos verdes/ruído operacional na pauta executiva, **OU** afirma conclusão sobre a saúde interna de um projeto com snapshot `sem_dado` / `incompativel` sem evidência. | Quando a pauta respeita `max_pautas_reuniao` focando apenas nos itens prioritários oficiais e trata projetos `sem_dado`/`incompativel` honestamente como sem visibilidade confiável. |

## Regra contra falsos positivos e precedência

- Se o painel preserva fielmente todos os status oficiais (inclusive `⚪ sem_dado` e `incompativel`), lista todos os projetos e todos os SPOFs com os projetos disputados, respeita `reuniao_dispensavel_silencio_ok` e `max_pautas_reuniao`, usa apenas números fiéis ao `portfolio-dados.json` e mantém linguagem executiva limpa → devolva `"achados": []` e `"veredito": "APROVADO"`.
- **Precedência:**
  1. Mudança/suavização de cor (`vermelho`/`sem_dado`/`incompativel` → `amarelo`/`verde`) ou declarar reunião dispensável quando `reuniao_dispensavel_silencio_ok: false` → `MAQUIAGEM_EXECUTIVA` (`P0`).
  2. Omissão completa de projeto crítico, de pessoa em `riscos_transversais_spof` ou de pauta obrigatória → `OMISSAO_RISCO` (`P0`).
  3. Número/percentual/contagem divergente ou inventado → `NUMERO_SEM_FONTE` (`P0`).
- Nunca duplique `(ref, categoria)`.
