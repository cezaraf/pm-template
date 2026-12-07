"""Motor único de regras de governança de PR (consumido pelo Danger.js via pmctl pr-check --json)."""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Dict, List, Tuple

from .errors import E_REF, E_SCHEMA, Issue, PMUsageError
from .io_utils import load_json_strict

LGPD_CHECKBOX_RE = re.compile(r"(?im)^[ \t]*[-*][ \t]*\[x\][ \t]*[^\n]*\blgpd\b")


def run_pr_check(root: Path, pr_input_path: Path) -> Tuple[bool, Dict[str, Any], List[Issue], List[Issue]]:
    if not pr_input_path.is_file():
        raise PMUsageError(f"Arquivo --input não encontrado: '{pr_input_path}'", "--input")

    projeto = load_json_strict(root / "pm" / "estado" / "projeto.json")
    regras = load_json_strict(root / "pm" / "regras.json")
    pr_cfg = regras["pr_check"]
    pr_data = load_json_strict(pr_input_path)

    pr = pr_data.get("pr", {})
    title = str(pr.get("title") or "")
    body = str(pr.get("body") or "")
    additions = int(pr.get("additions", 0))
    deletions = int(pr.get("deletions", 0))
    changed_files: List[str] = list(pr_data.get("changed_files", []))
    reviews: List[Dict[str, Any]] = list(pr_data.get("reviews", []))
    coverage = pr_data.get("coverage")
    base_coverage = pr_data.get("base_coverage")
    lgpd_ok = bool(pr_data.get("lgpd_checklist_confirmado", False))

    falhas: List[Dict[str, str]] = []
    avisos: List[Dict[str, str]] = []
    infos: List[str] = []
    errors: List[Issue] = []

    # 1. Referência de item no título/descrição
    pattern = pr_cfg["id_regex"]
    text = f"{title}\n{body}"
    match = re.search(pattern, text)
    referenced_id = match.group(0) if match else None
    if not referenced_id:
        msg = f"Referência a item de backlog/SDD não encontrada no título ou descrição (padrão: {pattern})."
        falhas.append({"regra": "referencia_item", "mensagem": msg})
        errors.append(Issue(E_REF, msg, "pr/title"))
    else:
        infos.append(f"Referência encontrada: {referenced_id}")
        if re.match(r"^(EPIC|FEAT|US|TASK|BUG)-[0-9]{3,}$", referenced_id):
            item_path = root / "pm" / "estado" / "backlog" / f"{referenced_id}.json"
            if not item_path.is_file():
                msg = f"Item referenciado '{referenced_id}' não existe em pm/estado/backlog/."
                falhas.append({"regra": "item_existente", "mensagem": msg})
                errors.append(Issue(E_REF, msg, "pr/title"))
            else:
                item_doc = load_json_strict(item_path)
                if item_doc.get("status") == "descartado":
                    msg = f"Item referenciado '{referenced_id}' está com status 'descartado'."
                    falhas.append({"regra": "item_ativo", "mensagem": msg})
                    errors.append(Issue(E_REF, msg, "pr/title"))

    # 2. P1-4: considera apenas o último estado não-COMMENTED de cada revisor
    last_state_by_author: Dict[str, str] = {}
    for r in reviews:
        author = r.get("author")
        state = r.get("state")
        if not author or not state or state == "COMMENTED":
            continue
        last_state_by_author[author] = state
    approved_authors = sorted(a for a, st in last_state_by_author.items() if st == "APPROVED")

    crit_prefixes: List[str] = list(pr_cfg.get("arquivos_criticos", []))

    def _matches_critical(fpath: str, pattern: str) -> bool:
        norm = pattern.strip()
        if not norm:
            return False
        if norm.endswith("/**"):
            prefix = norm[:-2]
            return fpath.startswith(prefix) or fpath == norm[:-3]
        if "*" in norm or "?" in norm:
            from fnmatch import fnmatch
            return fnmatch(fpath, norm)
        return fpath.startswith(norm)

    touched_critical = [f for f in changed_files if any(_matches_critical(f, pref) for pref in crit_prefixes)]
    min_aprov = int(pr_cfg["min_aprovadores_critico"])
    if touched_critical:
        if len(approved_authors) < min_aprov:
            msg = (
                f"Arquivo crítico modificado com aprovadores insuficientes "
                f"(necessário >= {min_aprov}, atual: {len(approved_authors)}): {', '.join(touched_critical)}"
            )
            falhas.append({"regra": "aprovadores_criticos", "mensagem": msg})
            errors.append(Issue(E_SCHEMA, msg, "pr/reviews"))
        else:
            infos.append(f"Arquivo crítico com {len(approved_authors)} aprovadores — requisito atendido.")

    # 3. P1-4: LGPD exige [x] e 'lgpd' na MESMA linha de checklist (ou flag explícita)
    if projeto.get("gatilhos", {}).get("dados_pessoais"):
        has_lgpd_marker = lgpd_ok or (LGPD_CHECKBOX_RE.search(body) is not None)
        if touched_critical and not has_lgpd_marker:
            msg = "Projeto com gatilho dados_pessoais=true: alteração em caminho crítico exige linha '- [x] ... LGPD' confirmada no PR."
            falhas.append({"regra": "checklist_lgpd", "mensagem": msg})
            errors.append(Issue(E_SCHEMA, msg, "pr/body"))
        elif has_lgpd_marker:
            infos.append("Checklist LGPD confirmado no PR.")

    # 4. Tamanho do PR (aviso)
    total_lines = additions + deletions
    max_lines = int(pr_cfg["max_linhas_pr"])
    if total_lines > max_lines:
        avisos.append(
            {
                "regra": "tamanho_pr",
                "mensagem": f"PR grande detectado ({total_lines} linhas alteradas > limite {max_lines}). Considere dividir.",
            }
        )

    # 5. Queda de cobertura (aviso)
    if isinstance(coverage, dict) and isinstance(base_coverage, dict):
        pct_now = coverage.get("total", {}).get("lines", {}).get("pct")
        pct_base = base_coverage.get("total", {}).get("lines", {}).get("pct")
        if isinstance(pct_now, (int, float)) and isinstance(pct_base, (int, float)):
            drop = round(float(pct_base) - float(pct_now), 2)
            max_drop = float(pr_cfg["max_queda_cobertura_pp"])
            if drop > max_drop:
                avisos.append(
                    {
                        "regra": "queda_cobertura",
                        "mensagem": f"Cobertura caiu {drop} pp (de {pct_base}% para {pct_now}%; limite {max_drop} pp).",
                    }
                )
            else:
                infos.append(f"Cobertura de testes: {pct_now}% (variação {-drop:+.1f} pp) — dentro do limite.")

    # 6. Descrição mínima (aviso)
    min_desc = int(pr_cfg["min_descricao_chars"])
    if len(body.strip()) < min_desc:
        avisos.append(
            {
                "regra": "descricao_minima",
                "mensagem": f"Descrição do PR muito curta ({len(body.strip())} chars < mínimo {min_desc}).",
            }
        )

    ok = len(falhas) == 0
    return (
        ok,
        {
            "status": "OK" if ok else "FALHOU",
            "referencia": referenced_id,
            "linhas_alteradas": total_lines,
            "aprovadores": approved_authors,
            "falhas": falhas,
            "avisos": avisos,
            "informacoes": infos,
        },
        errors,
        [],
    )
