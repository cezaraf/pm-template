# Etapa 00 — Setup e Atualização do Projeto (`/cz-pm-setup`)

> Leia integralmente `pm/prompts/_comum.md` antes de executar esta etapa.

## Objetivo

Inicializar a estrutura PM-as-Code (`pm/`) no repositório alvo — ou atualizar `pm/scripts/` e `pm/templates/` com `--atualizar` sem sobrescrever dados do projeto — configurando `projeto.json`, `regras.json`, `.gitattributes`, `pm/.gitignore` e o hook local de `pre-commit` para `pmctl check-events`.

---

## Pré-condições e guarda de modo

1. Localize o `pmctl` e a origem do template:
   - Em instalação `--project`, use `pm/scripts/pmctl.py` e `pm/prompts/`.
   - Em instalação `--global` (quando o projeto ainda não tem `pm/scripts/` ou `pm/prompts/`), use `~/.pm-template/scripts/pmctl.py` e copie `prompts/`, `scripts/` e `templates/` de `~/.pm-template/` para `pm/` durante o setup (e escreva o bloco idempotente em `AGENTS.md` e `@AGENTS.md` em `CLAUDE.md`).
2. Valide o motor:
   ```bash
   python3 pm/scripts/pmctl.py version --json
   ```
   (Ou `python3 ~/.pm-template/scripts/pmctl.py version --json` antes da cópia inicial.)
3. Verifique se o argumento `--atualizar` foi informado.

---

## Fluxo A — Atualização (`--atualizar`)

Quando o usuário invocar `/cz-pm-setup --atualizar`:

1. Confirme que `pm/estado/projeto.json` existe. Caso contrário, oriente executar o Fluxo B (setup inicial).
2. Atualize **exclusivamente**:
   - `pm/prompts/` (a partir de `~/.pm-template/prompts/` ou origem informada).
   - `pm/scripts/pmctl.py` e `pm/scripts/pmctl_lib/` (sem `__pycache__`).
   - `pm/templates/` (preservando `pm/regras.json` atual do projeto).
3. **Nunca sobrescreva** `pm/estado/`, `pm/regras.json`, `pm/eventos/`, `pm/especificacoes/`, `pm/metricas/` ou `pm/publicado/`.
4. Verifique e, se necessário, instale/atualize de forma não destrutiva o hook `.git/hooks/pre-commit` (ver passo 6 do Fluxo B).
5. Execute:
   ```bash
   python3 pm/scripts/pmctl.py version --json
   python3 pm/scripts/pmctl.py validate --json
   ```
6. Reporte a versão anterior/nova do `pmctl`, eventuais avisos de `validate` e encerre sem alterar o estado do projeto.

---

## Fluxo B — Setup Inicial

### 1. Diagnóstico do repositório

1. Verifique se o diretório atual é um repositório Git (`git rev-parse --show-toplevel`). Se não for, avise que Git é obrigatório na v1 e aguarde o usuário inicializar o repositório.
2. Detecte se `sdd/` existe na raiz do repositório:
   - Se existir, leia `sdd/contexto-projeto.md` (somente leitura; ver `pm/prompts/docs/integracao-sdd.md`) para pré-preencher contexto de domínio, stakeholders e gatilhos regulatórios.
   - Recomende `modo: "integrado"`.
   - Caso contrário, ofereça `standalone` (projeto único) ou `portfolio` (agregador multi-projeto).

### 2. Entrevista mínima (pergunte apenas o que faltar)

Colete com o usuário, sem supor valores:
- `id` (slug `^[a-z0-9][a-z0-9-]{1,62}$`) e `nome` do projeto.
- `modo`: `integrado` | `standalone` | `portfolio`.
- `trilha`: `lean` | `squad` | `programa`.
- `fuso_horario`: IANA válido (ex.: `America/Sao_Paulo`, `UTC`).
- `cadencia`: `tipo` (`sprint` | `semanal` | `quinzenal`) e `duracao_dias` (ex.: `14` para sprint quinzenal, `7` para fluxo contínuo semanal).
- `gatilhos` obrigatórios (booleanos explícitos):
  - `dados_pessoais` (LGPD / dados sensíveis — ativa `/cz-pm-compliance` e regra LGPD no `pr-check`).
  - `prazo_regulatorio` (prazo legal/contratual rígido — exige baseline imutável e forecast probabilístico).
  - `dependencia_externa` (fornecedor, hardware ou API de terceiros — exige registro tipo `dependencia` em `pm/estado/raid/`).
- `time`: lista de pessoas (`id`, `pessoa_ref` opcional para cruzamento de portfólio/SPOF, `nome`, `papel`, `capacidade_nominal_horas_ciclo`).
- `stakeholders`: lista (`nome`, `papel`, `tipo` em `negocio | tecnico | usuario_final | juridico_compliance | executivo`).
- `marcos` iniciais (opcionais: `M-001`, título, `data_alvo` `YYYY-MM-DD`, `critico`).
- Se `modo == "portfolio"`: lista `projetos` (`id`, `nome`, `path` relativo ou absoluto apontando para repositórios que publicam `pm/publicado/snapshot.json`).

### 3. Criação da estrutura de diretórios e arquivos base

1. Garanta que `pm/prompts/`, `pm/scripts/` e `pm/templates/` existam no repositório alvo (copiando de `~/.pm-template/` em instalações globais, sem `__pycache__`).
2. Se ainda não existir, garanta de forma idempotente o bloco `<!-- pm-template:begin --> ... <!-- pm-template:end -->` em `AGENTS.md` e a referência `@AGENTS.md` em `CLAUDE.md`.
3. Crie os diretórios:
   - `pm/estado/backlog/`
   - `pm/estado/raid/`
   - `pm/eventos/triagem/`
   - `pm/eventos/baselines/`
   - `pm/eventos/ciclos/`
   - `pm/eventos/atas/`
   - `pm/eventos/decisoes/`
   - `pm/eventos/comunicados/`
   - `pm/especificacoes/` (quando `modo == "standalone"`, versionado no Git para cenários `.feature`)
   - `pm/metricas/`
   - `pm/publicado/`
   - `pm/visoes/`
   - `pm/.staging/`
4. Copie `pm/templates/regras.default.json` para `pm/regras.json` (se ainda não existir) e ajuste limiares apenas se solicitado pelo usuário.
5. Inicialize os CSVs com cabeçalho apenas se não existirem:
   - `pm/metricas/itens.csv`: `id,item_id,de,para,efetivo_em,registrado_em,origem`
   - `pm/metricas/ciclos.csv`: `id,ciclo,inicio,fim,planejado,entregue,bugs_abertos,bugs_fechados,scope_creep`

### 4. Gravação controlada do estado inicial (`pmctl apply`)

1. Consulte o schema exato antes de montar o patch:
   ```bash
   python3 pm/scripts/pmctl.py schema projeto --json
   ```
2. Grave o patch de criação de `projeto` em `pm/.staging/setup-projeto.json` com `origem: "setup"`.
3. Execute simulação (`dry-run`):
   ```bash
   python3 pm/scripts/pmctl.py apply pm/.staging/setup-projeto.json --json
   ```
4. Apresente o resumo ao usuário e, após confirmação, execute o commit no estado:
   ```bash
   python3 pm/scripts/pmctl.py apply pm/.staging/setup-projeto.json --commit --json
   ```

### 5. Higiene Git (`.gitattributes` e `pm/.gitignore`)

1. Em `.gitattributes` na raiz do repositório, garanta de forma idempotente (sem duplicar linhas nem apagar regras existentes):
   ```gitattributes
   pm/metricas/*.csv merge=union
   ```
2. Em `pm/.gitignore`, garanta de forma idempotente:
   ```gitignore
   .staging/
   visoes/
   scripts/**/__pycache__/
   *.pyc
   ```
   **Importante:** `pm/publicado/snapshot.json` **NUNCA** deve entrar no `.gitignore`.

### 6. Hook local de `pre-commit` (`pmctl check-events --install-hook`)

Instale o hook de forma **determinística e não destrutiva** usando o comando oficial do `pmctl` (que resolve o diretório real via `git rev-parse --git-path hooks`, insere o bloco logo após o shebang para nunca ficar abaixo de um `exit 0` pré-existente e recusa com segurança caso o hook existente não seja shell POSIX):
```bash
python3 pm/scripts/pmctl.py check-events --install-hook --json
```
- **Nota obrigatória ao usuário:** informe explicitamente que em projetos `standalone` sem CI configurada, a garantia de imutabilidade de `pm/eventos/` depende deste hook local de `pre-commit` (enquanto em projetos com CI também é verificada no pipeline com `pmctl check-events --base <branch>`). Se o repositório ainda não tiver commit inicial, `check-events --worktree` emitirá `W_SEM_HISTORICO_GIT` até que o usuário crie o primeiro commit.

### 7. Validação final e próximo passo

Execute:
```bash
python3 pm/scripts/pmctl.py validate --json
python3 pm/scripts/pmctl.py next --json
```
Apresente o resultado (deve retornar `ok: true`), liste os arquivos criados e informe o próximo comando sugerido por `pmctl next --json`.

---

## Restrições obrigatórias

- **Nunca** execute `git commit`, `git push` ou abra PR.
- **Nunca** edite `pm/estado/projeto.json` diretamente sem `pmctl apply`.
- Se o repositório alvo usar `sdd/`, **nunca** modifique arquivos dentro de `sdd/`.
