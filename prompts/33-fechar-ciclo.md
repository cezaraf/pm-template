# Etapa 33 — Fechamento de Ciclo, Sincronização SDD e Snapshot (`/cz-pm-fechar-ciclo`)

> Leia integralmente `pm/prompts/_comum.md` antes de executar esta etapa.

## Objetivo

Encerrar um ciclo (sprint Scrum ou cadência Kanban semanal/quinzenal), reconciliar itens concluídos com `sdd/historico/` (no modo `integrado`), gravar a linha oficial em `pm/metricas/ciclos.csv`, recalcular métricas e cockpit de 5 dimensões, revisar RAID e publicar `pm/publicado/snapshot.json`.

---

## Pré-condições e guarda de modo

1. Valide versão, compatibilidade de modo e integridade:
   ```bash
   python3 pm/scripts/pmctl.py version --json
   python3 pm/scripts/pmctl.py next --check-skill fechar-ciclo --json
   python3 pm/scripts/pmctl.py validate --json
   ```
   - Se retornar `E_MODE_MISMATCH`, **interrompa imediatamente**.
2. Leia `pm/estado/projeto.json` (modo, `cadencia.tipo`: `sprint` | `semanal` | `quinzenal`, `fonte_por_campo`) e identifique o ciclo a encerrar (`YYYY-Cnn`, `inicio`, `fim`).

---

## Procedimento

### 1. Reconciliação com `sdd/` (exclusivo do modo `integrado`)

Se `projeto.json → modo == "integrado"`:
- Verifique (somente leitura; ver `pm/prompts/docs/integracao-sdd.md`) os diretórios `sdd/incrementos/[slug]/incremento.yaml` e `sdd/historico/YYYY-MM-DD-[slug]/incremento.yaml` + `relatorio-fechamento.md`.
- Para todo item do backlog com `sdd_slug` cujo incremento foi `consolidado` no SDD mas ainda não está `concluido` em `pm/estado/backlog/`, proponha a transição no patch de fechamento (respeitando `fonte_por_campo.status` e a matriz `regras.fluxo.transicoes_permitidas`).
- Se `pmctl validate` emitiu `W_SDD_STATUS_DIVERGENTE` ou `W_SDD_HISTORICO_DUPLO`, apresente cada caso explicitamente ao usuário.

### 2. Atualização de status e revisão do RAID

1. Confirme com o usuário quais itens do ciclo foram concluídos (com `efetivo_em` real da conclusão), quais ficam para o próximo ciclo (`carry-over`) e quais foram bloqueados/descartados.
2. Revise `pm/estado/raid/`:
   - Riscos materializados viram issues (`I-NNN`); mitigações concluídas podem ser marcadas como `fechado`.
   - Bloqueadores ativos (`bloqueador: true`) devem ter `dono` e `plano_mitigacao` definidos.
3. Grave o patch consolidado em `pm/.staging/patch-fechar-<ciclo>.json` com `origem: "fechar-ciclo"` (lembrando que `pmctl apply` também registra automaticamente as transições em `pm/metricas/itens.csv`).
4. Simule e, após confirmação humana, aplique:
   ```bash
   python3 pm/scripts/pmctl.py apply pm/.staging/patch-fechar-<ciclo>.json --json
   python3 pm/scripts/pmctl.py apply pm/.staging/patch-fechar-<ciclo>.json --commit --json
   ```

### 3. Registro do ciclo em `pm/metricas/ciclos.csv`

Adapte os parâmetros ao `cadencia.tipo` do projeto:
- **Scrum (`sprint`):** informe `--planejado` (itens comprometidos no plano do ciclo) e `--entregue` (itens concluídos no ciclo), ou deixe o `pmctl` derivar dos itens marcados com `ciclo == "<ciclo>"`.
- **Kanban (`semanal` | `quinzenal`):** registre o recorte do período (`--inicio`, `--fim`), os itens entregues na janela (`--entregue` / throughput do período) e `--planejado` igual à meta ou itens puxados no período (explicitando que é cadência Kanban nas notas do fechamento).
- Informe também `--bugs-abertos`, `--bugs-fechados` e `--scope-creep` confirmados pelo usuário.

1. Execute simulação (`dry-run`):
   ```bash
   python3 pm/scripts/pmctl.py metrics fechar-ciclo \
     --ciclo <YYYY-Cnn> --inicio <YYYY-MM-DD> --fim <YYYY-MM-DD> \
     --bugs-abertos <N> --bugs-fechados <N> --scope-creep <N> --json
   ```
2. Após confirmação humana, grave com `--commit`:
   ```bash
   python3 pm/scripts/pmctl.py metrics fechar-ciclo \
     --ciclo <YYYY-Cnn> --inicio <YYYY-MM-DD> --fim <YYYY-MM-DD> \
     --bugs-abertos <N> --bugs-fechados <N> --scope-creep <N> --commit --json
   ```

### 4. Recálculo de métricas, publicação de snapshot e registro de encerramento

1. Recalcule Flow Metrics e Cockpit de 5 dimensões:
   ```bash
   python3 pm/scripts/pmctl.py metrics --json
   ```
2. Publique o snapshot versionável (`pm/publicado/snapshot.json`) com `--seed` reprodutível:
   ```bash
   python3 pm/scripts/pmctl.py export snapshot --seed 42 --commit --json
   ```
3. Grave o template do resumo de fechamento em `pm/.staging/fechamento-<ciclo>.md` usando placeholders consultados em `pmctl calc render-report --chaves --json` e renderize o evento imutável final via:
   ```bash
   python3 pm/scripts/pmctl.py calc render-report --template pm/.staging/fechamento-<ciclo>.md --out pm/eventos/ciclos/<ciclo>/fechamento.md --json
   ```
   O fechamento deve conter:
   - Métricas do ciclo (Lead Time, Cycle Time, Throughput, Previsibilidade/WIP, Cockpit 5 dimensões — preservando `⚪ sem dado` quando houver `W_SEM_DADO_METRICA`).
   - Itens entregues vs. carry-over e motivos objetivos.
   - Lições aprendidas e ações concretas para o próximo ciclo (com dono e prazo ou `[A CONFIRMAR]`).
4. Execute a verificação final obrigatória (validando estado e ausência de edição em eventos já commitados na árvore de trabalho; o hook `pre-commit` valida `--staged` no momento do commit):
   ```bash
   python3 pm/scripts/pmctl.py validate --json
   python3 pm/scripts/pmctl.py check-events --worktree --json
   ```

---

## Restrições obrigatórias

- **Nunca** edite `pm/metricas/ciclos.csv`, `pm/metricas/itens.csv` ou `pm/publicado/snapshot.json` manualmente — use exclusivamente os comandos `pmctl` acima.
- **Nunca** altere um arquivo de fechamento já existente em `pm/eventos/ciclos/`.
- **Nunca** escreva dentro de `sdd/`.
- **Nunca** execute `git commit`, `git push` ou abra PR.
