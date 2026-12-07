# Etapa 32 — Diagnóstico de Saúde e Cockpit AIOps (`/cz-pm-saude`)

> Leia integralmente `pm/prompts/_comum.md` antes de executar esta etapa.

## Objetivo

Analisar o **Cockpit AIOps de 5 dimensões** calculado pelo `pmctl metrics`, avaliar tendências ao longo de pelo menos `regras.cockpit.tendencia_min_ciclos` ciclos, distinguir **sintoma** de **causa raiz**, cruzar com `pm/estado/raid/` e propor mitigações concretas auditadas em contexto isolado pelo `cz-pm-curador`.

---

## Pré-condições e guarda de modo

1. Valide versão, compatibilidade de modo e integridade do estado:
   ```bash
   python3 pm/scripts/pmctl.py version --json
   python3 pm/scripts/pmctl.py next --check-skill saude --json
   python3 pm/scripts/pmctl.py validate --json
   ```
   - Se retornar `E_MODE_MISMATCH` (ex.: `modo == "portfolio"`), **interrompa imediatamente**.
2. Execute o motor de métricas e consulte o catálogo de placeholders:
   ```bash
   python3 pm/scripts/pmctl.py metrics --json
   python3 pm/scripts/pmctl.py calc render-report --chaves --json
   ```
3. Leia `pm/regras.json` (seção `cockpit`), `pm/metricas/ciclos.csv`, `pm/estado/raid/` e os itens bloqueados/em progresso em `pm/estado/backlog/`.

---

## Procedimento

### 1. Leitura fiel do Cockpit de 5 dimensões (com âncoras de seção obrigatórias)

Estruture o diagnóstico usando **obrigatoriamente** as âncoras HTML correspondentes ao contrato `ref` da ficha `curador-saude`:
1. `<!-- DIM-FLUXO -->` (`fluxo_eficiencia`)
2. `<!-- DIM-QUALIDADE -->` (`qualidade`)
3. `<!-- DIM-DEPENDENCIAS -->` (`dependencias_externas`)
4. `<!-- DIM-ESCOPO -->` (`escopo_entregas`)
5. `<!-- DIM-MARCO -->` (`prontidao_marco`)
6. `<!-- TENDENCIA -->` (análise longitudinal)

- **Regra de `⚪ sem dado` (`W_SEM_DADO_METRICA`):** quando uma métrica ou dimensão vier como `sem_dado`, reporte explicitamente `⚪ sem dado` e explique o motivo (ex.: ausência de data de início em `itens.csv` ou ausência de marcos futuros). **Nunca** converta `sem_dado` em `verde` nem estime um valor manual.

### 2. Análise de tendência (≥ `regras.cockpit.tendencia_min_ciclos` ciclos)

Com base em `pm/metricas/ciclos.csv`:
- Se houver menos de `regras.cockpit.tendencia_min_ciclos` ciclos registrados, declare explicitamente em `<!-- TENDENCIA -->`: `Tendência: insuficiente (abaixo do mínimo configurado em regras.cockpit.tendencia_min_ciclos)` — nunca extrapole tendência a partir de histórico insuficiente.
- Quando houver histórico suficiente, compare taxa de entrega (`entregue/planejado`), saldo de bugs (`bugs_abertos - bugs_fechados`) e `scope_creep`, indicando se cada dimensão está **melhorando**, **estável** ou **deteriorando**.

### 3. Separação obrigatória: Sintoma vs. Causa Raiz + Cruzamento RAID

Para cada dimensão em **amarelo** ou **vermelho**:
1. **Sintoma (métrica observada):** transcreva via placeholder ou referência direta ao JSON do `pmctl metrics`.
2. **Causa raiz (evidência no estado):** investigue o porquê nos arquivos reais (`pm/estado/backlog/*.json`, `pm/estado/raid/*.json`, `pm/metricas/itens.csv`) — por exemplo, dependência externa `D-001` travando `US-003`, ou sobrecarga de WIP em um único membro do time.
3. **Verificação de cobertura no RAID:** todo gargalo estrutural ou blocker recorrente identificado **DEVE** existir em `pm/estado/raid/` com `dono` e `plano_mitigacao`. Se faltar, prepare patch em `pm/.staging/patch-saude-raid.json` (`origem: "saude"`, operações `upsert`/`update_fields`).

### 4. Renderização e curadoria isolada (`cz-pm-curador` + ficha `curador-saude`)

1. Escreva o template do diagnóstico em `pm/.staging/cockpit-tpl.md` usando placeholders `{{...}}` e renderize:
   ```bash
   python3 pm/scripts/pmctl.py calc render-report --template pm/.staging/cockpit-tpl.md --out pm/.staging/cockpit-render.md --json
   ```
2. Se houver patch de RAID, simule em dry-run:
   ```bash
   python3 pm/scripts/pmctl.py apply pm/.staging/patch-saude-raid.json --json
   ```
3. Delegue ao agente isolado `cz-pm-curador` com a ficha `pm/prompts/fichas/curador-saude.md`, passando **apenas arquivos brutos**: `pm/.staging/cockpit-render.md`, a saída JSON bruta de `pmctl metrics --json` (`pm/.staging/metrics.json`), `pm/metricas/ciclos.csv`, `pm/metricas/itens.csv`, `pm/estado/raid/*.json` e `pm/estado/backlog/*.json`.
4. Salve o JSON de achados em `pm/.staging/achados-saude.json`. Corrija todos os achados `P0`/`P1` antes de concluir.
5. Se subagentes isolados não estiverem disponíveis, registre no topo: `Isolamento: não aplicado ([motivo])`.

### 5. Confirmação humana e gravação

1. Apresente ao usuário o diagnóstico completo, os achados do curador e as propostas de mitigação no RAID.
2. Somente após confirmação explícita do usuário:
   - Aplique o patch de RAID (quando houver):
     ```bash
     python3 pm/scripts/pmctl.py apply pm/.staging/patch-saude-raid.json --achados pm/.staging/achados-saude.json --commit --json
     ```
   - Atualize a visão derivada `pm/visoes/cockpit.md` via `render-report --out pm/visoes/cockpit.md`.
   - Execute:
     ```bash
     python3 pm/scripts/pmctl.py validate --json
     python3 pm/scripts/pmctl.py check-events --worktree --json
     ```

---

## Restrições obrigatórias

- **Nunca** altere a cor de uma dimensão calculada pelo `pmctl metrics` nem converta `sem_dado` em `verde`.
- **Nunca** trate o sintoma (ex.: "lead time alto") como causa raiz sem evidência de `backlog/` ou `raid/`.
- **Nunca** execute `git commit`, `git push` ou abra PR.
