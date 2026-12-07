# Etapa 20 — Escopo, Backlog e RAID Inicial (`/cz-pm-escopo`)

> Leia integralmente `pm/prompts/_comum.md` antes de executar esta etapa.

## Objetivo

Transformar briefing, notas de discovery ou épicos candidatos em **itens estruturados de backlog** (`EPIC`, `FEAT`, `US`, `TASK`, `BUG`) com critérios de aceite verificáveis e **entradas iniciais de RAID** (`R`, `A`, `I`, `D`), aplicando rigorosamente o protocolo anti-ambiguidade e anti-alucinação antes de gravar no estado via `pmctl apply`.

---

## Pré-condições e guarda de modo

1. Valide versão e compatibilidade de modo:
   ```bash
   python3 pm/scripts/pmctl.py version --json
   python3 pm/scripts/pmctl.py next --check-skill escopo --json
   ```
   - Se `ok: false` com `E_MODE_MISMATCH` (ex.: `modo == "portfolio"`), **interrompa imediatamente** e informe o erro ao usuário.
2. Leia:
   - `pm/estado/projeto.json` (modo, trilha, gatilhos, time, marcos).
   - `pm/estado/okrs.json` ou `pm/estado/okrs.externos.json` (se existir, para vincular `okr_ids`).
   - Itens existentes em `pm/estado/backlog/` e `pm/estado/raid/` (para continuar a numeração sequencial sem colisão e evitar duplicatas).
   - **Se `modo == "integrado"`:** leia `sdd/contexto-projeto.md` e eventuais `sdd/incrementos/*/incremento.yaml` (somente leitura; ver `pm/prompts/docs/integracao-sdd.md`).

---

## Procedimento

### 1. Triagem da entrada (anti-ambiguidade e anti-alucinação)

Analise o briefing/transcrição recebido nos argumentos do usuário:
- Identifique e sinalize inline todos os termos vagos com `[AMBIGUIDADE]` e substitua valores ausentes por `[A CONFIRMAR]`, listando perguntas numeradas no formato `[pergunta direta] → [impacto se não clarificado]`.
- Detecte os **5 anti-padrões obrigatórios** (`_comum.md §7`): voz passiva sem sujeito, resultado não verificável, escopo implicitamente infinito, requisito duplo (`E` problemático) e dependência circular.
- Sinalize divergências entre stakeholders com `[CONFLITO]` (sem resolver unilateralmente) e pedidos isolados com `[VALIDAR COM EQUIPE]`.
- **Nunca** invente SLAs, volumes, prazos, integrações ou responsáveis (`[ESPECIFICAÇÃO INVENTADA]`, `[GOLD PLATING]`).

### 2. Decomposição do backlog (INVEST)

Estruture a hierarquia respeitando `backlog-item.schema.json` (`python3 pm/scripts/pmctl.py schema backlog --json`):
- **Épicos (`EPIC-NNN`)** → **Features (`FEAT-NNN`, opcional em `lean`)** → **User Stories (`US-NNN`)** / **Tasks (`TASK-NNN`)**.
- Cada história (`story`) deve atender **INVEST** (Independente, Negociável, Valiosa, Estimável, Pequena, Testável), ter `pai_id` válido, `dependencias` explícitas sem ciclo e `tamanho_inicial` (`P` | `M` | `G` | `GG`) ou `estimativa` O/M/P marcada como `estado: "proposto"` até confirmação humana.
- Vincule `okr_ids` reais (se houver OKRs ativos) e `alinhamento_okr` (`direto` | `indireto` | `nao_alinhado` | `epico_futuro_sem_okr`).

### 3. Regra condicional de Gherkin (`integrado` vs. `standalone`)

- **Modo `integrado` (com `sdd/`):**
  - Mantenha `criterios_aceite` objetivos e funcionais em nível de negócio/entrega.
  - Preencha `sdd_slug` nos itens que correspondem a incrementos de código SDD (ex.: `telemonitoramento-alertas`), respeitando unicidade.
  - **Não duplique** cenários Gherkin técnicos extensos aqui — eles pertencem ao fluxo SDD (`03-criar-tasks`).
- **Modo `standalone` (sem `sdd/`):**
  - Escreva critérios de aceite completos no formato **Gherkin** (iniciando o arquivo com `# language: pt` seguido de `Funcionalidade`, `Cenário`, `Dado / Quando / Então`, incluindo pelo menos 1 cenário feliz e 1 cenário de erro/borda por história) como rascunho em `pm/.staging/especificacoes/<ID>.feature` e resuma os critérios verificáveis no array `criterios_aceite` do JSON do item.
  - Após aprovação humana (passo 6), **promova os arquivos `.feature` para o diretório versionado `pm/especificacoes/<ID>.feature`** (nunca deixe especificações aprovadas em `pm/.staging/`, que é ignorado pelo Git!).
  - Marque cenários que não podem ser automatizados com `@MANUAL-ONLY` + justificativa.

### 4. Levantamento inicial de RAID

Consulte `python3 pm/scripts/pmctl.py schema raid --json` e registre entradas em `pm/estado/raid/`:
- **Riscos (`R-NNN`)**: ameaça concreta, probabilidade, impacto e plano de mitigação (ou `[A CONFIRMAR]`).
- **Premissas (`A-NNN`)**: hipóteses críticas assumidas no escopo.
- **Dependências externas (`D-NNN`)**: **obrigatório** quando `projeto.json → gatilhos.dependencia_externa == true` (evita aviso `W_GATILHO_RAID`).
- Vincule `itens_afetados` com IDs reais do backlog.

### 5. Rascunho em `pm/.staging/` e auditoria isolada

1. Grave o rascunho legível do escopo em `pm/.staging/escopo-<YYYY-MM-DD>.md` e o patch estruturado em `pm/.staging/patch-escopo.json` (`origem: "escopo"`, operações `upsert`/`update_fields` para `backlog` e `raid`).
2. Rode a simulação determinística:
   ```bash
   python3 pm/scripts/pmctl.py apply pm/.staging/patch-escopo.json --json
   ```
   Corrija qualquer erro de schema, referência (`E_REF`), ciclo (`E_CYCLE`) ou `E_OMP_ORDER`.
3. **Auditoria isolada (`cz-pm-auditor` + ficha `auditor-escopo`):**
   - Se o agente isolado `cz-pm-auditor` e a ficha `pm/prompts/fichas/auditor-escopo.md` estiverem disponíveis no ambiente, delegue a auditoria passando **apenas os arquivos brutos**: a entrada original do usuário, `pm/estado/projeto.json`, `pm/estado/raid/*.json`, `pm/.staging/escopo-<YYYY-MM-DD>.md` e `pm/.staging/patch-escopo.json` — sem justificativas da sessão atual.
   - Salve a saída JSON do auditor em `pm/.staging/achados-escopo.json`.
   - Se o veredito for `BLOQUEADO` ou `PRECISA_AJUSTES` (qualquer `P0` ou `P1`), corrija os achados antes de promover.
   - Se subagentes isolados ou a ficha ainda não estiverem disponíveis neste ambiente, registre explicitamente no topo do resumo: `Isolamento: não aplicado ([motivo])`.

### 6. Confirmação humana e commit no estado

1. Apresente ao usuário:
   - Lista de itens e RAID a criar/atualizar.
   - Perguntas `[A CONFIRMAR]` / `[AMBIGUIDADE]` pendentes.
   - Resultado do `apply` (dry-run) e da auditoria (quando executada).
2. Somente após aprovação explícita do usuário, execute:
   ```bash
   python3 pm/scripts/pmctl.py apply pm/.staging/patch-escopo.json --commit --json
   ```
   (Inclua `--achados pm/.staging/achados-escopo.json` sempre que a auditoria isolada tiver sido executada.)
   - No modo `standalone`, promova também os arquivos `.feature` aprovados de `pm/.staging/especificacoes/<ID>.feature` para o diretório versionado `pm/especificacoes/<ID>.feature`.
3. Valide o estado resultante e gere a visão legível:
   ```bash
   python3 pm/scripts/pmctl.py validate --json
   python3 pm/scripts/pmctl.py export markdown --json
   ```

---

## Restrições obrigatórias

- **Nunca** edite arquivos em `pm/estado/backlog/` ou `pm/estado/raid/` diretamente — apenas via `pmctl apply`.
- **Nunca** delete itens de backlog/raid (`delete` é proibido; use `status: "descartado"` / `"fechado"`).
- **Nunca** atribua `P0–P3` como prioridade de backlog (`P0–P3` é exclusivo de achados de auditoria).
- **Nunca** execute `git commit`, `git push` ou abra PR.
