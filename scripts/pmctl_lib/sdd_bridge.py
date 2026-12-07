"""Leitor estrito do contrato de integração com o sdd-template (stdlib puro, sem PyYAML).

Lê exclusivamente escalares de primeiro nível em incremento.yaml:
  id, status, criado_em (obrigatórios) e rigor (opcional).
Listas e blocos aninhados (como 'dominios') são deliberadamente ignorados.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from .errors import E_REF, E_SCHEMA, W_SDD_HISTORICO_DUPLO, Issue, PMDomainError
from .io_utils import parse_iso_date

SCALAR_LINE_RE = re.compile(r"^(id|status|rigor|criado_em):\s*(.+?)\s*$")
SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")
HIST_DIR_RE = re.compile(r"^([0-9]{4}-[0-9]{2}-[0-9]{2})-(.+)$")

VALID_SDD_STATUSES = frozenset({
    "proposto",
    "especificado",
    "em_execucao",
    "consolidado",
    "bloqueado",
})

VALID_SDD_RIGORS = frozenset({"small", "medium", "large"})

SDD_TO_PM_STATUS: Dict[str, str] = {
    "proposto": "refinando",
    "especificado": "pronto",
    "em_execucao": "em_progresso",
    "bloqueado": "bloqueado",
    "consolidado": "concluido",
}


def _strip_yaml_scalar(raw: str) -> str:
    text = raw.strip()
    if not text:
        return ""
    if text[0] in ('"', "'"):
        quote = text[0]
        end = text.find(quote, 1)
        if end != -1:
            return text[1:end].strip()
        return text.strip(quote).strip()
    if " #" in text:
        text = text.split(" #", 1)[0].strip()
    elif text.startswith("#"):
        return ""
    return text.strip()


def parse_incremento_yaml(path: Path) -> Dict[str, Optional[str]]:
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError as exc:
        raise PMDomainError(E_SCHEMA, f"Não foi possível ler '{path}': {exc}", str(path))

    found: Dict[str, str] = {}
    for raw_line in lines:
        if not raw_line or raw_line[0].isspace() or raw_line.lstrip().startswith("#"):
            continue
        match = SCALAR_LINE_RE.match(raw_line)
        if match:
            key = match.group(1)
            val = _strip_yaml_scalar(match.group(2))
            if val:
                found[key] = val

    missing = [k for k in ("id", "status", "criado_em") if k not in found]
    if missing:
        raise PMDomainError(
            E_SCHEMA,
            f"Campos escalares obrigatórios ausentes em '{path}': {', '.join(missing)}",
            str(path),
        )

    if not SLUG_RE.match(found["id"]):
        raise PMDomainError(E_SCHEMA, f"id inválido em '{path}': {found['id']!r}", f"{path}#/id")
    if found["status"] not in VALID_SDD_STATUSES:
        raise PMDomainError(E_SCHEMA, f"status SDD inválido em '{path}': {found['status']!r}", f"{path}#/status")
    try:
        parse_iso_date(found["criado_em"])
    except ValueError as exc:
        raise PMDomainError(E_SCHEMA, f"criado_em inválido em '{path}': {exc}", f"{path}#/criado_em")

    rigor = found.get("rigor")
    if rigor is not None and rigor not in VALID_SDD_RIGORS:
        raise PMDomainError(E_SCHEMA, f"rigor SDD inválido em '{path}': {rigor!r}", f"{path}#/rigor")

    return {
        "id": found["id"],
        "status": found["status"],
        "criado_em": found["criado_em"],
        "rigor": rigor,
        "pm_status_sugerido": SDD_TO_PM_STATUS[found["status"]],
    }


def resolve_sdd_increment(root: Path, slug: str) -> Tuple[Optional[Dict[str, Optional[str]]], List[Issue]]:
    """Resolve sdd_slug procurando em sdd/incrementos/<slug> e sdd/historico/*-<slug>.

    Se o mesmo slug existir simultaneamente nos dois locais, falha com E_REF.
    """
    warnings: List[Issue] = []
    if not SLUG_RE.match(slug):
        raise PMDomainError(E_SCHEMA, f"sdd_slug inválido: '{slug}'", f"sdd_slug:{slug}")

    active_path = root / "sdd" / "incrementos" / slug / "incremento.yaml"
    active_exists = active_path.is_file()

    hist_dir = root / "sdd" / "historico"
    hist_matches: List[Tuple[str, Path]] = []
    if hist_dir.is_dir():
        for entry in sorted(hist_dir.iterdir()):
            if not entry.is_dir():
                continue
            m = HIST_DIR_RE.match(entry.name)
            if m and m.group(2) == slug:
                cand = entry / "incremento.yaml"
                if cand.is_file():
                    hist_matches.append((m.group(1), cand))

    if active_exists and hist_matches:
        raise PMDomainError(
            E_REF,
            f"sdd_slug '{slug}' existe simultaneamente em sdd/incrementos/ e sdd/historico/",
            f"sdd/{slug}",
        )

    if active_exists:
        parsed = parse_incremento_yaml(active_path)
        parsed["localizacao"] = "incrementos"
        parsed["caminho"] = str(active_path.relative_to(root))
        parsed["data_fechamento"] = None
        return parsed, warnings

    if hist_matches:
        hist_matches.sort(key=lambda pair: pair[0])
        if len(hist_matches) > 1:
            warnings.append(
                Issue(
                    W_SDD_HISTORICO_DUPLO,
                    f"sdd_slug '{slug}' encontrado em múltiplas datas em sdd/historico/; usando a mais recente ({hist_matches[-1][0]})",
                    f"sdd/historico/{hist_matches[-1][0]}-{slug}",
                )
            )
        fecha_data, latest_path = hist_matches[-1]
        parsed = parse_incremento_yaml(latest_path)
        parsed["localizacao"] = "historico"
        parsed["caminho"] = str(latest_path.relative_to(root))
        parsed["data_fechamento"] = fecha_data
        return parsed, warnings

    return None, warnings
