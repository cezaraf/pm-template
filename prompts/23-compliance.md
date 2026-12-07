# Etapa 23 — Compliance, LGPD e Governança de PR (`/cz-pm-compliance`)

> Leia integralmente `pm/prompts/_comum.md` antes de executar esta etapa.

## Objetivo

Mapear gatilhos regulatórios e de privacidade (LGPD, dados sensíveis, prazos regulatórios e governança técnica de Pull Requests), produzir um checklist verificável dentro dos limites de `pm/regras.json`, configurar os workflows endurecidos do `Danger.js` sobre `pmctl pr-check` (quando em modo `integrado`) e auditar o resultado em contexto isolado via `cz-pm-auditor` (`auditor-compliance`).

---

## Pré-condições e guarda de modo

1. Valide versão, compatibilidade de modo e integridade do estado:
   ```bash
   python3 pm/scripts/pmctl.py version --json
   python3 pm/scripts/pmctl.py next --check-skill compliance --json
   python3 pm/scripts/pmctl.py validate --json
   ```
   - Se retornar `E_MODE_MISMATCH` (ex.: `modo == "portfolio"`), **interrompa imediatamente**.
2. Leia os arquivos brutos:
   - `pm/estado/projeto.json` (`modo`, `gatilhos`: `dados_pessoais`, `prazo_regulatorio`, `dependencia_externa`, `time`, `stakeholders`).
   - `pm/regras.json` (seções `compliance` — `max_bloqueadores`, `max_operacionais`, `max_informativos`, `max_total` — e `pr_check`).
   - `pm/estado/backlog/*.json` e `pm/estado/raid/*.json`.

---

## Procedimento

### 1. Diagnóstico de gatilhos regulatórios e escopo de privacidade

1. Verifique `projeto.json → gatilhos`:
   - **`dados_pessoais: true`:** obrigatório mapear base legal (Lei 13.709/2018 — LGPD, Art. 7 ou Art. 11 para dados sensíveis de saúde/biométricos), finalidade específica, prazo de retenção/descarte (ou `[A CONFIRMAR]`), direitos do titular (Art. 18), encarregado/DPO (ou `[A CONFIRMAR]`), controle de acesso/criptografia/mascaramento em logs e exigência de checklist LGPD nos PRs que alteram `regras.pr_check.arquivos_criticos`.
   - **`prazo_regulatorio: true`:** exige baseline imutável em `pm/eventos/baselines/` e monitoramento probabilístico P85 antes da data regulatória.
   - **`dependencia_externa: true`:** exige verificação de cláusula de proteção de dados/DPA e SLA para operadores externos cadastrados em `D-NNN` no RAID.
2. **Proibição de inventar controles ou pareceres jurídicos:** nunca declare um requisito legal como "atendido" sem evidência verificável no repositório; quando faltar definição do Jurídico/DPO, marque explicitamente `[A CONFIRMAR]`.

### 2. Elaboração do checklist estruturado (`pm/.staging/compliance-checklist.md`)

Estruture o checklist em 3 níveis respeitando os limites de `pm/regras.json → compliance` (`max_bloqueadores`, `max_operacionais`, `max_informativos`, `max_total`), usando **obrigatoriamente** os identificadores de item exigidos pela ficha `auditor-compliance` (`BLK-01`, `OPE-01`, `INF-01`, `LGPD-01`, `PR-01`):

- **Bloqueadores (`BLK-NN` / `LGPD-NN`, até `max_bloqueadores`):** itens que impedem go-live ou merge (ex.: base legal LGPD, consentimento/aviso de privacidade, criptografia e logs sem PII, 2 aprovadores em arquivos críticos).
- **Operacionais (`OPE-NN`, até `max_operacionais`):** controles de processo (ex.: revisão de retenção, DPA de operador externo `D-NNN`, plano de resposta a incidentes).
- **Informativos (`INF-NN`, até `max_informativos`):** evidências de auditoria e trilha de rastreabilidade (`pmctl check-events`).

Valide a contagem de itens e ausência de números sem fonte via `pmctl`:
```bash
python3 pm/scripts/pmctl.py calc text-audit --arquivo pm/.staging/compliance-checklist.md --tipo compliance --json
```
Corrija até retornar `ok: true`.

### 3. Governança de PR (`Danger.js` sobre `pmctl pr-check`, quando aplicável)

1. Se o argumento `--pr <arquivo.json>` for informado, execute diretamente o motor único (nota: quando `gatilhos.dados_pessoais == true`, o bloqueio automático `checklist_lgpd` exige linha `- [x] ... LGPD` em PRs que modificam caminhos listados em `regras.pr_check.arquivos_criticos`):
   ```bash
   python3 pm/scripts/pmctl.py pr-check --input pm/.staging/pr-exemplo.json --json
   ```
2. Em projetos `integrado` com GitHub Actions, prepare (para confirmação humana no passo 5) a adoção dos templates endurecidos em `pm/templates/danger/`:
   - `pm/templates/danger/dangerfile.js` (apresentador fino sobre `pmctl pr-check --json`, sem shell interpolation).
   - `pm/templates/danger/package.json` + `package-lock.json` (`npm ci --ignore-scripts`).
   - `.github/workflows/pm-ci.yml` (copiado de `pm/templates/danger/ci.yml`: `pull_request` somente leitura, ações pinadas por SHA, `pmctl validate`, `pmctl check-events --base`, `danger ci --text-only`).
   - `.github/workflows/pm-post-danger-comment.yml` (copiado de `pm/templates/danger/post-danger-comment.yml`: `workflow_run` isolado com verificação de `head_sha`, sem `pull_request_target`).

### 4. Auditoria isolada (`cz-pm-auditor` + ficha `auditor-compliance`)

1. Delegue ao agente isolado `cz-pm-auditor` (somente leitura) com a ficha `pm/prompts/fichas/auditor-compliance.md`, passando **apenas os arquivos brutos**:
   - `pm/estado/projeto.json`
   - `pm/regras.json`
   - `pm/estado/backlog/*.json`
   - `pm/estado/raid/*.json`
   - `pm/.staging/compliance-checklist.md`
2. Salve a saída JSON do auditor em `pm/.staging/achados-compliance.json`.
3. Se `veredito` for `BLOQUEADO` (`P0`) ou `PRECISA_AJUSTES` (`P1`), corrija todos os achados e reaudite antes de prosseguir.
4. Se subagentes isolados não estiverem disponíveis no ambiente, registre em comentário HTML no topo (`<!-- Isolamento: não aplicado ([motivo]) -->`).

### 5. Confirmação humana, promoção imutável e atualização de RAID

1. Apresente ao usuário o checklist validado, o parecer do `cz-pm-auditor`, eventuais riscos regulatórios a registrar no RAID (`pm/.staging/patch-compliance-raid.json` com `"origem": "revisao"`, validado via `pmctl apply` dry-run) e (se `integrado`) a proposta de instalação dos workflows de Danger.js.
2. Somente após confirmação explícita do usuário:
   - Promova o checklist aprovado para `pm/eventos/triagem/<YYYY-MM-DD>-compliance.md` (sem sobrescrever arquivo existente).
   - Se houver patch de RAID aprovado:
     ```bash
     python3 pm/scripts/pmctl.py apply pm/.staging/patch-compliance-raid.json --achados pm/.staging/achados-compliance.json --commit --json
     ```
   - Execute a validação final:
     ```bash
     python3 pm/scripts/pmctl.py validate --json
     python3 pm/scripts/pmctl.py check-events --worktree --json
     ```

---

## Restrições obrigatórias

- **Nunca** use `pull_request_target` nem interpole título/corpo de PR em comandos de shell nos workflows.
- **Nunca** marque item legal/LGPD como `[x]` sem evidência concreta no repositório ou aprovação humana registrada.
- **Nunca** ultrapasse `regras.compliance.max_total` itens no checklist.
- **Nunca** execute `git commit`, `git push` ou abra PR.
