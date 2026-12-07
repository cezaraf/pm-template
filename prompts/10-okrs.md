# Etapa 10 — Estratégia e OKRs (`/cz-pm-okrs`)

> Leia integralmente `pm/prompts/_comum.md` antes de executar esta etapa.

## Objetivo

Definir, revisar ou importar Objetivos e Resultados-Chave (OKRs) do ciclo, garantindo foco em **resultados mensuráveis (`outcome`)** com baselines honestos, metas verificáveis, responsáveis reais do time/stakeholders e vínculo rastreável com o backlog — sempre sob crítica adversarial isolada (`cz-pm-critico` + ficha `critico-okrs`) e confirmação humana antes de gravar.

---

## Pré-condições e guarda de modo

1. Valide versão, compatibilidade de modo e integridade do estado:
   ```bash
   python3 pm/scripts/pmctl.py version --json
   python3 pm/scripts/pmctl.py next --check-skill okrs --json
   python3 pm/scripts/pmctl.py validate --json
   ```
   - `okrs` é permitida nos três modos (`standalone`, `integrado`, `portfolio`).
2. Leia os arquivos brutos:
   - `pm/estado/projeto.json` (`modo`, `time`, `stakeholders`, `marcos`).
   - `pm/regras.json`.
   - `pm/estado/okrs.json` ou `pm/estado/okrs.externos.json` (se já existirem).
   - `pm/estado/backlog/*.json` (quando não estiver em modo `portfolio`, para verificar `okr_ids`).

---

## Dois caminhos suportados

### Caminho A — Importação de OKRs externos (herdados de um portfólio)

Quando o projeto recebe OKRs definidos por um repositório de portfólio externo (sem editá-los localmente):

1. Verifique que não existe `pm/estado/okrs.json` local (se ambos coexistirem, `pmctl` bloqueia com `E_DUP` — nunca remova `okrs.json` sem confirmação explícita do usuário).
2. Simule a importação (dry-run):
   ```bash
   python3 pm/scripts/pmctl.py import okrs pm/.staging/okrs-portfolio.json --json
   ```
3. Apresente ao usuário o resumo dos objetivos/KRs importados e, somente após confirmação explícita, aplique:
   ```bash
   python3 pm/scripts/pmctl.py import okrs pm/.staging/okrs-portfolio.json --commit --json
   python3 pm/scripts/pmctl.py validate --json
   ```
   *(O arquivo gerado `pm/estado/okrs.externos.json` é somente leitura no projeto.)*

---

### Caminho B — Definição ou atualização de OKRs locais (`pm/estado/okrs.json`)

#### 1. Estruturação rigorosa (anti-alucinação e outcome vs. output)

1. Consulte o schema oficial antes de montar o JSON candidato:
   ```bash
   python3 pm/scripts/pmctl.py schema okrs --json
   ```
2. Estruture no máximo **3 Objetivos** (`O1`, `O2`, `O3`) com **2 a 4 Key Results** (`O1.KR1`, `O1.KR2`, ...) cada, seguindo rigorosamente:
   - **Outcome acima de output:** cada KR deve medir mudança verificável de comportamento, qualidade, tempo, custo ou adoção (`tipo_medida: "outcome"`), e **não** mera entrega de feature/tarefa (*"lançar tela X"*, *"concluir sprint Y"*). Quando um KR de `output` for estritamente inevitável (ex.: exigência regulatória binária), classifique-o honestamente como `tipo_medida: "output"` com justificativa.
   - **Baseline honesto:** todo KR exige `baseline` numérico vindo de medição real (`pm/metricas/`, histórico ou entrada do usuário). Se ainda não existir medição real, preencha `"baseline": null` e sinalize `[A CONFIRMAR]` — **nunca invente um baseline**.
   - **Datas e responsáveis reais:** `prazo` de cada KR deve estar dentro de `[inicio, fim]` do ciclo; `responsavel` e `dono` devem pertencer a `projeto.json` (`time`/`stakeholders`), nunca genéricos (*"todos"*, *"time"*).
   - **Vínculo com o backlog (exceto `portfolio`):** mapeie quais épicos/histórias (`okr_ids`) sustentam cada KR e sinalize KRs órfãos (sem nenhuma iniciativa conectada).

3. Grave o candidato em `pm/.staging/okrs-candidato.json` (`"origem": "local"`) e o patch correspondente em `pm/.staging/patch-okrs.json` (`"origem": "okrs"`, operação `{"op": "upsert", "entidade": "okrs", "dados": ...}`).

#### 2. Crítica adversarial isolada (`cz-pm-critico` + ficha `critico-okrs`)

1. Delegue ao agente isolado `cz-pm-critico` (somente leitura) com a ficha `pm/prompts/fichas/critico-okrs.md`, passando **apenas os arquivos brutos**:
   - `pm/estado/projeto.json`
   - `pm/regras.json`
   - `pm/estado/backlog/*.json` (quando aplicável)
   - `pm/.staging/okrs-candidato.json`
2. Salve o JSON devolvido pelo crítico em `pm/.staging/achados-okrs.json`.
3. Se `veredito` for `BLOQUEADO` (`P0`) ou `PRECISA_AJUSTES` (`P1`), corrija os OKRs candidatos e reavalie até `APROVADO`.
4. Se o ambiente não suportar subagentes isolados, registre explicitamente `<!-- Isolamento: não aplicado ([motivo]) -->` no resumo apresentado ao usuário.

#### 3. Simulação (`dry-run`), confirmação humana e gravação

1. Valide o patch em modo `dry-run` passando o gate de achados:
   ```bash
   python3 pm/scripts/pmctl.py apply pm/.staging/patch-okrs.json --achados pm/.staging/achados-okrs.json --json
   ```
2. Apresente ao usuário:
   - Tabela de Objetivos, KRs (`baseline → meta`, `atual`, `tipo_medida`, `dono`, `prazo`),
   - Parecer do `cz-pm-critico` (`achados-okrs.json`),
   - Eventuais KRs sem `okr_ids` no backlog ou com `baseline: null` (`[A CONFIRMAR]`).
3. Somente após confirmação explícita do usuário:
   ```bash
   python3 pm/scripts/pmctl.py apply pm/.staging/patch-okrs.json --achados pm/.staging/achados-okrs.json --commit --json
   python3 pm/scripts/pmctl.py validate --json
   ```

---

## Restrições obrigatórias

- **Nunca** invente `baseline`, `atual` ou metas numéricas ausentes da entrada ou dos dados históricos.
- **Nunca** transforme lista de tarefas em KR marcando `tipo_medida: "outcome"`.
- **Nunca** execute `pmctl apply --commit` ou `pmctl import okrs --commit` sem aprovação humana explícita.
- **Nunca** execute `git commit`, `git push` ou abra PR.
