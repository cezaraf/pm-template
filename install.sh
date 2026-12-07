#!/usr/bin/env bash
#
# Instalador do PM Template — Gestão de Projetos as Code (PM-as-Code)
#
# Instala o fluxo PM-as-Code (prompts canônicos, pmctl Python stdlib, templates
# e adaptadores de skills/commands/agents) em Claude Code, Codex, OpenCode e
# Antigravity, em escopo global ou por projeto.
#
# Uso:
#   ./install.sh --project [dir] [--modo standalone|integrado|portfolio|todos]
#   ./install.sh --global [--tools claude,codex,opencode,antigravity]
#   ./install.sh --project [dir] --uninstall
#
set -euo pipefail

REPO_EXPLICIT=0
[ -n "${PM_REPO:-}" ] && REPO_EXPLICIT=1
REPO="${PM_REPO:-cezaraf/pm-template}"
REF="main"
REF_EXPLICIT=0
SCOPE=""            # global | project
PROJECT_DIR=""
MODO=""             # standalone | integrado | portfolio | todos
TOOLS="claude,codex,opencode,antigravity"
UNINSTALL=0
DRY_RUN=0

# Prompts mínimos obrigatórios (ciclo core F2a) e catálogo completo (F2a–F4)
PROMPTS_REQUIRED="roteador 00-setup 20-escopo 21-priorizar 22-planejar 33-fechar-ciclo"
PROMPTS_ALL="roteador 00-setup 10-okrs 11-portfolio 20-escopo 21-priorizar 22-planejar 23-compliance 30-ata 31-status 32-saude 33-fechar-ciclo 34-capturar"
ACTIVE_PROMPTS=""
INACTIVE_PROMPTS=""

# 3 agentes isolados por postura cognitiva (prompts/agentes/{auditor,curador,critico}.md)
AGENT_ROLES="auditor curador critico"
ACTIVE_AGENTS=""

# Prefixo padrão dos comandos/skills/agentes (ex.: /cz-pm, /cz-pm-setup, cz-pm-auditor)
PREFIX="${PM_PREFIX:-cz-pm}"

MARKER_BEGIN="<!-- pm-template:begin -->"
MARKER_END="<!-- pm-template:end -->"
CLAUDE_MARKER_BEGIN="<!-- pm-template-claude:begin -->"
CLAUDE_MARKER_END="<!-- pm-template-claude:end -->"

# ---------------------------------------------------------------- utilitários

info()  { printf '\033[1;34m==>\033[0m %s\n' "$*"; }
ok()    { printf '\033[1;32m ok \033[0m %s\n' "$*"; }
warn()  { printf '\033[1;33mavis\033[0m %s\n' "$*" >&2; }
die()   { printf '\033[1;31merro\033[0m %s\n' "$*" >&2; exit 1; }

run() {
  if [ "$DRY_RUN" -eq 1 ]; then
    printf '\033[2m[dry-run]\033[0m %s\n' "$*"
  else
    "$@"
  fi
}

note_done() {
  if [ "$DRY_RUN" -eq 1 ]; then
    printf '\033[2m[dry-run]\033[0m faria: %s\n' "$*"
  else
    ok "$*"
  fi
}

write_file() {
  local path="$1"
  if [ "$DRY_RUN" -eq 1 ]; then
    printf '\033[2m[dry-run]\033[0m escreveria %s\n' "$path"
    cat >/dev/null
  else
    mkdir -p "$(dirname "$path")"
    cat >"$path"
  fi
}

usage() {
  cat <<'EOF'
Instalador do PM Template — Gestão de Projetos as Code (PM-as-Code) para
Claude Code, Codex, OpenCode e Antigravity (Python 3.9+ stdlib, zero pip).

Uso:
  ./install.sh [flags]
  curl -fsSL https://raw.githubusercontent.com/cezaraf/pm-template/main/install.sh | bash -s -- [flags]

Flags:
  --global                  escopo global (home do usuário: ~/.pm-template/)
  --project [dir]           escopo por projeto (default: raiz git do diretório atual)
  --modo MODO               standalone | integrado | portfolio | todos (default: detecta projeto.json ou todos)
  --tools LISTA             claude,codex,opencode,antigravity (default: os quatro)
  --ref REF                 branch ou tag do template (default: main)
  --uninstall               remove artefatos PM instalados (preserva pm/estado, pm/eventos, pm/metricas, pm/visoes, pm/publicado)
  --dry-run                 mostra o que seria feito, sem escrever
  -h | --help               esta ajuda

Env:
  PM_PREFIX                 prefixo dos comandos/skills/agentes (default: cz-pm)
  PM_REPO                   repositório GitHub de origem (default: cezaraf/pm-template)
EOF
  exit 0
}

skill_slug() {
  case "$1" in
    roteador)        echo "$PREFIX" ;;
    00-setup)        echo "$PREFIX-setup" ;;
    10-okrs)         echo "$PREFIX-okrs" ;;
    11-portfolio)    echo "$PREFIX-portfolio" ;;
    20-escopo)       echo "$PREFIX-escopo" ;;
    21-priorizar)    echo "$PREFIX-priorizar" ;;
    22-planejar)     echo "$PREFIX-planejar" ;;
    23-compliance)   echo "$PREFIX-compliance" ;;
    30-ata)          echo "$PREFIX-ata" ;;
    31-status)       echo "$PREFIX-status" ;;
    32-saude)        echo "$PREFIX-saude" ;;
    33-fechar-ciclo) echo "$PREFIX-fechar-ciclo" ;;
    34-capturar)     echo "$PREFIX-capturar" ;;
    *)               die "prompt desconhecido: $1" ;;
  esac
}

step_desc() {
  case "$1" in
    roteador)        echo "PM Roteador — Consulta pmctl next e indica a próxima etapa segura do projeto" ;;
    00-setup)        echo "PM Setup — Inicializa ou atualiza a estrutura pm/, pmctl, regras e hooks Git" ;;
    10-okrs)         echo "PM OKRs — Define e valida Objetivos e Resultados-Chave conectados ao backlog" ;;
    11-portfolio)    echo "PM Portfólio — Agrega snapshots multi-projeto, scorecard de frescor e SPOF" ;;
    20-escopo)       echo "PM Escopo — Decompõe épicos em histórias INVEST, critérios de aceite e RAID inicial" ;;
    21-priorizar)    echo "PM Priorizar — Calcula RICE e WSJF via pmctl, analisa divergências e alinha OKRs" ;;
    22-planejar)     echo "PM Planejar — Executa PERT, caminho crítico CPM, capacidade e Monte Carlo via pmctl" ;;
    23-compliance)   echo "PM Compliance — Mapeia gatilhos regulatórios (LGPD/pagamentos/IA) e governança de PR" ;;
    30-ata)          echo "PM Ata — Processa transcrição/notas, gera ata imutável e separa decisões confirmadas" ;;
    31-status)       echo "PM Status — Gera status report para 3 públicos com números ancorados via render-report" ;;
    32-saude)        echo "PM Saúde — Analisa cockpit AIOps de 5 dimensões, tendência e causas raiz com RAID" ;;
    33-fechar-ciclo) echo "PM Fechar Ciclo — Fecha sprint/cadência, sincroniza SDD, atualiza métricas e publica snapshot" ;;
    34-capturar)     echo "PM Capturar — Classifica entrada em linguagem natural com score de confiança e roteia" ;;
    *)               echo "Etapa da metodologia PM-as-Code" ;;
  esac
}

step_arg_hint() {
  case "$1" in
    roteador)        echo "[opcional: contexto]" ;;
    00-setup)        echo "[--atualizar] [standalone|integrado|portfolio]" ;;
    10-okrs)         echo "[trimestre ou contexto]" ;;
    11-portfolio)    echo "[--agora ISO-8601]" ;;
    20-escopo)       echo "[briefing, épico ou caminho]" ;;
    21-priorizar)    echo "[escopo ou filtro]" ;;
    22-planejar)     echo "[ciclo ou horizonte]" ;;
    23-compliance)   echo "[--pr ou escopo regulatório]" ;;
    30-ata)          echo "[caminho da transcrição ou notas]" ;;
    31-status)       echo "[executivo|gestor|tecnico|todos]" ;;
    32-saude)        echo "[opcional: ciclo]" ;;
    33-fechar-ciclo) echo "[id-do-ciclo]" ;;
    34-capturar)     echo "[texto livre, mensagem ou caminho]" ;;
    *)               echo "[contexto]" ;;
  esac
}

prompt_allowed_in_modo() {
  local name="$1" m="$2"
  case "$m" in
    todos|"") return 0 ;;
    standalone|integrado)
      [ "$name" != "11-portfolio" ] && return 0 || return 1 ;;
    portfolio)
      case "$name" in
        roteador|00-setup|10-okrs|11-portfolio|30-ata|31-status|34-capturar) return 0 ;;
        *) return 1 ;;
      esac ;;
    *) die "modo inválido: $m" ;;
  esac
}

skill_check_name() {
  case "$1" in
    roteador|00-setup) echo "" ;;
    10-okrs)           echo "okrs" ;;
    11-portfolio)      echo "portfolio" ;;
    20-escopo)         echo "escopo" ;;
    21-priorizar)      echo "priorizar" ;;
    22-planejar)       echo "planejar" ;;
    23-compliance)     echo "compliance" ;;
    30-ata)            echo "ata" ;;
    31-status)         echo "status" ;;
    32-saude)          echo "saude" ;;
    33-fechar-ciclo)   echo "fechar-ciclo" ;;
    34-capturar)       echo "capturar" ;;
    *)                 echo "" ;;
  esac
}

agent_name() {
  echo "$PREFIX-$1"
}

agent_desc() {
  case "$1" in
    auditor) echo "Auditor PM-as-Code (contexto isolado): verifica evidência, completude e aderência a contratos em escopo, atas e compliance; devolve JSON conforme achados.schema.json" ;;
    curador) echo "Curador PM-as-Code (contexto isolado): verifica números ancorados, clareza para audiência, ausência de jargão e consistência em status reports, saúde e portfólio; devolve JSON conforme achados.schema.json" ;;
    critico) echo "Crítico PM-as-Code (contexto isolado): aplica análise adversarial (pre-mortem, falácia de planejamento, risco estrutural) em planos, RAID e OKRs; devolve JSON conforme achados.schema.json" ;;
    *)       echo "Agente isolado PM-as-Code" ;;
  esac
}

same_physical_file() {
  local a="$1" b="$2" ra rb
  [ -e "$a" ] && [ -e "$b" ] || return 1
  if [ "$a" -ef "$b" ]; then
    return 0
  fi
  if command -v realpath >/dev/null 2>&1; then
    ra="$(realpath "$a" 2>/dev/null || true)"
    rb="$(realpath "$b" 2>/dev/null || true)"
    [ -n "$ra" ] && [ "$ra" = "$rb" ] && return 0
  fi
  return 1
}

strip_marked_block() {
  local file="$1" m_begin="$2" m_end="$3" label="${4:-$1}" tmp
  [ -f "$file" ] || return 0
  if grep -qF "$m_begin" "$file" || grep -qF "$m_end" "$file"; then
    tmp="$(mktemp)"
    if awk -v b="$m_begin" -v e="$m_end" '
      { l=$0; sub(/\r$/,"",l) }
      l==b { if (skip) exit 1; skip=1; next }
      l==e { if (!skip) exit 1; skip=0; next }
      !skip { print }
      END { if (skip) exit 1 }' "$file" >"$tmp"; then
      if cat "$tmp" >"$file"; then
        rm -f "$tmp"
      else
        rm -f "$tmp"
        warn "não foi possível escrever em $file"
        return 1
      fi
    else
      rm -f "$tmp"
      warn "$label tem marcadores pm-template malformados ou fora de ordem; bloco não foi tocado"
      return 1
    fi
  fi
}

# ------------------------------------------------------------------ argumentos

while [ $# -gt 0 ]; do
  case "$1" in
    --global)     SCOPE="global" ;;
    --project)
      SCOPE="project"
      if [ $# -gt 1 ] && [ "${2#--}" = "$2" ]; then PROJECT_DIR="$2"; shift; fi ;;
    --modo)       [ $# -gt 1 ] || die "--modo exige valor"; MODO="$2"; shift ;;
    --tools)      [ $# -gt 1 ] || die "--tools exige valor"; TOOLS="$2"; shift ;;
    --ref)        [ $# -gt 1 ] || die "--ref exige valor"; REF="$2"; REF_EXPLICIT=1; shift ;;
    --uninstall)  UNINSTALL=1 ;;
    --dry-run)    DRY_RUN=1 ;;
    -h|--help)    usage ;;
    *)            die "flag desconhecida: $1 (use --help)" ;;
  esac
  shift
done

case "$PREFIX" in
  *[!a-z0-9-]*|-*|*-|*--*|"")
    die "PM_PREFIX inválido: '$PREFIX' (use apenas a-z, 0-9 e hífen simples, sem iniciar ou terminar com hífen)" ;;
esac

if [ -n "$MODO" ]; then
  case "$MODO" in
    standalone|integrado|portfolio|todos) ;;
    *) die "--modo inválido: '$MODO' (válidos: standalone, integrado, portfolio, todos)" ;;
  esac
fi

TOOLS="$(printf '%s' "$TOOLS" | tr -d '[:space:]')"
[ -n "$TOOLS" ] || die "--tools não pode ser vazio"
tools_valid=0
for t in $(printf '%s' "$TOOLS" | tr ',' ' '); do
  case "$t" in
    claude|codex|opencode|antigravity) tools_valid=$((tools_valid + 1)) ;;
    *) die "ferramenta desconhecida em --tools: $t (válidas: claude, codex, opencode, antigravity)" ;;
  esac
done
[ "$tools_valid" -gt 0 ] || die "--tools deve conter ao menos uma ferramenta válida"

has_tool() { case ",$TOOLS," in *,"$1",*) return 0 ;; *) return 1 ;; esac; }

# Escopo padrão: projeto se dentro de repo git, senão global
if [ -z "$SCOPE" ]; then
  if git rev-parse --show-toplevel >/dev/null 2>&1; then
    SCOPE="project"
  else
    SCOPE="global"
  fi
  info "Escopo não informado; usando: $SCOPE (force com --global ou --project)"
fi

if [ "$SCOPE" = "project" ]; then
  if [ -z "$PROJECT_DIR" ]; then
    PROJECT_DIR="$(git rev-parse --show-toplevel 2>/dev/null || pwd)"
  fi
  PROJECT_DIR="$(cd "$PROJECT_DIR" && pwd)" || die "diretório de projeto inválido"
  # Detecta modo existente em pm/estado/projeto.json se --modo não foi informado
  if [ -z "$MODO" ]; then
    if [ -f "$PROJECT_DIR/pm/estado/projeto.json" ] && command -v python3 >/dev/null 2>&1; then
      detected_modo="$(python3 -c 'import json,sys; d=json.load(open(sys.argv[1], encoding="utf-8")); m=d.get("modo",""); print(m if m in ("standalone","integrado","portfolio") else "")' "$PROJECT_DIR/pm/estado/projeto.json" 2>/dev/null || true)"
      MODO="${detected_modo:-todos}"
    else
      MODO="todos"
    fi
  fi
else
  # Instalação global sempre instala todos os prompts; cada skill valida modo em runtime
  MODO="todos"
fi

# ---------------------------------------------------------- caminhos por escopo

if [ "$SCOPE" = "global" ]; then
  BASE_DIR="$HOME/.pm-template"
  CANON_DIR="$BASE_DIR/prompts"
  SCRIPTS_DIR="$BASE_DIR/scripts"
  TEMPLATES_DIR="$BASE_DIR/templates"
  CLAUDE_SKILLS="$HOME/.claude/skills"
  CLAUDE_AGENTS="$HOME/.claude/agents"
  CODEX_SKILLS="$HOME/.codex/skills"
  CODEX_AGENTS="$HOME/.codex/agents"
  OPENCODE_CMDS="${XDG_CONFIG_HOME:-$HOME/.config}/opencode/command"
  OPENCODE_AGENTS="${XDG_CONFIG_HOME:-$HOME/.config}/opencode/agent"
  ANTIGRAVITY_SKILLS="$HOME/.gemini/config/skills"
  ANTIGRAVITY_AGENTS="$HOME/.gemini/config/agents"
  CANON_REF="$CANON_DIR"
  GLOBAL_SCRIPTS_REF="$SCRIPTS_DIR/pmctl.py"
else
  BASE_DIR="$PROJECT_DIR/pm"
  CANON_DIR="$BASE_DIR/prompts"
  SCRIPTS_DIR="$BASE_DIR/scripts"
  TEMPLATES_DIR="$BASE_DIR/templates"
  CLAUDE_SKILLS="$PROJECT_DIR/.claude/skills"
  CLAUDE_AGENTS="$PROJECT_DIR/.claude/agents"
  CODEX_SKILLS="$PROJECT_DIR/.agents/skills"
  CODEX_AGENTS="$PROJECT_DIR/.codex/agents"
  OPENCODE_CMDS="$PROJECT_DIR/.opencode/command"
  OPENCODE_AGENTS="$PROJECT_DIR/.opencode/agent"
  ANTIGRAVITY_SKILLS="$PROJECT_DIR/.agents/skills"
  ANTIGRAVITY_AGENTS="$PROJECT_DIR/.agents/agents"
  CANON_REF="pm/prompts"
  GLOBAL_SCRIPTS_REF="pm/scripts/pmctl.py"
fi

# ------------------------------------------------------------------- uninstall

if [ "$UNINSTALL" -eq 1 ]; then
  info "Removendo artefatos PM-as-Code (escopo: $SCOPE)"
  for name in $PROMPTS_ALL; do
    slug="$(skill_slug "$name")"
    run rm -rf "$CLAUDE_SKILLS/$slug" "$CODEX_SKILLS/$slug" "$ANTIGRAVITY_SKILLS/$slug"
    run rm -f  "$OPENCODE_CMDS/$slug.md"
  done
  for role in $AGENT_ROLES; do
    aname="$(agent_name "$role")"
    run rm -f "$CLAUDE_AGENTS/$aname.md" "$CODEX_AGENTS/$aname.toml" \
              "$OPENCODE_AGENTS/$aname.md" "$ANTIGRAVITY_AGENTS/$aname.md"
  done
  if [ "$SCOPE" = "project" ] && [ "$DRY_RUN" -eq 0 ] && [ -f "$SCRIPTS_DIR/pmctl.py" ] && command -v python3 >/dev/null 2>&1; then
    python3 "$SCRIPTS_DIR/pmctl.py" check-events --uninstall-hook --root "$PROJECT_DIR" --json >/dev/null 2>&1 || true
  fi
  run rm -rf "$CANON_DIR" "$SCRIPTS_DIR" "$TEMPLATES_DIR"
  if [ "$DRY_RUN" -eq 0 ]; then
    rmdir "$CLAUDE_SKILLS" "$CODEX_SKILLS" "$ANTIGRAVITY_SKILLS" "$OPENCODE_CMDS" \
          "$CLAUDE_AGENTS" "$CODEX_AGENTS" "$OPENCODE_AGENTS" "$ANTIGRAVITY_AGENTS" 2>/dev/null || true
    if [ "$SCOPE" = "global" ]; then
      rmdir "$BASE_DIR" 2>/dev/null || true
    else
      rmdir "$BASE_DIR" 2>/dev/null || true
      strip_marked_block "$PROJECT_DIR/AGENTS.md" "$MARKER_BEGIN" "$MARKER_END" "AGENTS.md" || true
      if [ -f "$PROJECT_DIR/AGENTS.md" ] && [ ! -L "$PROJECT_DIR/AGENTS.md" ] && ! grep -q '[^[:space:]]' "$PROJECT_DIR/AGENTS.md"; then
        rm -f "$PROJECT_DIR/AGENTS.md"
      fi
      if ! same_physical_file "$PROJECT_DIR/AGENTS.md" "$PROJECT_DIR/CLAUDE.md"; then
        strip_marked_block "$PROJECT_DIR/CLAUDE.md" "$CLAUDE_MARKER_BEGIN" "$CLAUDE_MARKER_END" "CLAUDE.md" || true
        if [ -f "$PROJECT_DIR/CLAUDE.md" ] && [ ! -L "$PROJECT_DIR/CLAUDE.md" ] && ! grep -q '[^[:space:]]' "$PROJECT_DIR/CLAUDE.md"; then
          rm -f "$PROJECT_DIR/CLAUDE.md"
        fi
      fi
    fi
  fi
  note_done "removido (dados do projeto preservados: pm/estado, pm/eventos, pm/especificacoes, pm/metricas, pm/visoes, pm/publicado, pm/regras.json)"
  exit 0
fi

# ------------------------------------------------------- obter arquivos-fonte

SRC_DIR=""
TMP_DIR=""
TMP_BLOCK=""
TMP_AGENTS=""
cleanup() {
  [ -z "${TMP_DIR:-}" ] || rm -rf "$TMP_DIR"
  [ -z "${TMP_BLOCK:-}" ] || rm -f "$TMP_BLOCK"
  [ -z "${TMP_AGENTS:-}" ] || rm -f "$TMP_AGENTS"
}
trap cleanup EXIT

src_is_complete() {
  local d="$1" name
  [ -f "$d/prompts/_comum.md" ] || return 1
  [ -f "$d/scripts/pmctl.py" ] || return 1
  [ -d "$d/scripts/pmctl_lib" ] || return 1
  [ -f "$d/templates/regras.default.json" ] || return 1
  for name in $PROMPTS_REQUIRED; do
    [ -f "$d/prompts/$name.md" ] || return 1
  done
}

if [ "$REF_EXPLICIT" -eq 0 ] && [ "$REPO_EXPLICIT" -eq 0 ] \
   && [ -n "${BASH_SOURCE[0]:-}" ] && [ -f "${BASH_SOURCE[0]}" ]; then
  script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
  if src_is_complete "$script_dir"; then
    SRC_DIR="$script_dir"
    info "Usando arquivos locais de $SRC_DIR"
  fi
fi

if [ -z "$SRC_DIR" ]; then
  command -v curl >/dev/null 2>&1 || die "curl é necessário para baixar o template"
  command -v tar  >/dev/null 2>&1 || die "tar é necessário para extrair o template"
  TMP_DIR="$(mktemp -d)"
  info "Baixando template ($REPO@$REF)"
  curl -fsSL "https://codeload.github.com/$REPO/tar.gz/refs/heads/$REF" -o "$TMP_DIR/pm.tar.gz" \
    || curl -fsSL "https://codeload.github.com/$REPO/tar.gz/refs/tags/$REF" -o "$TMP_DIR/pm.tar.gz" \
    || die "falha ao baixar $REPO@$REF"
  tar -xzf "$TMP_DIR/pm.tar.gz" -C "$TMP_DIR"
  SRC_DIR="$(find "$TMP_DIR" -mindepth 1 -maxdepth 1 -type d | head -n1)"
  [ -n "$SRC_DIR" ] && src_is_complete "$SRC_DIR" || die "tarball inesperado: prompts/scripts do pm-template não encontrados"
fi

# Verifica Python 3.9+ (apenas aviso; não impede instalação)
if command -v python3 >/dev/null 2>&1; then
  if ! python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)' 2>/dev/null; then
    warn "python3 detectado é inferior a 3.9; pmctl exige Python 3.9+."
  fi
else
  warn "python3 não encontrado no PATH; pmctl exige Python 3.9+."
fi

# Filtra prompts presentes na fonte E permitidos no modo escolhido
for name in $PROMPTS_ALL; do
  if [ -f "$SRC_DIR/prompts/$name.md" ] && prompt_allowed_in_modo "$name" "$MODO"; then
    ACTIVE_PROMPTS="${ACTIVE_PROMPTS:+$ACTIVE_PROMPTS }$name"
  else
    INACTIVE_PROMPTS="${INACTIVE_PROMPTS:+$INACTIVE_PROMPTS }$name"
  fi
done
set -- $ACTIVE_PROMPTS; ACTIVE_COUNT=$#

for role in $AGENT_ROLES; do
  if [ -f "$SRC_DIR/prompts/agentes/$role.md" ]; then
    ACTIVE_AGENTS="${ACTIVE_AGENTS:+$ACTIVE_AGENTS }$role"
  fi
done
if [ -n "$ACTIVE_AGENTS" ]; then
  set -- $ACTIVE_AGENTS; AGENT_COUNT=$#
else
  AGENT_COUNT=0
fi

# ----------------------------------- 1. prompts, scripts e templates canônicos
# IMPORTANTE: NUNCA copia $SRC_DIR/pm/ (dogfooding do próprio repositório template).

info "Instalando prompts canônicos em $CANON_DIR (modo: $MODO)"
run mkdir -p "$CANON_DIR"
run cp "$SRC_DIR/prompts/_comum.md" "$CANON_DIR/_comum.md"
for name in $ACTIVE_PROMPTS; do
  run cp "$SRC_DIR/prompts/$name.md" "$CANON_DIR/$name.md"
done

# Remove prompts/adaptadores órfãos (ex.: ao trocar modo ou fazer downgrade de ref)
for name in $INACTIVE_PROMPTS; do
  slug="$(skill_slug "$name")"
  [ -e "$CANON_DIR/$name.md" ] && run rm -f "$CANON_DIR/$name.md"
  [ -e "$CLAUDE_SKILLS/$slug" ] && run rm -rf "$CLAUDE_SKILLS/$slug"
  [ -e "$CODEX_SKILLS/$slug" ] && run rm -rf "$CODEX_SKILLS/$slug"
  [ -e "$ANTIGRAVITY_SKILLS/$slug" ] && run rm -rf "$ANTIGRAVITY_SKILLS/$slug"
  [ -e "$OPENCODE_CMDS/$slug.md" ] && run rm -f "$OPENCODE_CMDS/$slug.md"
done

if [ -n "$ACTIVE_AGENTS" ]; then
  run mkdir -p "$CANON_DIR/agentes"
  for role in $ACTIVE_AGENTS; do
    run cp "$SRC_DIR/prompts/agentes/$role.md" "$CANON_DIR/agentes/$role.md"
  done
fi

if [ -d "$SRC_DIR/prompts/fichas" ]; then
  fichas_found=0
  for f in "$SRC_DIR/prompts/fichas"/*.md; do
    [ -f "$f" ] || continue
    if [ "$fichas_found" -eq 0 ]; then
      run mkdir -p "$CANON_DIR/fichas"
      fichas_found=1
    fi
    run cp "$f" "$CANON_DIR/fichas/$(basename "$f")"
  done
fi

for doc in guia-para-leigos.md integracao-sdd.md; do
  if [ -f "$SRC_DIR/docs/$doc" ]; then
    run mkdir -p "$CANON_DIR/docs"
    run cp "$SRC_DIR/docs/$doc" "$CANON_DIR/docs/$doc"
  fi
done
note_done "prompts canônicos ($ACTIVE_COUNT etapas + _comum.md)"

# Scripts pmctl (Python stdlib puro — copia determinística sem __pycache__/pyc)
info "Instalando motor determinístico pmctl em $SCRIPTS_DIR"
run mkdir -p "$SCRIPTS_DIR/pmctl_lib/schemas"
run cp "$SRC_DIR/scripts/pmctl.py" "$SCRIPTS_DIR/pmctl.py"
for f in "$SRC_DIR/scripts/pmctl_lib"/*.py; do
  [ -f "$f" ] || continue
  run cp "$f" "$SCRIPTS_DIR/pmctl_lib/$(basename "$f")"
done
for f in "$SRC_DIR/scripts/pmctl_lib/schemas"/*.json; do
  [ -f "$f" ] || continue
  run cp "$f" "$SCRIPTS_DIR/pmctl_lib/schemas/$(basename "$f")"
done
if [ "$DRY_RUN" -eq 0 ]; then
  chmod +x "$SCRIPTS_DIR/pmctl.py"
  rm -rf "$SCRIPTS_DIR/pmctl_lib/__pycache__"
fi
note_done "pmctl instalado em $SCRIPTS_DIR"

# Templates (regras.default.json, mapas CSV, danger quando presente)
info "Instalando templates em $TEMPLATES_DIR"
run mkdir -p "$TEMPLATES_DIR"
run cp "$SRC_DIR/templates/regras.default.json" "$TEMPLATES_DIR/regras.default.json"
if [ -d "$SRC_DIR/templates/mapas" ]; then
  run mkdir -p "$TEMPLATES_DIR/mapas"
  for f in "$SRC_DIR/templates/mapas"/*.json; do
    [ -f "$f" ] || continue
    run cp "$f" "$TEMPLATES_DIR/mapas/$(basename "$f")"
  done
fi
if [ -d "$SRC_DIR/templates/danger" ]; then
  run mkdir -p "$TEMPLATES_DIR/danger"
  for f in "$SRC_DIR/templates/danger"/*; do
    [ -f "$f" ] || continue
    run cp "$f" "$TEMPLATES_DIR/danger/$(basename "$f")"
  done
fi
note_done "templates instalados em $TEMPLATES_DIR"

# ------------------------------------------------ 2. adaptadores por ferramenta

adapter_body() {
  local name="$1" args_text="${2:-\$ARGUMENTS}" check_name mode_step
  check_name="$(skill_check_name "$name")"
  if [ "$name" = "00-setup" ]; then
    if [ "$SCOPE" = "global" ]; then
      mode_step="3. Localize \`pm/scripts/pmctl.py\` (ou \`$GLOBAL_SCRIPTS_REF\` antes de copiar para o projeto) e valide \`python3 <pmctl> version --json\` antes de inicializar ou atualizar o projeto."
    else
      mode_step="3. Valide \`python3 pm/scripts/pmctl.py version --json\` antes de inicializar ou atualizar o projeto."
    fi
  elif [ -n "$check_name" ]; then
    mode_step="3. Antes de calcular ou mutar estado, verifique \`python3 pm/scripts/pmctl.py version --json\` e execute \`python3 pm/scripts/pmctl.py next --check-skill $check_name --json\` (recuse com \`E_MODE_MISMATCH\` se incompatível)."
  else
    mode_step="3. Verifique \`python3 pm/scripts/pmctl.py version --json\` e execute \`python3 pm/scripts/pmctl.py next --json\` para determinar o estado atual."
  fi
  cat <<EOF
Execute uma etapa da metodologia PM-as-Code (Gestão de Projetos as Code).

1. Leia as regras compartilhadas em \`$CANON_REF/_comum.md\`.
2. Leia o prompt canônico em \`$CANON_REF/$name.md\` e siga-o à risca.
$mode_step
4. Nunca invente números, datas ou scores: use \`pmctl\` para cálculos e \`pmctl apply <patch> --commit --json\` para mutar \`pm/estado/\`.

Argumentos do usuário: $args_text
EOF
}

agent_body() {
  local role="$1"
  cat <<EOF
Você é um agente de verificação isolado da metodologia PM-as-Code (\`$(agent_name "$role")\`).
Você roda em contexto isolado, estritamente **somente leitura** (sem ferramentas de escrita nem execução de shell), sem herdar o viés da sessão que redigiu os artefatos.

1. Leia as regras compartilhadas em \`$CANON_REF/_comum.md\`.
2. Leia sua definição de postura em \`$CANON_REF/agentes/$role.md\`.
3. Leia a ficha de tarefa indicada no pedido em \`$CANON_REF/fichas/<ficha>.md\`.
4. Leia os arquivos brutos informados no pedido (\`pm/estado/\`, \`pm/metricas/\`, \`pm/.staging/\`) e nunca tente modificar arquivos.
5. Devolva estritamente o JSON conforme \`achados.schema.json\` com evidências ancoradas.
EOF
}

install_claude() {
  info "Claude Code: skills em $CLAUDE_SKILLS + agents em $CLAUDE_AGENTS"
  local name desc slug arg_hint role aname
  for name in $ACTIVE_PROMPTS; do
    desc="$(step_desc "$name")"
    slug="$(skill_slug "$name")"
    arg_hint="$(step_arg_hint "$name")"
    write_file "$CLAUDE_SKILLS/$slug/SKILL.md" <<EOF
---
description: "$desc"
argument-hint: "$arg_hint"
disable-model-invocation: true
---

$(adapter_body "$name")
EOF
  done
  for role in $ACTIVE_AGENTS; do
    aname="$(agent_name "$role")"
    write_file "$CLAUDE_AGENTS/$aname.md" <<EOF
---
name: $aname
description: "$(agent_desc "$role")"
tools: Read, Grep, Glob
---

$(agent_body "$role")
EOF
  done
  note_done "claude: $ACTIVE_COUNT skills + $AGENT_COUNT agents"
}

write_standard_skills() {
  local dest="$1" name desc slug
  local args_text="o texto que acompanha a invocação desta skill na mensagem do usuário."
  for name in $ACTIVE_PROMPTS; do
    desc="$(step_desc "$name")"
    slug="$(skill_slug "$name")"
    write_file "$dest/$slug/SKILL.md" <<EOF
---
name: $slug
description: "$desc. Use somente quando o usuário invocar explicitamente esta etapa da metodologia PM-as-Code."
---

$(adapter_body "$name" "$args_text")
EOF
  done
}

install_codex() {
  info "Codex: skills em $CODEX_SKILLS + agents em $CODEX_AGENTS"
  local role aname
  write_standard_skills "$CODEX_SKILLS"
  for role in $ACTIVE_AGENTS; do
    aname="$(agent_name "$role")"
    write_file "$CODEX_AGENTS/$aname.toml" <<EOF
name = "$aname"
description = "$(agent_desc "$role")"
sandbox_mode = "read-only"
developer_instructions = """
$(agent_body "$role")
"""
EOF
  done
  note_done "codex: $ACTIVE_COUNT skills + $AGENT_COUNT agents"
}

install_opencode() {
  info "OpenCode: commands em $OPENCODE_CMDS + agents em $OPENCODE_AGENTS"
  local name desc slug role aname
  for name in $ACTIVE_PROMPTS; do
    desc="$(step_desc "$name")"
    slug="$(skill_slug "$name")"
    write_file "$OPENCODE_CMDS/$slug.md" <<EOF
---
description: "$desc"
---

$(adapter_body "$name")
EOF
  done
  for role in $ACTIVE_AGENTS; do
    aname="$(agent_name "$role")"
    write_file "$OPENCODE_AGENTS/$aname.md" <<EOF
---
description: "$(agent_desc "$role")"
mode: subagent
tools:
  write: false
  edit: false
  patch: false
  bash: false
  task: false
---

$(agent_body "$role")
EOF
  done
  note_done "opencode: $ACTIVE_COUNT commands + $AGENT_COUNT agents"
}

install_antigravity() {
  info "Antigravity: skills em $ANTIGRAVITY_SKILLS + agents em $ANTIGRAVITY_AGENTS"
  local role aname
  for role in $ACTIVE_AGENTS; do
    aname="$(agent_name "$role")"
    write_file "$ANTIGRAVITY_AGENTS/$aname.md" <<EOF
---
name: $aname
description: "$(agent_desc "$role")"
tools:
  - read_file
  - send_message
subagent: true
mainAgent: false
model: inherit
---

$(agent_body "$role")
EOF
  done
  if [ "$ANTIGRAVITY_SKILLS" = "$CODEX_SKILLS" ] && has_tool codex; then
    note_done "antigravity: $ACTIVE_COUNT skills (compartilhadas em $ANTIGRAVITY_SKILLS) + $AGENT_COUNT agents em $ANTIGRAVITY_AGENTS"
    return 0
  fi
  write_standard_skills "$ANTIGRAVITY_SKILLS"
  note_done "antigravity: $ACTIVE_COUNT skills + $AGENT_COUNT agents"
}

if has_tool claude;      then install_claude;      fi
if has_tool codex;       then install_codex;       fi
if has_tool opencode;    then install_opencode;    fi
if has_tool antigravity; then install_antigravity; fi

# ------------------------------------------- 3. bloco idempotente em AGENTS.md e CLAUDE.md

upsert_marked_block() {
  local target_file="$1" block_file="$2" m_begin="$3" m_end="$4" label="$5"
  if strip_marked_block "$target_file" "$m_begin" "$m_end" "$label"; then
    if [ -f "$target_file" ] && grep -q '[^[:space:]]' "$target_file"; then
      TMP_AGENTS="$(mktemp)"
      {
        awk '
          { lines[NR]=$0 }
          /[^[:space:]]/ { last=NR }
          END { for (i=1; i<=last; i++) print lines[i] }' "$target_file"
        echo
        cat "$block_file"
      } >"$TMP_AGENTS"
      if cat "$TMP_AGENTS" >"$target_file"; then
        rm -f "$TMP_AGENTS"; TMP_AGENTS=""
        ok "$label atualizado com bloco pm-template (idempotente)"
      else
        rm -f "$TMP_AGENTS"; TMP_AGENTS=""
        warn "não foi possível escrever o bloco pm-template em $target_file"
      fi
    else
      if cat "$block_file" >"$target_file"; then
        ok "$label atualizado com bloco pm-template (idempotente)"
      else
        warn "não foi possível escrever o bloco pm-template em $target_file"
      fi
    fi
  else
    warn "bloco pm-template não foi escrito em $label (marcadores corrompidos); corrija manualmente"
  fi
}

if [ "$SCOPE" = "project" ]; then
  agents_file="$PROJECT_DIR/AGENTS.md"
  claude_file="$PROJECT_DIR/CLAUDE.md"
  if [ "$DRY_RUN" -eq 1 ]; then
    printf '\033[2m[dry-run]\033[0m atualizaria bloco pm-template em %s\n' "$agents_file"
    if has_tool claude; then
      printf '\033[2m[dry-run]\033[0m atualizaria referência @AGENTS.md em %s (se distinto de AGENTS.md)\n' "$claude_file"
    fi
  else
    TMP_BLOCK="$(mktemp)"
    cat >"$TMP_BLOCK" <<EOF
$MARKER_BEGIN
Este projeto usa a metodologia PM-as-Code (\`pm-template\`).

- Regras compartilhadas: \`pm/prompts/_comum.md\` (leitura obrigatória).
- Motor determinístico local (Python 3.9+ stdlib, offline): \`python3 pm/scripts/pmctl.py\`.
- Roteador principal: \`/$PREFIX\` (consulta \`pmctl next --json\`).
- Estado vivo do projeto: \`pm/estado/\` — **nunca edite JSONs diretamente**; toda mutação deve passar por \`pmctl apply <patch> --commit --json\`.
- Trilha imutável: \`pm/eventos/\` (append-only; verificada via \`pmctl check-events\`).
- Se \`sdd/\` existir no repositório, \`pm/\` apenas lê \`sdd/\` (dependência unidirecional; ver \`pm/prompts/docs/integracao-sdd.md\`).
$MARKER_END
EOF
    upsert_marked_block "$agents_file" "$TMP_BLOCK" "$MARKER_BEGIN" "$MARKER_END" "AGENTS.md"
    rm -f "$TMP_BLOCK"; TMP_BLOCK=""

    if has_tool claude; then
      # P1-A: se CLAUDE.md e AGENTS.md apontam para o mesmo arquivo físico (symlink em qualquer sentido), não sobrescreve!
      if same_physical_file "$agents_file" "$claude_file"; then
        ok "CLAUDE.md e AGENTS.md referem-se ao mesmo arquivo físico; bloco @AGENTS.md dispensado"
      elif [ -f "$claude_file" ] && ! grep -qF "$CLAUDE_MARKER_BEGIN" "$claude_file" && grep -Eq '^[[:space:]]*@AGENTS\.md[[:space:]]*$' "$claude_file"; then
        ok "CLAUDE.md já importa @AGENTS.md fora dos marcadores pm-template; preservado"
      else
        TMP_BLOCK="$(mktemp)"
        cat >"$TMP_BLOCK" <<EOF
$CLAUDE_MARKER_BEGIN
@AGENTS.md
$CLAUDE_MARKER_END
EOF
        upsert_marked_block "$claude_file" "$TMP_BLOCK" "$CLAUDE_MARKER_BEGIN" "$CLAUDE_MARKER_END" "CLAUDE.md"
        rm -f "$TMP_BLOCK"; TMP_BLOCK=""
      fi
    fi
  fi
fi

# ---------------------------------------------------------------------- resumo

echo
info "Instalação PM-as-Code concluída (escopo: $SCOPE, modo: $MODO)"
echo "  prompts canônicos : $CANON_DIR"
echo "  motor pmctl       : $SCRIPTS_DIR/pmctl.py"
echo "  templates         : $TEMPLATES_DIR"
has_tool claude      && echo "  claude code       : $CLAUDE_SKILLS/$PREFIX* + agents $CLAUDE_AGENTS/$PREFIX-*"
has_tool codex       && echo "  codex             : $CODEX_SKILLS/$PREFIX* + agents $CODEX_AGENTS/$PREFIX-*.toml"
has_tool opencode    && echo "  opencode          : $OPENCODE_CMDS/$PREFIX*.md + agents $OPENCODE_AGENTS/$PREFIX-*.md"
has_tool antigravity && echo "  antigravity       : $ANTIGRAVITY_SKILLS/$PREFIX* + agents $ANTIGRAVITY_AGENTS/$PREFIX-*.md"
echo
echo "Comece inicializando o projeto com: /$PREFIX-setup (ou /$PREFIX para consultar o roteador)"
