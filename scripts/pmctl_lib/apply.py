"""Motor de mutação controlada (pmctl apply): escritor único de pm/estado/ e pm/metricas/itens.csv."""
from __future__ import annotations

import copy
import csv
import re
import shutil
import tempfile
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from .errors import (
    E_DATE_ORDER,
    E_DRIFT,
    E_SCHEMA,
    E_TRANSITION,
    Issue,
    PMDomainError,
    PMUsageError,
)
from .io_utils import (
    append_csv_rows_lf,
    dump_json_canonical,
    load_json_strict,
    parse_iso_datetime,
    resolve_now,
    write_json_atomic,
)
from .schema import load_schema, validate_instance
from .validate import validate_project

ITENS_CSV_HEADER = ["id", "item_id", "de", "para", "efetivo_em", "registrado_em", "origem"]
SAFE_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{1,62}$")


def _format_utc(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _target_path(pm_dir: Path, entidade: str, item_id: Optional[str]) -> Path:
    if entidade == "projeto":
        return pm_dir / "estado" / "projeto.json"
    if entidade == "regras":
        return pm_dir / "regras.json"
    if entidade == "okrs":
        return pm_dir / "estado" / "okrs.json"
    if entidade in ("backlog", "raid"):
        if not item_id or not SAFE_ID_RE.match(item_id):
            raise PMDomainError(
                E_SCHEMA,
                f"ID inválido ou inseguro para '{entidade}': {item_id!r}",
                "/operacoes/id",
            )
        base_dir = (pm_dir / "estado" / entidade).resolve()
        candidate = (base_dir / f"{item_id}.json").resolve()
        if candidate.parent != base_dir:
            raise PMDomainError(E_SCHEMA, f"Path traversal bloqueado em id={item_id!r}", "/operacoes/id")
        return pm_dir / "estado" / entidade / f"{item_id}.json"
    raise PMDomainError(E_SCHEMA, f"Entidade não suportada: '{entidade}'", "/operacoes")


def _check_achados_gate(achados_path: Path, patch_path: Path) -> None:
    if not achados_path.is_file():
        raise PMUsageError(f"Arquivo --achados não encontrado: '{achados_path}'", "--achados")
    doc = load_json_strict(achados_path)
    errs = validate_instance(doc, load_schema("achados"))
    if errs:
        raise PMDomainError(errs[0].code, f"Arquivo --achados inválido: {errs[0].msg}", str(achados_path))
    if doc["veredito"] != "APROVADO":
        raise PMDomainError(
            E_TRANSITION,
            f"Promoção bloqueada pelo gate de auditoria (--achados veredito={doc['veredito']!r})",
            str(achados_path),
        )


def apply_patch(
    root: Path,
    patch_path: Path,
    commit: bool = False,
    efetivo_em_override: Optional[str] = None,
    achados_path: Optional[Path] = None,
    agora: Optional[str] = None,
) -> Tuple[bool, Dict[str, Any], List[Issue], List[Issue]]:
    if not patch_path.is_file():
        raise PMUsageError(f"Arquivo de patch não encontrado: '{patch_path}'", str(patch_path))

    try:
        now_dt = resolve_now(agora)
    except ValueError as exc:
        raise PMUsageError(f"--agora inválido: {exc}", "--agora")

    if efetivo_em_override is not None:
        try:
            parse_iso_datetime(efetivo_em_override)
        except ValueError as exc:
            raise PMUsageError(f"--efetivo-em inválido: {exc}", "--efetivo-em")

    if achados_path is not None:
        _check_achados_gate(achados_path, patch_path)

    patch = load_json_strict(patch_path)
    patch_errs = validate_instance(patch, load_schema("patch"))
    if patch_errs:
        return False, {"modo": "commit" if commit else "dry_run"}, patch_errs, []

    origem = patch["origem"]
    if origem == "ingest":
        return (
            False,
            {"modo": "commit" if commit else "dry_run"},
            [Issue(E_SCHEMA, "origem='ingest' é reservado para 'pmctl ingest csv' e não é permitido em 'pmctl apply'", "/origem")],
            [],
        )
    default_efetivo = efetivo_em_override or patch.get("efetivo_em") or _format_utc(now_dt)
    registrado_str = _format_utc(now_dt)

    pm_dir = root / "pm"
    projeto_path = pm_dir / "estado" / "projeto.json"
    projeto = load_json_strict(projeto_path) if projeto_path.is_file() else {}
    status_source = projeto.get("fonte_por_campo", {}).get("status", "git") if isinstance(projeto, dict) else "git"

    with tempfile.TemporaryDirectory(prefix="pmctl-apply-") as tmp_str:
        sim_root = Path(tmp_str) / "repo"
        sim_root.mkdir(parents=True, exist_ok=True)
        if pm_dir.is_dir():
            shutil.copytree(pm_dir, sim_root / "pm")
        else:
            (sim_root / "pm").mkdir(parents=True, exist_ok=True)
        if (root / "sdd").is_dir():
            shutil.copytree(root / "sdd", sim_root / "sdd")

        sim_pm = sim_root / "pm"
        planned_ops: List[Tuple[str, Path, Optional[Dict[str, Any]]]] = []
        csv_rows: List[Dict[str, str]] = []
        diff_summary: List[Dict[str, Any]] = []

        for idx, op in enumerate(patch["operacoes"]):
            op_kind = op["op"]
            entidade = op["entidade"]
            item_id = op.get("id")
            dados = op.get("dados")
            esperado = op.get("esperado")
            op_efetivo_str = op.get("efetivo_em") or default_efetivo

            op_efetivo_dt = parse_iso_datetime(op_efetivo_str)
            if op_efetivo_dt > now_dt:
                return (
                    False,
                    {"modo": "commit" if commit else "dry_run"},
                    [Issue(E_DATE_ORDER, f"efetivo_em '{op_efetivo_str}' está no futuro", f"/operacoes/{idx}/efetivo_em")],
                    [],
                )

            if op_kind == "delete" and entidade in ("backlog", "raid"):
                return (
                    False,
                    {"modo": "commit" if commit else "dry_run"},
                    [
                        Issue(
                            E_SCHEMA,
                            f"Operação 'delete' é proibida para '{entidade}'; altere status para 'descartado' ou 'fechado'",
                            f"/operacoes/{idx}/op",
                        )
                    ],
                    [],
                )

            sim_target = _target_path(sim_pm, entidade, item_id)
            real_target = _target_path(pm_dir, entidade, item_id)
            existed = sim_target.is_file()
            current_doc: Optional[Dict[str, Any]] = load_json_strict(sim_target) if existed else None

            if esperado is not None:
                if current_doc is None:
                    return (
                        False,
                        {"modo": "commit" if commit else "dry_run"},
                        [Issue(E_DRIFT, f"Pré-condição 'esperado' falhou: '{entidade}/{item_id}' não existe", f"/operacoes/{idx}/esperado")],
                        [],
                    )
                for k, v in esperado.items():
                    if current_doc.get(k) != v:
                        return (
                            False,
                            {"modo": "commit" if commit else "dry_run"},
                            [
                                Issue(
                                    E_DRIFT,
                                    f"Pré-condição 'esperado' falhou em '{entidade}/{item_id}.{k}': esperado {v!r}, atual {current_doc.get(k)!r}",
                                    f"/operacoes/{idx}/esperado/{k}",
                                )
                            ],
                            [],
                        )

            if op_kind == "delete":
                if existed:
                    sim_target.unlink()
                    planned_ops.append(("delete", real_target, None))
                    diff_summary.append({"op": "delete", "caminho": str(real_target.relative_to(root))})
                continue

            if not isinstance(dados, dict):
                return (
                    False,
                    {"modo": "commit" if commit else "dry_run"},
                    [Issue(E_SCHEMA, f"Operação '{op_kind}' exige objeto 'dados'", f"/operacoes/{idx}/dados")],
                    [],
                )

            if op_kind == "update_fields":
                if current_doc is None:
                    return (
                        False,
                        {"modo": "commit" if commit else "dry_run"},
                        [Issue(E_DRIFT, f"update_fields exige registro existente: '{entidade}/{item_id}'", f"/operacoes/{idx}")],
                        [],
                    )
                new_doc = copy.deepcopy(current_doc)
                new_doc.update(dados)
            else:  # upsert
                new_doc = copy.deepcopy(dados)
                if entidade in ("backlog", "raid") and item_id and "id" not in new_doc:
                    new_doc["id"] = item_id

            if entidade in ("backlog", "raid") and item_id and new_doc.get("id") != item_id:
                return (
                    False,
                    {"modo": "commit" if commit else "dry_run"},
                    [
                        Issue(
                            E_SCHEMA,
                            f"Divergência entre id da operação ({item_id!r}) e dados.id ({new_doc.get('id')!r})",
                            f"/operacoes/{idx}/dados/id",
                        )
                    ],
                    [],
                )

            if entidade == "backlog":
                old_status = current_doc.get("status") if isinstance(current_doc, dict) else None
                new_status = new_doc.get("status")
                if old_status != new_status:
                    # P1-5: nenhum patch via apply pode contornar fonte_por_campo.status != 'git'
                    if status_source != "git":
                        return (
                            False,
                            {"modo": "commit" if commit else "dry_run"},
                            [
                                Issue(
                                    E_TRANSITION,
                                    f"Mudança de status bloqueada no apply: fonte_por_campo.status='{status_source}' (não 'git')",
                                    f"/operacoes/{idx}/dados/status",
                                )
                            ],
                            [],
                        )
                    csv_rows.append(
                        {
                            "id": str(uuid.uuid4()),
                            "item_id": new_doc["id"],
                            "de": old_status or "",
                            "para": new_status,
                            "efetivo_em": _format_utc(op_efetivo_dt),
                            "registrado_em": registrado_str,
                            "origem": origem,
                        }
                    )

            write_json_atomic(sim_target, new_doc)
            planned_ops.append(("write", real_target, new_doc))
            diff_summary.append(
                {
                    "op": op_kind,
                    "entidade": entidade,
                    "id": item_id,
                    "caminho": str(real_target.relative_to(root)),
                    "criado": not existed,
                    "alterado": (not existed) or (dump_json_canonical(current_doc) != dump_json_canonical(new_doc)),
                }
            )

        if csv_rows:
            append_csv_rows_lf(sim_pm / "metricas" / "itens.csv", ITENS_CSV_HEADER, csv_rows)

        ok, _, val_errors, val_warnings = validate_project(sim_root, agora=_format_utc(now_dt))
        if not ok:
            return False, {"modo": "commit" if commit else "dry_run", "operacoes": diff_summary}, val_errors, val_warnings

        if commit:
            for action, real_target, doc in planned_ops:
                if action == "write" and doc is not None:
                    write_json_atomic(real_target, doc)
                elif action == "delete" and real_target.is_file():
                    real_target.unlink()
            if csv_rows:
                append_csv_rows_lf(pm_dir / "metricas" / "itens.csv", ITENS_CSV_HEADER, csv_rows)

        return (
            True,
            {
                "modo": "commit" if commit else "dry_run",
                "aplicado": commit,
                "operacoes": diff_summary,
                "transicoes_registradas": len(csv_rows),
            },
            [],
            val_warnings,
        )
