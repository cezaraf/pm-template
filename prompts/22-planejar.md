# Etapa 22 — Planejamento, PERT, Capacidade e Forecast Monte Carlo (`/cz-pm-planejar`)

> Leia integralmente `pm/prompts/_comum.md` antes de executar esta etapa.

## Objetivo

Estimar esforço em três pontos (`O/M/P`), calcular PERT, caminho crítico (CPM), alocação por capacidade do time e previsão probabilística Monte Carlo (P50 / P85 / P95) exclusivamente via `pmctl`, realizando análise crítica de risco antes de comprometer um ciclo ou baseline.

---

## Pré-condições e guarda de modo

1. Valide versão, compatibilidade de modo e estado atual:
   ```bash
   python3 pm/scripts/pmctl.py version --json
   python3 pm/scripts/pmctl.py next --check-skill planejar --json
   python3 pm/scripts/pmctl.py validate --json
   ```
   - Se retornar `E_MODE_MISMATCH`, **interrompa imediatamente**.
2. Leia `pm/estado/projeto.json` (time, capacidade nominal, cadência, marcos e gatilhos — atenção especial se `gatilhos.prazo_regulatorio == true`) e `pm/regras.json` (fator de foco, `dias_uteis_por_semana`, `forecast`).

---

## Procedimento

### 1. Preparação das entradas de planejamento

1. Identifique itens abertos que serão planejados no ciclo alvo (`ciclo: "YYYY-Cnn"`):
   - Verifique quais itens ainda não possuem `estimativa` (`o`, `m`, `p`, `unidade` em `dias|semanas`) ou `responsavel` / `trilha_execucao` / `inicio_minimo_semana`.
   - Garanta `0 < O <= M <= P` (violações geram `E_OMP_ORDER`).
   - Proponha estimativas iniciais apenas com `estado: "proposto"` e solicite confirmação do time antes de marcar `estado: "confirmado"`.
2. Se houver atualizações de `estimativa`, `ciclo`, `responsavel`, `dependencias`, `trilha_execucao` ou `inicio_minimo_semana`, aplique via `pmctl apply`:
   ```bash
   python3 pm/scripts/pmctl.py apply pm/.staging/patch-plano.json --json
   ```
   (Somente após revisão humana, execute com `--commit`.)

### 2. Execução obrigatória do motor determinístico (`pmctl`)

Execute os três cálculos determinísticos em sequência (informe `--seed <inteiro>` reprodutível e `--agora` se trabalhando em data de referência fixa):

1. **PERT:**
   ```bash
   python3 pm/scripts/pmctl.py calc pert --json
   ```
2. **Ordenação topológica, CPM e capacidade:**
   ```bash
   python3 pm/scripts/pmctl.py plan --json
   ```
   - Se `pmctl plan` retornar `E_CYCLE` (dependência circular) ou `E_OVERLOAD` (alocação excede capacidade efetiva do time), **não ignore**: apresente as sobrecargas exatas (`sobrecargas`) e negocie corte de escopo, redistribuição ou mudança de ciclo.
3. **Forecast Monte Carlo (`regras.forecast.iteracoes_mc` iterações com CRN):**
   - Se houver ciclos históricos suficientes em `pm/metricas/ciclos.csv`, rode ambos os modos:
     ```bash
     python3 pm/scripts/pmctl.py forecast --mode throughput --seed 42 --json
     python3 pm/scripts/pmctl.py forecast --mode beta_pert --seed 42 --json
     ```
   - Se o throughput cair em fallback (`W_FALLBACK_PERT`), explique claramente que o histórico tem amostras abaixo do mínimo de `regras.json` e utilize o resultado `beta_pert`.

### 3. Simulação What-If (quando houver sobrecarga ou risco de marco)

Quando o P85 ultrapassar um marco crítico (`projeto.json → marcos`) ou houver `E_OVERLOAD`, execute a simulação **sem jamais alterar `pm/estado/` real**:
1. Copie `pm/` para um diretório temporário isolado (`TMP_SIM="$(mktemp -d)" && cp -r pm "$TMP_SIM/pm"`).
2. Aplique o patch do cenário alternativo somente na cópia temporária (`python3 pm/scripts/pmctl.py apply pm/.staging/whatif-a.json --root "$TMP_SIM" --commit --json`).
3. Execute `plan` e `forecast` com o **mesmo `--seed`** sobre a cópia:
   ```bash
   python3 pm/scripts/pmctl.py plan --root "$TMP_SIM" --json
   python3 pm/scripts/pmctl.py forecast --mode beta_pert --seed 42 --root "$TMP_SIM" --json
   ```
4. Remova `$TMP_SIM` ao final e apresente até 2 cenários comparativos (ex.: cortar escopo de menor rank combinado vs. redistribuir pessoa gargalo) para decisão humana.

### 4. Crítica adversarial isolada (`cz-pm-critico` + ficha `critico-plano`)

1. Gere o rascunho do plano em `pm/.staging/plano-<ciclo>.md` usando placeholders `{{...}}` consultados em:
   ```bash
   python3 pm/scripts/pmctl.py calc render-report --chaves --json
   ```
   e renderize via:
   ```bash
   python3 pm/scripts/pmctl.py calc render-report --template pm/.staging/plano-<ciclo>.md --out pm/.staging/plano-<ciclo>-render.md --json
   ```
   (Qualquer `E_NUMBER_UNGROUNDED` deve ser substituído pelo placeholder correspondente!)
2. Se o agente isolado `cz-pm-critico` e a ficha `pm/prompts/fichas/critico-plano.md` estiverem disponíveis, delegue a crítica passando **apenas arquivos brutos**: o plano renderizado, as saídas JSON de `pmctl calc pert`, `pmctl plan` e `pmctl forecast`, `pm/estado/projeto.json`, `pm/estado/backlog/*.json` e `pm/estado/raid/*.json`. Salve o resultado em `pm/.staging/achados-plano.json`.
   - Corrija todos os achados `P0` e `P1` antes de comprometer o plano.
   - Se indisponível neste ambiente, registre no topo: `Isolamento: não aplicado ([motivo])`.

### 5. Compromisso imutável (ciclo / baseline)

1. Apresente o plano final ao usuário: caminho crítico, alocação por pessoa, P50/P85/P95, avisos (`W_INPUT_PROPOSTO`, `W_ITEM_SEM_ESTIMATIVA`, `W_FALLBACK_PERT`) e parecer crítico.
2. **Atenção ao gatilho `prazo_regulatorio: true`:** quando ativo, um compromisso formal DEVE ser registrado como evento imutável em `pm/eventos/baselines/` (além do plano do ciclo em `pm/eventos/ciclos/<ciclo>/plano.md`).
3. Após aprovação humana explícita:
   - Promova o arquivo **renderizado** (`pm/.staging/plano-<ciclo>-render.md`) para `pm/eventos/ciclos/<ciclo>/plano.md` (e, se baseline formal, `pm/eventos/baselines/<YYYY-MM-DD>-baseline.md`).
   - Gere as visões derivadas via `pmctl calc render-report --template ... --out pm/visoes/cronograma.md --json` e `--out pm/visoes/forecast.md --json`.
   - Valide integridade e verifique se nenhum evento já commitado foi modificado na árvore de trabalho (além do hook `pre-commit` que valida `--staged` no commit):
     ```bash
     python3 pm/scripts/pmctl.py validate --json
     python3 pm/scripts/pmctl.py check-events --worktree --json
     ```

---

## Restrições obrigatórias

- **Nunca** calcule PERT, CPM, capacidade ou percentis P50/P85/P95 manualmente.
- **Nunca** altere um plano já promovido em `pm/eventos/ciclos/` ou `pm/eventos/baselines/` — mudanças de compromisso exigem um novo evento de rebaseline com justificativa.
- **Nunca** execute `git commit`, `git push` ou abra PR.
