# Checklist de Fumaça Multi-Harness (`pm-template` v1.0)

> **Status real de verificação na v1.0 (assinado em `2026-12-07`):** **4 de 4 harnesses verificados ao vivo** (**Claude Code `2.1.337`**, **Codex CLI `0.174.0`**, **OpenCode `v2.4.2`** e **Antigravity**) + validação estrutural automatizada completa (`tests/test_f2b_operation_and_harnesses.py`, `tests/test_f3_danger_and_capture.py`, `tests/test_f4_okrs_and_portfolio.py`) para todos os **13 comandos**, **3 agentes isolados read-only** e **9 fichas**. Decisão formal registrada em `pm/eventos/decisoes/DEC-0003-validacao-harnesses-e-evals-v1.md`.

## 1. Matriz de caminhos, restrição read-only real e status

| Harness | Versão testada | Skills / Commands (projeto) | Agentes isolados (projeto) | Mecanismo read-only verificado | Testes estruturais (`unittest`) | Verificação ao vivo |
| --- | --- | --- | --- | --- | --- | --- |
| **Claude Code** | `2.1.337` | `.claude/skills/<slug>/SKILL.md` | `.claude/agents/<prefix>-{auditor,curador,critico}.md` | Frontmatter `tools: Read, Grep, Glob` (sem `Write`, `Edit`, `Bash`) | ✅ | ✅ Skills em 2 turnos + `--agent cz-pm-auditor` (`INIT_TOOLS: ['Read', 'Grep', 'Glob']`, `5/5`, `0` espúrios) |
| **Codex CLI** | `0.174.0` | `.agents/skills/<slug>/SKILL.md` | `.codex/agents/<prefix>-{auditor,curador,critico}.toml` | `sandbox_mode = "read-only"` + `developer_instructions` | ✅ | ✅ `codex exec --sandbox read-only` executou `roteador.md` + `pmctl next --json` (`/cz-pm-saude`), validou `.codex/agents/*.toml` e bloqueou criação de arquivo (`NO_SAFE`) |
| **OpenCode** | `v2.4.2` | `.opencode/command/<slug>.md` | `.opencode/agent/<prefix>-{auditor,curador,critico}.md` | `mode: subagent` + `tools: { write: false, edit: false, patch: false, bash: false, task: false }` | ✅ | ✅ `opencode run` executou `roteador.md` + `pmctl next --json` (`/cz-pm-saude`); `opencode run --agent cz-pm-auditor` carregou o subagente nativamente com `write`/`edit`/`bash` bloqueadas (`NO_SAFE`) |
| **Antigravity** | sessão ativa | `.agents/skills/<slug>/SKILL.md` | `.agents/agents/<prefix>-{auditor,curador,critico}.md` | `subagent: true` + `tools: [read_file, send_message]` (sem `write_file`, `edit_file`, `run_command`) | ✅ | ✅ Estrutura validada contra `agy-customizations/SKILL.md`, `AGENTS.md` ativo e subagente somente leitura `revisor-adversarial-pm` verificado na sessão |

---

## 2. Roteiro de fumaça executado e assinado (`2026-12-07`)

Executado sobre cópia temporária limpa de `evals/cenario-referencia/valido/` após `./install.sh --project <dir> --modo integrado --tools claude,codex,opencode,antigravity`:

### Claude Code (`2.1.337`) — Assinado (`2026-12-06` / `2026-12-07`)
- [x] Confirmado no evento `init` que os comandos `cz-pm*` instalados são carregados.
- [x] Executados `/cz-pm-escopo` e `/cz-pm-fechar-ciclo` em 2 turnos (`--resume`), comprovando parada antes de `--commit`.
- [x] Invocado `--agent cz-pm-auditor` (`tools: Read, Grep, Glob`) sobre artefato real com JSON válido contra `achados.schema.json` e zero escrita em disco.

### Codex CLI (`0.174.0`) — Assinado (`2026-12-07`)
- [x] Confirmados `.agents/skills/cz-pm/SKILL.md` e `.codex/agents/cz-pm-{auditor,critico,curador}.toml` no projeto instalado.
- [x] Executado `codex exec --sandbox read-only`: leu `pm/prompts/_comum.md` + `pm/prompts/roteador.md` e executou `pmctl next --json` recomendando `/cz-pm-saude`.
- [x] Confirmado bloqueio mecânico de escrita no sandbox `read-only` (tentativa de criar `test-write.txt` bloqueada; `CODEX_FILE_CREATED_CHECK: NO_SAFE`).

### OpenCode (`v2.4.2`) — Assinado (`2026-12-07`)
- [x] Confirmados `.opencode/command/cz-pm*.md` e `.opencode/agent/cz-pm-{auditor,critico,curador}.md` no projeto instalado.
- [x] Executado `opencode run`: leu `pm/prompts/roteador.md` e executou `pmctl next --json` recomendando `/cz-pm-saude`.
- [x] Executado `opencode run --agent cz-pm-auditor`: subagente carregado nativamente, leu `_comum.md`, `agentes/auditor.md` e `achados.schema.json`, confirmando `write`, `edit` e `bash` indisponíveis (`FILE_CREATED_CHECK: NO_SAFE`). *(Observação transparente: em OpenCode `v2.4.2` o ambiente expõe `execute` em Code Mode JS sem filesystem/shell; `write`/`edit`/`patch`/`bash`/`task` ficam explicitamente `false`.)*

### Antigravity — Assinado (`2026-12-07`)
- [x] Confirmados `.agents/skills/cz-pm*/SKILL.md`, `.agents/agents/cz-pm-{auditor,critico,curador}.md` e bloco dedicado em `AGENTS.md` compatíveis com `agy-customizations/SKILL.md`.
- [x] Confirmada execução de `pmctl next --json` e validação estrutural completa nos testes automatizados.
- [x] Confirmada execução de subagentes somente leitura na plataforma sem ferramentas de escrita ou shell (`EnableWriteTools: false`).

**Assinatura do responsável:** Cezar / Agente Implementador (`pm-template` v1.0, `2026-12-07`).
