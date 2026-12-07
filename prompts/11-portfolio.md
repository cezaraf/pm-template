# Etapa 11 — Governança de Portfólio Multi-Projeto (`/cz-pm-portfolio`)

> Leia integralmente `pm/prompts/_comum.md` antes de executar esta etapa.

## Objetivo

Consolidar o painel executivo multi-projeto a partir **exclusivamente** dos snapshots publicados (`pm/publicado/snapshot.json`) de cada projeto listado em `pm/estado/projeto.json`, detectar snapshots desatualizados (`E_STALE_SNAPSHOT` → `⚪ sem_dado`), schemas incompatíveis (`E_VERSION` → `incompativel`) e riscos transversais de ponto único de falha (`pessoa_ref` alocada em 2 ou mais projetos — SPOF), aplicando curadoria isolada via `cz-pm-curador` (`curador-portfolio`).

---

## Pré-condições e guarda de modo

1. Valide versão, compatibilidade de modo e integridade do estado:
   ```bash
   python3 pm/scripts/pmctl.py version --json
   python3 pm/scripts/pmctl.py next --check-skill portfolio --json
   python3 pm/scripts/pmctl.py validate --json
   ```
   - Se `modo != "portfolio"`, o `pmctl` retorna `E_MODE_MISMATCH` — **interrompa imediatamente** e oriente o usuário sobre os modos disponíveis.
2. Leia os arquivos brutos:
   - `pm/estado/projeto.json` (lista `projetos[]`, `stakeholders`, `time`).
   - `pm/regras.json` (seções `portfolio`: `max_idade_snapshot_dias`, `verde_min_proporcional`, `amarelo_min_proporcional`, `max_pautas_reuniao`; e `status_reports.termos_proibidos_executivo`).
   - `pm/estado/okrs.json` (se houver OKRs de portfólio para cálculo do progresso proporcional do ciclo).

---

## Procedimento

### 1. Agregação determinística (`pmctl export portfolio`)

Execute o motor único (use `--agora <ISO-8601>` se informado pelo usuário; caso contrário omita para usar o relógio atual):
```bash
python3 pm/scripts/pmctl.py export portfolio --json
```
- **Atenção ao código de saída:** quando existir qualquer erro de contrato (`E_STALE_SNAPSHOT`, `E_VERSION` ou `E_DATE_ORDER`), `pmctl export portfolio --json` retorna código de saída `1` (`ok: false`), **preservando integralmente** `data.scorecard`, `data.riscos_transversais_spof` e `data.pautas_reuniao` no envelope JSON para montagem do painel.
- **Nunca** leia arquivos internos `pm/estado/backlog/*.json` ou `pm/estado/raid/*.json` de projetos-filhos diretamente; a fronteira contratual do portfólio é exclusivamente `pm/publicado/snapshot.json`.
- **Nunca** omita nem reclassifique os erros devolvidos pelo motor:
  - `E_STALE_SNAPSHOT` → projeto **obrigatório** como `⚪ sem_dado` (nunca promova snapshot velho para `verde` ou `amarelo`).
  - `E_VERSION` ou snapshot inválido → projeto **obrigatório** como `incompativel` e entra em pauta obrigatória.
  - `E_DATE_ORDER` (`gerado_em` no futuro) → projeto `incompativel`.
- Observe também `data.riscos_transversais_spof[]`, `data.pautas_reuniao[]` (limitado a `regras.portfolio.max_pautas_reuniao`) e `data.reuniao_dispensavel_silencio_ok`.

### 2. Redação do painel consolidado (`pm/.staging/portfolio-painel.md`)

Gere o relatório consolidado preservando **100%** dos números, cores, motivos e SPOFs devolvidos por `pmctl export portfolio --json` — usando linguagem executiva clara **livre dos termos listados em `regras.json → status_reports.termos_proibidos_executivo`** (os números vêm diretamente do JSON oficial de `export portfolio` e serão auditados pelo `cz-pm-curador`, sem depender de `render-report` de projeto único) — e incluindo **obrigatoriamente** as âncoras HTML exigidas pela ficha `curador-portfolio`:

- `<!-- PF-SCORECARD -->` — tabela de todos os projetos com `projeto_id`, `projeto_nome`, status exato (`🟢 verde`, `🟡 amarelo`, `🔴 vermelho`, `⚪ sem_dado`, `⛔ incompativel`) e motivo oficial.
- `<!-- PF-SPOF -->` — lista explícita de todas as pessoas em `riscos_transversais_spof` (com `pessoa_ref`, nome e todos os projetos simultâneos) e recomendação de mitigação/redistribuição; ou declaração explícita de ausência quando o array estiver vazio.
- `<!-- PF-PAUTAS -->` — pautas prioritárias de decisão (respeitando `max_pautas_reuniao` e ordem de severidade: `incompativel` → `vermelho` → `sem_dado`), cada uma com pedido de decisão claro ao patrocinador.
- `<!-- PF-REUNIAO -->` — decisão explícita sobre reunião síncrona:
  - Se `reuniao_dispensavel_silencio_ok == true`: declare que a reunião semanal é **dispensável** (política *silêncio = tudo no trilho*).
  - Se `reuniao_dispensavel_silencio_ok == false`: convoque pauta focada **exclusivamente** nos itens de `pautas_reuniao` e SPOFs críticos.

### 3. Curadoria isolada (`cz-pm-curador` + ficha `curador-portfolio`)

1. Salve a saída JSON do `pmctl export portfolio --json` em `pm/.staging/portfolio-dados.json`.
2. Delegue ao agente isolado `cz-pm-curador` (somente leitura) com a ficha `pm/prompts/fichas/curador-portfolio.md`, passando **apenas os arquivos brutos**:
   - `pm/estado/projeto.json`
   - `pm/regras.json`
   - `pm/.staging/portfolio-dados.json`
   - `pm/.staging/portfolio-painel.md`
3. Salve o JSON devolvido pelo curador em `pm/.staging/achados-portfolio.json`.
4. Se `veredito` for `BLOQUEADO` (`P0`) ou `PRECISA_AJUSTES` (`P1`), corrija o painel e reavalie até `APROVADO`.
5. Se o ambiente não suportar subagentes isolados, registre `<!-- Isolamento: não aplicado ([motivo]) -->` no topo do documento.

### 4. Confirmação humana e publicação

1. Apresente o painel consolidado e o parecer do `cz-pm-curador` ao usuário.
2. Somente após confirmação explícita do usuário:
   - Publique a visão viva em `pm/visoes/portfolio.md` (pode sobrescrever `pm/visoes/`).
   - Arquive a edição imutável do ciclo em `pm/eventos/comunicados/<YYYY-MM-DD>-portfolio.md` (sem sobrescrever arquivo existente em `pm/eventos/`).
   - Execute a verificação final:
     ```bash
     python3 pm/scripts/pmctl.py validate --json
     python3 pm/scripts/pmctl.py check-events --worktree --json
     ```

---

## Restrições obrigatórias

- **Nunca** trate um projeto com `E_STALE_SNAPSHOT` (`sem_dado`) como `verde` ou `amarelo`, nem omita projetos `incompativel`.
- **Nunca** omita uma pessoa listada em `riscos_transversais_spof`.
- **Nunca** declare reunião dispensável quando `reuniao_dispensavel_silencio_ok == false`.
- **Nunca** leia diretamente `pm/estado/backlog/` ou `pm/estado/raid/` de projetos-filhos — use somente `pm/publicado/snapshot.json` via `pmctl export portfolio`.
- **Nunca** execute `git commit`, `git push` ou abra PR.
