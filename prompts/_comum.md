# Regras comuns do fluxo PM-as-Code (`pm-template`)

> `origem_tags: sdd-template@1.1.0 (ec67f91)`

Este arquivo é a fonte única das regras compartilhadas por todos os prompts (`roteador.md`, `00`–`34`), fichas (`prompts/fichas/*.md`) e pelos 3 agentes isolados (`cz-pm-auditor`, `cz-pm-curador`, `cz-pm-critico`). Todo prompt do fluxo exige a leitura integral deste arquivo antes da execução.

---

## 1. Idioma

Toda comunicação e documentação em português brasileiro (pt-BR), exceto nomes oficiais de tecnologias, comandos, identificadores, campos JSON e códigos de protocolo.

---

## 2. Arquitetura de dados (camadas e propriedades)

A gestão de projetos é um problema de **estado**, não de documentos soltos. Toda informação do projeto pertence a exatamente uma camada:

| Camada | Caminho | Natureza | Regra de escrita |
| --- | --- | --- | --- |
| **Estado** | `pm/estado/` | Verdade viva, mutável (`projeto.json`, `okrs.json` ou `okrs.externos.json`, `backlog/<ID>.json`, `raid/<ID>.json`) | **JSON canônico** (`ensure_ascii=False`, `sort_keys=True`, indentação 2, `\n` final, zero floats calculados). **Escritor único:** `pmctl apply`. Nunca editar à mão nem gravar scores calculados. |
| **Regras** | `pm/regras.json` | Limiares calibráveis por ciclo (cockpit 3 cores, matriz de fluxo, capacidade, MC, prazos, PR-check) | Atualizado apenas no `/cz-pm-setup` ou revisão explícita de ciclo. |
| **Métricas** | `pm/metricas/` | Séries temporais *append-only* (`itens.csv`, `ciclos.csv`) com coluna `id` (`uuid4`) | **Escritores únicos:** `pmctl apply` (`itens.csv`), `pmctl metrics fechar-ciclo` (`ciclos.csv`) e `pmctl ingest csv`. Nunca editadas manualmente pelo LLM. |
| **Eventos** | `pm/eventos/` | **Imutável**, *append-only* (`triagem/`, `baselines/`, `ciclos/`, `atas/`, `decisoes/`, `comunicados/`) | Correção = novo evento referenciando o anterior. Todo arquivo passa por `pm/.staging/` e auditoria antes de entrar em `pm/eventos/`. Imutabilidade checada por `pmctl check-events`. |
| **Especificações** | `pm/especificacoes/` | Cenários Gherkin versionados (`<ID>.feature`) exclusivos do modo `standalone` (substituem a spec do `sdd/`) | Versionados no Git (nunca entram no `.gitignore`). No modo `integrado`, o Gherkin técnico vive em `sdd/`. |
| **Publicado** | `pm/publicado/` | Contrato entre repositórios versionado no Git (`snapshot.json` com `gerado_em`, compatível `1.x` e campos extras ignorados) | Gerado por `pmctl export snapshot`. Nunca entra no `.gitignore`. |
| **Visões** | `pm/visoes/` | Derivadas e regeneráveis (`cockpit.md`, `cronograma.md`, `forecast.md`, `status-*.md`, `scorecard.md`) | Nunca editadas à mão; podem ficar no `.gitignore`. |
| **Staging** | `pm/.staging/` | Rascunhos e patches temporários antes de validação/commit | Ignorado no Git. |

**Regra anti-burocracia:** todo campo e todo artefato precisa de um **consumidor declarado**. Exemplo: `trilha_execucao` e `inicio_minimo_semana` (semanas a partir de `--agora`, t=0 do planejamento/forecast) em `backlog/<ID>.json` são consumidos pelo `pmctl plan` e `pmctl forecast --mode beta_pert` para modelar trilhas paralelas e lead times externos (como entrega de hardware).

**Imutabilidade de compromissos:** o backlog muda continuamente; o que congela são **compromissos** (`pm/eventos/baselines/` e `pm/eventos/ciclos/YYYY-Cnn/plano.md`) e **registros históricos**. Alterar prazo ou escopo comprometido exige um novo evento explícito de rebaseline com justificativa.

---

## 3. Modos de operação, trilhas de rigor e gatilhos de risco

### Modos (`projeto.json → modo`)
- **`integrado`**: `pm/` convive ao lado de `sdd/` no repositório do produto (`sdd_slug` nos itens do backlog; ver `docs/integracao-sdd.md`).
- **`standalone`**: repositório dedicado de gestão de um projeto (sem `sdd/`).
- **`portfolio`**: repositório dedicado que agrega múltiplos projetos exclusivamente via `pm/publicado/snapshot.json` e detém a autoria dos OKRs.

**Guarda de modo (instalação global):** quando instalado com `--global`, todas as skills ficam disponíveis no ambiente. Toda skill DEVE verificar `pmctl version --json` e o campo `modo` de `pm/estado/projeto.json` antes de operar; se o modo for incompatível, encerrar com `E_MODE_MISMATCH`.

### Trilhas de rigor (`projeto.json → trilha`)
- **`lean`**: solo ou time pequeno, fluxo contínuo (Kanban). Backlog enxuto, RAID leve, atas, status para 1 audiência, forecast por throughput semanal.
- **`squad`**: time ágil com ciclos/sprints e stakeholders. Fluxo operacional completo (M1–M7), OKRs opcionais, 2–3 audiências de status.
- **`programa`**: múltiplos times ou projetos com governança executiva. OKRs + Portfólio (M10), 3 audiências obrigatórias, governança bloqueante na CI.

### Gatilhos obrigatórios por risco (valem em QUALQUER trilha, inclusive `lean`)
Declarados em `projeto.json → gatilhos`:
1. **`dados_pessoais: true`** → checklist LGPD obrigatório (`23-compliance.md`).
2. **`prazo_regulatorio: true`** → baseline imutável e forecast probabilístico obrigatórios (`22-planejar.md`).
3. **`dependencia_externa: true`** → registro obrigatório tipo `dependencia` em `pm/estado/raid/`.

---

## 4. Esquema de identificadores

Numeração sequencial única dentro do projeto (ID do JSON DEVE coincidir exatamente com o nome do arquivo `<ID>.json`):

- `EPIC-NNN` / `FEAT-NNN` / `US-NNN` / `TASK-NNN` / `BUG-NNN`: itens em `pm/estado/backlog/<ID>.json`.
- `R-NNN` (Risco), `A-NNN` (Premissa/*Assumption*), `I-NNN` (Issue), `D-NNN` (Dependência externa): entradas em `pm/estado/raid/<ID>.json`.
- `O1`, `O2`, ... e `O1.KR1`, `O1.KR2`, ...: objetivos e key results em `pm/estado/okrs.json` (ou `okrs.externos.json` — nunca ambos simultaneamente).
- `DEC-NNNN`: decisões humanas **confirmadas** em `pm/eventos/decisoes/DEC-NNNN-[tema].md`. Decisões `(implícita)` permanecem na ata como `[A CONFIRMAR]` até confirmação humana.
- `AUD-NNN`: achados de auditoria, curadoria ou crítica nos relatórios dos agentes isolados.

---

## 5. Escala de severidade (`P0`–`P3`)

**USO EXCLUSIVO para achados de auditoria, curadoria e crítica.** Nunca use `P0–P3` para prioridade de backlog.

- **`P0` — bloqueante**: violação legal/LGPD sem base, número ou data inventados em comunicação externa, omissão de risco vermelho em status executivo, corrupção de estado ou imutabilidade violada.
- **`P1` — alta**: alucinação de escopo/responsável, KR medindo output em vez de outcome sem correção, ambiguidade aberta no escopo comprometido, inversão de dependência ignorada.
- **`P2` — média**: lacuna com contorno documentado, texto fora do limite de palavras sem perda de sentido, aviso operacional não bloqueante.
- **`P3` — baixa**: ajuste de clareza, estilo ou melhoria incremental.

`P0` e `P1` abertos bloqueiam a promoção de arquivos de `pm/.staging/` para `pm/eventos/` ou `pm/estado/`.

---

## 6. Regra de ouro: o LLM nunca produz um número final

Todo número operacional, estatístico ou de ranking é calculado exclusivamente pelo **`pmctl`**:

```text
gerador (sessão) → pmctl (calcula/valida) → agente isolado (julga semântica) → humano decide
```

### Números e datas fundamentados por construção (`[NÚMERO SEM FONTE]`)
- Nos relatórios de projeto único (`31-status`, `32-saude`, `22-planejar`), o LLM escreve **placeholders** no formato `{{chave}}` (catálogo consultável por `pmctl calc render-report --chaves`), e o `pmctl` os substitui pelos valores reais de `estado/` e `metricas/`. No painel multi-projeto (`11-portfolio`), os números são ancorados diretamente na saída JSON oficial de `pmctl export portfolio --json` e auditados pelo agente isolado `cz-pm-curador` (`curador-portfolio`).
- **Datas NÃO são exceção livre:** qualquer prazo, marco ou previsão de data DEVE vir de placeholder (`{{f.p85_semanas}}`, `{{marco.M-001.data_alvo}}`, `{{okr.O1.KR1.prazo}}`) ou ser a própria data do cabeçalho do relatório (`{{meta.data_relatorio}}`).
- Exceções literais permitidas fora de placeholder: identificadores (`US-001`, `BUG-001`, `O1.KR1`, `DEC-0001`, `M-001`, `P0`–`P3`), rótulos estruturais de ciclo/trimestre (`Sprint 4`, `Ciclo 2`, `Q4`), referências legais (`Art. 11`, `Lei 13.709/2018`, `TLS 1.2`) e marcadores ordinais de lista (`1.`, `2.`).
- Qualquer outro dígito literal ou data fora de placeholder aciona **`E_NUMBER_UNGROUNDED` / `[NÚMERO SEM FONTE]`** (`P0` em relatório executivo/externo; `P1` em rascunho interno).
- **Limitação declarada:** quantidades escritas por extenso (*"três entregas"*, *"metade do escopo"*) não são capturadas pelo verificador léxico do `pmctl` e devem ser auditadas semanticamente pelo agente `cz-pm-curador`.

### Regra canônica de contagem de palavras (`pmctl calc text-audit`)
1. Remover blocos de código cercados por crases triplas (` ```...``` `) e comentários HTML (`<!-- ... -->`, usados para âncoras `SEC-*`/`DIM-*`).
2. Converter links Markdown `[texto](url)` para `texto`.
3. Remover marcadores Markdown (`#`, `*`, `_`, `~`, `` ` ``, `>`, separadores de tabela `|---|`).
4. Dividir por espaços em branco (`\s+`) e descartar tokens compostos apenas por pontuação.
5. Números e identificadores no texto corrido contam como 1 palavra cada.

### Priorização determinística (RICE + WSJF combinados)
- **Ranking por nível:** o `pmctl calc rice-wsjf` ranqueia apenas itens com `priorizacao != null` dentro do mesmo nível/tipo (nunca misturando `epico` com `story`).
- **Tamanho único base (`dias_base`):** se `estimativa` existir, **prevalece** e usa-se a média PERT convertida para dias úteis (`(o + 4*m + p) / 6`, multiplicada por `regras.dias_uteis_por_semana` quando `unidade == "semanas"`). Sem `estimativa`, usa-se `regras.priorizacao.tshirt_para_dias[tamanho_inicial]`.
- **Derivação determinística de Effort e Job Size:**
  - `effort_pm = dias_base / regras.priorizacao.dias_por_pessoa_mes`
  - `job_size = max(1, min(10, floor((dias_base / regras.priorizacao.job_size_max_dias) * 10 + 0.5)))` (escala linear limitada entre 1 e 10 com arredondamento `ROUND_HALF_UP`, consistente entre Python e JS)
- **Fórmulas:**
  - `RICE = (reach × impact × (confidence / 100)) / effort_pm`
  - `CoD = business_value + time_criticality + risk_reduction`
  - `WSJF = CoD / job_size`
- **Ranking combinado (ordem total determinística):**
  1. `rank_combinado = (rank_rice + rank_wsjf) / 2` (empates internos recebem rank médio).
  2. Desempate 1: maior `CoD`.
  3. Desempate 2: menor `dias_base`.
  4. Desempate 3: `id` em ordem lexicográfica ascendente.
- **Estado das entradas (`proposto` vs. `confirmado`):** entradas propostas pelo LLM geram aviso `W_INPUT_PROPOSTO` até confirmação humana (`estado: "confirmado"`). Scores nunca são gravados em `pm/estado/`.
- **Calibração WSJF:** `calibrado_em` registra a data da escala relativa; se > 25% dos itens do nível tiverem datas de calibração divergentes, o `pmctl` emite `W_CALIBRACAO_WSJF`.

### Nota de transparência sobre confiança em `34-capturar` (M9)
O `pmctl calc confidence` agrega deterministicamente 4 critérios booleanos (`entidade_conhecida`, `campos_obrigatorios_completos`, `acao_unica`, `sem_referencia_ambigua`), mas esses booleanos derivam da extração feita pelo LLM. Nunca apresente o resultado como 100% determinístico ponta a ponta — preserve confirmação humana antes do `apply --commit`.

---

## 7. Qualidade de requisitos, ambiguidade e controle de alucinação

### Protocolo de ambiguidade
Nunca invente valores numéricos de performance, latência, volume, SLA, orçamento, prazo ou regras de integração/aprovação a partir de termos vagos. Substitua valores ausentes por `[A CONFIRMAR]`, marque `[AMBIGUIDADE]` inline e registre pergunta numerada no formato `[pergunta direta] → [impacto se não clarificado]`:

- **Desempenho/velocidade** (`rápido`, `em tempo real`, `responsivo`, `performático`): solicitar SLA em ms ou req/s.
- **Escala** (`muitos usuários`, `grande volume`, `alta demanda`): solicitar ordem de magnitude.
- **Segurança/privacidade** (`seguro`, `protegido`, `com controle de acesso`): solicitar padrão ou regulação aplicável (LGPD, SOC 2, ISO 27001, OWASP, RBAC).
- **Integração** (`conectar com X`, `importar de Y`, `sincronizar com Z`): solicitar API, autenticação, formato, rate limit e SLA.
- **Aprovação/revisão** (`aprovado por`, `validado pelo gestor`): solicitar quem aprova, prazo de resposta e comportamento em expiração.

### Marcadores canônicos de incerteza
- `[AMBIGUIDADE]`: termo vago detectado na entrada.
- `[A CONFIRMAR]`: valor, data, responsável ou regra ausente que exige resposta humana.
- `[CONFLITO]`: posições divergentes entre stakeholders (documente ambas sem resolver unilateralmente).
- `[VALIDAR COM EQUIPE]`: pedido mencionado por apenas um stakeholder sem confirmação dos demais.
- `[ANTI-PADRÃO: tipo]`: ocorrência de um dos 5 anti-padrões abaixo.
- `@MANUAL-ONLY`: cenário que não pode ser automatizado (exige justificativa).
- `[POSSÍVEL ERRO DE TRANSCRIÇÃO: xxx]`: distorção óbvia em transcrição (nunca corrija silenciosamente).
- `[ACOMPANHAMENTO]`: tópico sem ação concreta executável (não gera card).
- `[NÚMERO SEM FONTE]`: número ou data em relatório sem rastreabilidade até `pm/estado/` ou `pm/metricas/`.

### 4 Flags de alucinação
- `[ESPECIFICAÇÃO INVENTADA]`: número, SLA, latência, volume, responsável ou prazo inserido sem origem na entrada ou no estado.
- `[DEPENDÊNCIA NÃO MAPEADA]`: integração, hardware, API ou serviço externo pressuposto sem confirmação de disponibilidade, formato, auth, rate limit ou lead time.
- `[VIABILIDADE TÉCNICA SILENCIOSA]`: requisito que pressupõe infraestrutura, dado histórico ou arquitetura não confirmados.
- `[GOLD PLATING]`: requisito, ação ou critério sem correspondência direta com a entrada ou estado do projeto.

### 5 Anti-padrões obrigatórios de detectar
1. **Voz passiva sem sujeito** (`"os dados devem ser validados"`): exigir ator responsável.
2. **Resultado não verificável** (`"boa experiência"`, `"intuitivo"`, `"corretamente"`, `"adequadamente"`, `"rapidamente"`): exigir critério mensurável.
3. **Escopo implicitamente infinito** (`"todos os tipos de arquivo"`, `"qualquer dispositivo"`): exigir lista fechada.
4. **Requisito duplo (`E` problemático)**: decompor capacidades distintas em histórias independentes.
5. **Dependência circular**: identificar pré-requisito real e fronteira mockável.

---

## 8. Contrato CLI do `pmctl` (à prova de agente)

- **Invocação canônica única:** `python3 pm/scripts/pmctl.py <subcomando> [opções] --json`
- **Higiene de shell (bash/zsh):** sempre escreva os comandos `pmctl` com argumentos por extenso, sem armazenar flags em variáveis de shell sem array (evita quebra de parsing em `zsh`).
- **Sem interatividade, sem cores ANSI, sem barra de progresso.** Mesmo erros de argumento/uso devolvem o envelope JSON quando `--json` está presente (com saída `2`).
- **Envelope JSON fixo:**
  ```json
  {
    "ok": true,
    "data": {},
    "errors": [{"code": "E_SCHEMA", "msg": "...", "path": "/campo"}],
    "warnings": [{"code": "W_...", "msg": "...", "path": "/campo"}]
  }
  ```
- **Códigos de saída:** `0` sucesso · `1` violação de regra de domínio · `2` uso/argumento inválido · `3` erro interno.
- **Catálogo completo de códigos de erro (`E_*`):**
  - `E_SCHEMA`: violação de JSON Schema ou formato estrutural inválido.
  - `E_SCHEMA_UNSUPPORTED`: schema contém palavra-chave fora do subconjunto 2020-12 suportado.
  - `E_VERSION`: `schema_version` incompatível com a versão do `pmctl`.
  - `E_DUP`: chave JSON duplicada, ID duplicado ou conflito de arquivo (`okrs.json` + `okrs.externos.json`).
  - `E_REF`: referência quebrada (`pai_id`, `dependencias`, `okr_ids`, `itens_afetados`, `sdd_slug` duplicado).
  - `E_OMP_ORDER`: violação de `0 < O <= M <= P`.
  - `E_TRANSITION`: transição de status não permitida pela matriz `regras.fluxo.transicoes_permitidas`.
  - `E_DATE_ORDER`: `efetivo_em` no futuro, `efetivo_em > registrado_em`, fora de ordem cronológica ou `inicio > fim`.
  - `E_CYCLE`: dependência circular no grafo do backlog ou na hierarquia `pai_id`.
  - `E_OVERLOAD`: alocação excede a capacidade disponível no ciclo.
  - `E_IMMUTABLE`: arquivo em `pm/eventos/` modificado, renomeado ou removido.
  - `E_DRIFT`: status atual em `pm/estado/backlog/<ID>.json` diverge de `pm/metricas/itens.csv` (ou item sem histórico inicial).
  - `E_NUMBER_UNGROUNDED`: número ou data literal fora de placeholder e fora das exceções permitidas.
  - `E_STALE_SNAPSHOT`: `pm/publicado/snapshot.json` ausente ou mais antigo que a cadência configurada.
  - `E_MODE_MISMATCH`: skill invocada incompatível com o `modo` do projeto.
  - `E_USAGE`: uso/argumento CLI inválido (ex.: flag desconhecida ou `--agora` malformado).
  - `E_INTERNAL`: erro interno inesperado do `pmctl`.
- **Catálogo completo de códigos de aviso (`W_*`):**
  - `W_RESP_EXTERNO`: responsável ou dono não listado em `projeto.json → time`.
  - `W_GATILHO_RAID`: `gatilhos.dependencia_externa=true` sem entrada tipo `dependencia` em `raid/`.
  - `W_CSV_DUP_IDENTICA`: linha idêntica duplicada em CSV (típica de `merge=union`) ignorada na leitura.
  - `W_INPUT_PROPOSTO`: cálculo usa entradas ainda em estado `proposto` (não confirmadas por humano).
  - `W_CALIBRACAO_WSJF`: itens do mesmo nível possuem `calibrado_em` divergentes (> 25% do conjunto).
  - `W_FALLBACK_PERT`: amostras de throughput abaixo do mínimo de `regras.json`; forecast caiu para Beta-PERT.
  - `W_SEM_DADO_METRICA`: métrica indisponível por ausência de data de início (`⚪ sem dado`).
  - `W_SDD_HISTORICO_DUPLO`: `sdd_slug` encontrado em múltiplas datas em `sdd/historico/`; usada a mais recente.
  - `W_TZ_NAO_VERIFICADO`: base IANA de fusos horários indisponível no sistema (ex.: Windows sem `tzdata`).
  - `W_SDD_AUSENTE`: item declara `sdd_slug` no modo `integrado`, mas o diretório `sdd/` ou incremento não foi encontrado.
  - `W_SDD_STATUS_DIVERGENTE`: status do item no backlog diverge do status sugerido pelo `incremento.yaml` no SDD.
  - `W_ITEM_SEM_ESTIMATIVA`: item aberto sem `estimativa` nem `tamanho_inicial` entrou no cálculo com duração zero.
  - `W_SEM_HISTORICO_GIT`: repositório Git ainda não possui `HEAD` (commit inicial), impedindo comparação de imutabilidade no modo `--worktree`.
- **Mutações por arquivo:** grave o patch em `pm/.staging/<nome>.json` e rode `pmctl apply pm/.staging/<nome>.json --json` (dry-run por padrão). `delete` é **proibido** para `backlog` e `raid` (use `status: "descartado"` / `"fechado"`). Somente após revisão humana, execute com `--commit`.
- **Relógio e aleatoriedade injetáveis:** todo comando dependente de data aceita `--agora YYYY-MM-DDTHH:MM:SSZ`; todo comando estocástico exige `--seed <inteiro>`.
- **Política de versão:** `schema_version` congelada em `"1.0"` para estado local durante toda a série v1.x; contratos entre repositórios (`snapshot.json` e `okrs.externos.json`) aceitam `1.x` com tolerância a campos extras.

### Lista completa dos 15 subcomandos v1
`version`, `help`, `schema`, `validate`, `apply`, `check-events`, `calc`, `plan`, `forecast`, `metrics` (inclui `metrics fechar-ciclo`), `next`, `ingest`, `export` (alias `show`), `import`, `pr-check`.

---

## 9. Contrato de saída dos 3 agentes isolados e gabarito de avaliação

Os 3 agentes (`cz-pm-auditor`, `cz-pm-curador`, `cz-pm-critico`) rodam em **contexto isolado** e recebem uma **ficha** (`prompts/fichas/*.md`). Toda execução devolve um bloco JSON válido conforme `achados.schema.json`:

```json
{
  "schema_version": "1.0",
  "agente": "cz-pm-auditor",
  "ficha": "auditor-escopo",
  "alvo": "pm/.staging/escopo-2026-12-06.md",
  "veredito": "APROVADO | PRECISA_AJUSTES | BLOQUEADO",
  "achados": [
    {
      "id": "AUD-001",
      "ref": "US-003",
      "categoria": "GOLD_PLATING",
      "severidade": "P1",
      "evidencia": "Trecho exato ou justificativa objetiva",
      "correcao": "Ação recomendada"
    }
  ],
  "resumo": "Parecer objetivo em até 3 linhas."
}
```

- `veredito`: `BLOQUEADO` se houver `P0` aberto; `PRECISA_AJUSTES` se houver `P1` aberto; `APROVADO` quando `P0` e `P1` forem zero.
- **Avaliação (`gabarito.schema.json` + `evals/run.py`):** casamento determinístico exige mesma `ref` normalizada (`strip().upper()`) **e** mesma `categoria`. Casos marcados `limpo: true` medem a taxa de falsos positivos `P0`/`P1`.
- Em ambientes sem suporte a subagentes isolados, registre no topo: `Isolamento: não aplicado ([motivo])` e imprima o pacote de entrada limpo para execução opcional em sessão nova.

---

## 10. Política de Git e segurança

- **Sem commit, push ou PR sem autorização explícita do usuário.**
- Nunca grave segredos, tokens ou dados pessoais reais de produção em fixtures, templates, logs ou exemplos.
- O `pmctl` nunca faz chamadas de rede nem lê credenciais.
