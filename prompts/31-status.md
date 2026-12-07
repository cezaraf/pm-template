# Etapa 31 — Status Report Multi-Audiência com Números Ancorados (`/cz-pm-status`)

> Leia integralmente `pm/prompts/_comum.md` antes de executar esta etapa.

## Objetivo

Gerar status reports claros e honestos para até **3 audiências** (`executivo`, `gestor` e `tecnico`), com **100% dos números e datas ancorados** via `pmctl calc render-report`, auditados lexicamente por `pmctl calc text-audit` e curados em contexto isolado pelo `cz-pm-curador` antes da publicação imutável em `pm/eventos/comunicados/`.

---

## Pré-condições e guarda de modo

1. Valide versão, compatibilidade de modo e integridade do estado:
   ```bash
   python3 pm/scripts/pmctl.py version --json
   python3 pm/scripts/pmctl.py next --check-skill status --json
   python3 pm/scripts/pmctl.py validate --json
   ```
   - Se retornar `E_MODE_MISMATCH`, **interrompa imediatamente**.
2. Consulte as métricas atuais e o catálogo oficial de placeholders `{{...}}`:
   ```bash
   python3 pm/scripts/pmctl.py metrics --json
   python3 pm/scripts/pmctl.py calc render-report --chaves --json
   ```
3. Leia `pm/regras.json` (seção `status_reports`: limites de palavras por audiência, `gestor_max_decisoes`, `termos_proibidos_executivo`), `pm/estado/raid/` e `pm/estado/okrs.json` (ou `okrs.externos.json`).

---

## Procedimento

### 1. Seleção da audiência e regras editoriais

Identifique nos argumentos do usuário se o relatório é para `executivo`, `gestor`, `tecnico` ou `todos` (se não especificado e `trilha == "lean"`, gere apenas `gestor`; em `squad`/`programa`, pergunte ou gere os perfis da trilha):

| Audiência (`--tipo`) | Faixa de palavras (`regras.json`) | Foco editorial obrigatório | Proibições estritas |
| --- | --- | --- | --- |
| **`executivo`** | `executivo_min_palavras`–`executivo_max_palavras` | Saúde geral real, impacto em marcos/OKRs, riscos vermelhos e decisões de negócio necessárias | **Zero** termos de `termos_proibidos_executivo`; **nunca** maquiar ou omitir risco vermelho |
| **`gestor`** | `gestor_min_palavras`–`gestor_max_palavras` | Entregas vs. comprometido, previsibilidade, bloqueadores externos e até `gestor_max_decisoes` decisões claras | Não omitir `⚪ sem dado` quando houver `W_SEM_DADO_METRICA`; **nunca** maquiar risco vermelho |
| **`tecnico`** | `tecnico_min_palavras`–`tecnico_max_palavras` | Fluxo (Lead/Cycle Time, WIP), blockers técnicos, qualidade/bugs, dependências e próximos passos da squad | Não inventar métricas ou datas fora dos placeholders; **nunca** omitir risco vermelho |

### 2. Redação do template com placeholders `{{...}}` e âncoras de seção

1. Escreva o rascunho de cada audiência em `pm/.staging/status-<tipo>-tpl.md` utilizando:
   - **Âncoras HTML obrigatórias** (invisíveis na leitura e ignoradas na contagem de palavras, alinhadas ao contrato `ref` da ficha `curador-status`): `<!-- SEC-RESUMO -->`, `<!-- SEC-RISCOS -->`, `<!-- SEC-METRICAS -->`, `<!-- SEC-PRAZO -->` e `<!-- SEC-DECISOES -->`.
   - **Exclusivamente placeholders** listados em `pmctl calc render-report --chaves --json` para todo número operacional, contagem, percentual ou data (ex.: `{{meta.projeto_nome}}`, `{{meta.data_relatorio}}`, `{{f.p85_semanas}}`, `{{marco.M-001.data_alvo}}`, `{{m.taxa_entrega_ultimo_ciclo}}`, `{{okr.O1.KR1.atual}}`).
2. **Atenção a números por extenso:** evite também quantidades escritas por extenso sem lastro no estado (ex.: *"quase metade"*, *"três semanas"* sem correspondência exata).
3. **Regra anti-maquiagem (válida para TODAS as audiências — `executivo`, `gestor` e `tecnico`):** se `saude_geral == "vermelho"` ou houver blocker ativo em `pm/estado/raid/` sem mitigação fechada, o relatório **DEVE** declarar o risco vermelho explicitamente no primeiro parágrafo (`<!-- SEC-RESUMO -->`).

### 3. Auditoria léxica do template e renderização determinística (`pmctl`)

Para cada audiência `<tipo>` (`executivo` | `gestor` | `tecnico`):
1. Execute primeiro a auditoria léxica sobre o **template** (`status-<tipo>-tpl.md`, com placeholders `{{...}}` preservados) para validar faixa de palavras, ausência de jargão proibido e ausência de `[NÚMERO SEM FONTE]`:
   ```bash
   python3 pm/scripts/pmctl.py calc text-audit --arquivo pm/.staging/status-executivo-tpl.md --tipo executivo --json
   ```
   - Ajuste o template até `text-audit` retornar `ok: true` sem violações de faixa de palavras, jargão proibido ou `E_NUMBER_UNGROUNDED`.
2. Renderize o template aprovado expandindo os placeholders oficiais (e confirme que a contagem `palavras` do texto expandido segue dentro da faixa da audiência):
   ```bash
   python3 pm/scripts/pmctl.py calc render-report --template pm/.staging/status-executivo-tpl.md --out pm/.staging/status-executivo-render.md --json
   ```
   - Se retornar `E_NUMBER_UNGROUNDED` ou chave inválida (`E_REF`), corrija o template e repita os passos 3.1 e 3.2.

### 4. Curadoria isolada (`cz-pm-curador` + ficha `curador-status`)

1. Delegue ao agente isolado `cz-pm-curador` com a ficha `pm/prompts/fichas/curador-status.md`, passando **apenas arquivos brutos** (nunca resumos escritos pela sessão atual!):
   - O(s) relatório(s) renderizado(s) (`pm/.staging/status-<tipo>-render.md`).
   - A saída JSON bruta de `pmctl metrics --json` (salva em `pm/.staging/metrics.json`).
   - Os arquivos brutos `pm/estado/projeto.json`, `pm/estado/okrs.json` (ou `okrs.externos.json`) e **todos os arquivos `pm/estado/raid/*.json`**.
   - A audiência alvo (`executivo` | `gestor` | `tecnico`).
2. Salve a saída JSON do curador em `pm/.staging/achados-status.json`.
3. Se `veredito` for `BLOQUEADO` (`P0`, ex.: omissão de risco vermelho, maquiagem executiva, número por extenso inventado) ou `PRECISA_AJUSTES` (`P1`), corrija o template, re-renderize e reavalie até `APROVADO`.
4. Se subagentes isolados não estiverem disponíveis no ambiente, registre em comentário HTML no topo (`<!-- Isolamento: não aplicado ([motivo]) -->`, preservando a contagem de palavras).

### 5. Confirmação humana e publicação imutável

1. Apresente o(s) relatório(s) renderizado(s), o resultado do `text-audit` e o parecer do `cz-pm-curador` ao usuário.
2. Somente após confirmação explícita do usuário:
   - Publique cada relatório aprovado em `pm/eventos/comunicados/<YYYY-MM-DD>-status-<tipo>.md` (via `render-report --out`, que recusa sobrescrever evento existente com `E_IMMUTABLE`).
   - Atualize a visão derivada `pm/visoes/status-<tipo>.md`.
   - Execute:
     ```bash
     python3 pm/scripts/pmctl.py validate --json
     python3 pm/scripts/pmctl.py check-events --worktree --json
     ```

---

## Restrições obrigatórias

- **Nunca** digite um número operacional ou data de previsão fora de placeholder `{{...}}`.
- **Nunca** omita risco vermelho ou blocker ativo em status report (em nenhuma audiência: `executivo`, `gestor` ou `tecnico`).
- **Nunca** sobrescreva um comunicado já publicado em `pm/eventos/comunicados/`.
- **Nunca** execute `git commit`, `git push` ou abra PR.
