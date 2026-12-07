"""Verificação de imutabilidade de pm/eventos/ via git diff e instalação determinística de pre-commit hook."""
from __future__ import annotations

import re
import subprocess
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from .errors import E_IMMUTABLE, E_SCHEMA, W_SEM_HISTORICO_GIT, Issue, PMUsageError

HOOK_BEGIN = "# pm-template:begin"
HOOK_END = "# pm-template:end"
HOOK_BLOCK = (
    f"{HOOK_BEGIN}\n"
    'if [ -f "pm/scripts/pmctl.py" ]; then\n'
    '  python3 pm/scripts/pmctl.py check-events --staged --json >/dev/null || {\n'
    '    echo "ERRO pm-template: alteração proibida em pm/eventos/ (trilha imutável)." >&2\n'
    '    python3 pm/scripts/pmctl.py check-events --staged >&2 || true\n'
    '    exit 1\n'
    '  }\n'
    'elif [ -f "scripts/pmctl.py" ] && [ -d "pm/eventos" ]; then\n'
    '  python3 scripts/pmctl.py check-events --staged --json >/dev/null || {\n'
    '    echo "ERRO pm-template: alteração proibida em pm/eventos/ (trilha imutável)." >&2\n'
    '    python3 scripts/pmctl.py check-events --staged >&2 || true\n'
    '    exit 1\n'
    '  }\n'
    'fi\n'
    f"{HOOK_END}\n"
)

SHELL_SHEBANG_RE = re.compile(r"^#!\s*/(?:usr/)?bin/(?:env\s+)?(?:ba|da|z|a|k)?sh\b")


def _ensure_git_repo(root: Path) -> Path:
    top_proc = subprocess.run(
        ["git", "-C", str(root), "rev-parse", "--show-toplevel"],
        capture_output=True,
        text=True,
        check=False,
    )
    if top_proc.returncode != 0:
        raise PMUsageError(f"Repositório Git obrigatório não encontrado em '{root}'", str(root))
    return Path(top_proc.stdout.strip())


def _strip_hook_block(lines: List[str]) -> Tuple[List[str], bool]:
    out: List[str] = []
    in_block = False
    found = False
    for line in lines:
        stripped = line.rstrip("\r\n")
        if stripped == HOOK_BEGIN:
            if in_block:
                raise ValueError("Marcadores pm-template malformados no hook pre-commit")
            in_block = True
            found = True
            continue
        if stripped == HOOK_END:
            if not in_block:
                raise ValueError("Marcadores pm-template fora de ordem no hook pre-commit")
            in_block = False
            continue
        if not in_block:
            out.append(line)
    if in_block:
        raise ValueError("Marcador pm-template:begin sem pm-template:end no hook pre-commit")
    return out, found


def manage_precommit_hook(
    root: Path,
    uninstall: bool = False,
) -> Tuple[bool, Dict[str, Any], List[Issue], List[Issue]]:
    """Instala ou remove o bloco pm-template no hook pre-commit real (via git rev-parse --git-path hooks)."""
    _ensure_git_repo(root)
    hp = subprocess.run(
        ["git", "-C", str(root), "rev-parse", "--git-path", "hooks"],
        capture_output=True,
        text=True,
        check=False,
    )
    if hp.returncode != 0:
        raise PMUsageError(f"Falha ao resolver caminho de hooks Git: {hp.stderr.strip()}", str(root))
    hooks_rel = hp.stdout.strip()
    hooks_dir = Path(hooks_rel) if Path(hooks_rel).is_absolute() else (root / hooks_rel)
    hook_file = hooks_dir / "pre-commit"

    if uninstall:
        if not hook_file.is_file():
            return True, {"acao": "uninstall", "hook": str(hook_file), "removido": False}, [], []
        raw_lines = hook_file.read_text(encoding="utf-8").splitlines(keepends=True)
        try:
            cleaned, found = _strip_hook_block(raw_lines)
        except ValueError as exc:
            return False, {"acao": "uninstall", "hook": str(hook_file)}, [Issue(E_SCHEMA, str(exc), str(hook_file))], []
        if not found:
            return True, {"acao": "uninstall", "hook": str(hook_file), "removido": False}, [], []
        non_boilerplate = [
            ln.strip()
            for ln in cleaned
            if ln.strip() and not ln.strip().startswith("#!") and ln.strip() != "set -euo pipefail"
        ]
        if not non_boilerplate:
            hook_file.unlink()
        else:
            hook_file.write_text("".join(cleaned), encoding="utf-8")
        return True, {"acao": "uninstall", "hook": str(hook_file), "removido": True}, [], []

    hooks_dir.mkdir(parents=True, exist_ok=True)
    if not hook_file.is_file():
        hook_file.write_text("#!/usr/bin/env bash\nset -euo pipefail\n" + HOOK_BLOCK, encoding="utf-8")
        hook_file.chmod(0o755)
        return True, {"acao": "install", "hook": str(hook_file), "criado": True}, [], []

    raw_lines = hook_file.read_text(encoding="utf-8").splitlines(keepends=True)
    first_line = raw_lines[0].rstrip("\r\n") if raw_lines else ""
    if first_line.startswith("#!") and not SHELL_SHEBANG_RE.match(first_line):
        return (
            False,
            {"acao": "install", "hook": str(hook_file)},
            [
                Issue(
                    E_SCHEMA,
                    f"Hook pre-commit existente não é shell POSIX ('{first_line}'); integre 'pmctl check-events --staged' manualmente.",
                    str(hook_file),
                )
            ],
            [],
        )

    try:
        cleaned, _ = _strip_hook_block(raw_lines)
    except ValueError as exc:
        return False, {"acao": "install", "hook": str(hook_file)}, [Issue(E_SCHEMA, str(exc), str(hook_file))], []

    # Insere logo após o shebang (e eventual set -e) para nunca ficar depois de um 'exit 0' pré-existente
    insert_idx = 0
    if cleaned and cleaned[0].startswith("#!"):
        insert_idx = 1
        while insert_idx < len(cleaned) and cleaned[insert_idx].strip() == "":
            insert_idx += 1
    new_content = "".join(cleaned[:insert_idx]) + HOOK_BLOCK + "".join(cleaned[insert_idx:])
    if not cleaned:
        new_content = "#!/usr/bin/env bash\nset -euo pipefail\n" + HOOK_BLOCK
    hook_file.write_text(new_content, encoding="utf-8")
    hook_file.chmod(0o755)
    return True, {"acao": "install", "hook": str(hook_file), "criado": False}, [], []


def check_events(
    root: Path,
    base_ref: Optional[str] = None,
    staged: bool = True,
    worktree: bool = False,
) -> Tuple[bool, Dict[str, Any], List[Issue], List[Issue]]:
    _ensure_git_repo(root)

    if base_ref is not None:
        if not base_ref or base_ref.startswith("-"):
            raise PMUsageError(f"--base inválido (não pode iniciar com '-'): {base_ref!r}", "--base")
        verify = subprocess.run(
            ["git", "-C", str(root), "rev-parse", "--verify", base_ref],
            capture_output=True,
            text=True,
            check=False,
        )
        if verify.returncode != 0:
            raise PMUsageError(f"Referência Git inválida em --base: '{base_ref}'", "--base")
        cmd = ["git", "-C", str(root), "diff", "-z", "--name-status", f"{base_ref}...HEAD", "--", "pm/eventos"]
        modo = f"base:{base_ref}"
    elif worktree:
        head_ok = subprocess.run(
            ["git", "-C", str(root), "rev-parse", "--verify", "HEAD"],
            capture_output=True,
            text=True,
            check=False,
        )
        if head_ok.returncode != 0:
            return (
                True,
                {"modo": "worktree:sem-head", "adicionados": [], "violacoes": []},
                [],
                [
                    Issue(
                        W_SEM_HISTORICO_GIT,
                        "Repositório Git sem commit inicial (HEAD inexistente); imutabilidade de pm/eventos/ não pôde ser comparada contra histórico.",
                        "pm/eventos",
                    )
                ],
            )
        cmd = ["git", "-C", str(root), "diff", "-z", "--name-status", "HEAD", "--", "pm/eventos"]
        modo = "worktree"
    else:
        cmd = ["git", "-C", str(root), "diff", "-z", "--cached", "--name-status", "--", "pm/eventos"]
        modo = "staged"

    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        raise PMUsageError(f"Falha ao executar git diff ({modo}): {proc.stderr.strip()}", "pm/eventos")

    errors: List[Issue] = []
    adicionados: List[str] = []
    violacoes: List[Dict[str, str]] = []

    tokens = [t for t in proc.stdout.split("\0") if t]
    i = 0
    while i < len(tokens):
        status_code = tokens[i]
        if status_code.startswith(("R", "C")) and i + 2 < len(tokens):
            file_path = f"{tokens[i + 1]} -> {tokens[i + 2]}"
            i += 3
        elif i + 1 < len(tokens):
            file_path = tokens[i + 1]
            i += 2
        else:
            break

        if status_code == "A":
            adicionados.append(file_path)
        else:
            violacoes.append({"status": status_code, "arquivo": file_path})
            errors.append(
                Issue(
                    E_IMMUTABLE,
                    f"Arquivo imutável em pm/eventos/ sofreu operação proibida ({status_code}): '{file_path}'. Crie novo evento referenciando o anterior.",
                    file_path,
                )
            )

    return len(errors) == 0, {"modo": modo, "adicionados": adicionados, "violacoes": violacoes}, errors, []
