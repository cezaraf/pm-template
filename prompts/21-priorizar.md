# Etapa 21 — Priorização Determinística RICE + WSJF (`/cz-pm-priorizar`)

> Leia integralmente `pm/prompts/_comum.md` antes de executar esta etapa.

## Objetivo

Coletar e confirmar entradas de priorização (`reach`, `impact`, `confidence`, `business_value`, `time_criticality`, `risk_reduction`, `calibrado_em`), executar o cálculo **100% determinístico** via `pmctl calc rice-wsjf`, analisar divergências entre RICE e WSJF (Dupla Convergência) e verificar o alinhamento com OKRs.

---

## Pré-condições e guarda de modo

1. Valide versão e compatibilidade de modo:
   ```bash
   python3 pm/scripts/pmctl.py version --json
   python3 pm/scripts/pmctl.py next --check-skill priorizar --json
   ```
   - Se retornar `E_MODE_MISMATCH`, **interrompa imediatamente**.
2. Valide a integridade atual do estado:
   ```bash
   python3 pm/scripts/pmctl.py validate --json
   ```
3. Leia `pm/estado/projeto.json`, `pm/regras.json`, os arquivos em `pm/estado/backlog/` e, se existir, `pm/estado/okrs.json` (ou `okrs.externos.json`).

---

## Procedimento

### 1. Diagnóstico de entradas de priorização

1. Inspecione os itens elegíveis (agrupados por **nível/tipo**: nunca misture `epico` com `story` no mesmo ranking).
2. Liste claramente:
   - Itens **sem** bloco `priorizacao` ou sem base de tamanho (`estimativa` nem `tamanho_inicial`).
   - Itens com `priorizacao.estado == "proposto"` (ainda não confirmados por humano — geram aviso `W_INPUT_PROPOSTO`).
   - Itens com `calibrado_em` divergente no mesmo nível (> 25% dispara `W_CALIBRACAO_WSJF`).
3. Para itens sem entradas, **proponha** valores iniciais justificados (`estado: "proposto"`, preenchendo `justificativa_impact` e `justificativa_confidence` e usando a data atual em `calibrado_em`):
   - `reach`: usuários/eventos impactados por ciclo (número `>= 0`).
   - `impact`: escala fechada `0.25 | 0.5 | 1 | 2 | 3`.
   - `confidence`: `0` a `100` (%).
   - `business_value`, `time_criticality`, `risk_reduction`: inteiros `1` a `10` (escala relativa dentro do mesmo nível).
4. **Regra crítica de governança:**
   - **Nunca** marque `estado: "confirmado"` por conta própria — somente após revisão e confirmação explícita do usuário.
   - **Nunca** grave scores calculados (`rice`, `wsjf`, `cod`, `rank_combinado`) dentro de `pm/estado/backlog/*.json` (o schema rejeita e `_comum.md` proíbe).

### 2. Gravação das entradas via `pmctl apply`

1. Se houver inclusões ou ajustes de entradas, grave o patch em `pm/.staging/patch-priorizacao.json` (`origem: "priorizar"`).
2. Rode simulação e apresente o diff ao usuário:
   ```bash
   python3 pm/scripts/pmctl.py apply pm/.staging/patch-priorizacao.json --json
   ```
3. Após confirmação humana, aplique:
   ```bash
   python3 pm/scripts/pmctl.py apply pm/.staging/patch-priorizacao.json --commit --json
   ```

### 3. Cálculo determinístico (obrigatório via `pmctl`)

Execute o cálculo oficial por nível (ex.: `--tipo story` ou sem filtro para todos os níveis):
```bash
python3 pm/scripts/pmctl.py calc rice-wsjf --json
```
Se quiser filtrar um nível específico:
```bash
python3 pm/scripts/pmctl.py calc rice-wsjf --tipo story --json
```

**Proibição absoluta:** nunca recalcule RICE, Effort, Job Size, CoD ou WSJF "de cabeça". Use exclusivamente os valores retornados no campo `data` do JSON acima.

### 4. Análise de Dupla Convergência e Alinhamento com OKRs

Com base estrita no JSON retornado pelo `pmctl calc rice-wsjf`:
1. **Tabela de ranking por nível:** apresente `rank_combinado`, `id`, `titulo`, `rice`, `rank_rice`, `wsjf`, `rank_wsjf`, `cod`, `dias_base`, `estado` (`proposto`/`confirmado`).
2. **Inversões RICE vs. WSJF:** destaque itens onde `|rank_rice - rank_wsjf| >= 2` e explique o trade-off de negócio (ex.: alto custo de atraso/risco regulatório elevando WSJF vs. alto alcance/volume elevando RICE).
3. **Alinhamento com OKRs:** sinalize itens no topo do ranking com `alinhamento_okr == "nao_alinhado"` ou `okr_ids` vazio quando o projeto possui OKRs ativos, questionando se são dívida técnica/compliance necessária ou desvio de foco.
4. **Avisos emitidos pelo `pmctl`:** reporte explicitamente `W_INPUT_PROPOSTO` e `W_CALIBRACAO_WSJF` se presentes no envelope JSON.

### 5. Geração da visão (números ancorados via `pmctl`)

1. Para indicadores globais do projeto, use placeholders consultados via `pmctl calc render-report --chaves --json` e renderize a visão em `pm/visoes/priorizacao.md`:
   ```bash
   python3 pm/scripts/pmctl.py calc render-report --template pm/.staging/priorizacao-tpl.md --out pm/visoes/priorizacao.md --json
   ```
   A tabela por item deve transcrever estritamente os números devolvidos pelo JSON de `pmctl calc rice-wsjf --json` (sem arredondar ou recalcular manualmente).
2. Finalize validando o estado:
   ```bash
   python3 pm/scripts/pmctl.py validate --json
   ```

---

## Restrições obrigatórias

- **Nunca** calcule RICE ou WSJF manualmente nem escreva scores em `pm/estado/`.
- **Nunca** promova `estado: "proposto"` para `"confirmado"` sem resposta explícita do usuário.
- **Nunca** execute `git commit`, `git push` ou abra PR.
