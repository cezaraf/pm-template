"""Ingestão declarativa e idempotente de CSV externo via mapa JSON (pmctl ingest csv --tipo --mapa)."""
from __future__ import annotations

import csv
import shutil
import tempfile
import uuid
from datetime import timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

from .apply import ITENS_CSV_HEADER
from .errors import E_DATE_ORDER, E_REF, E_SCHEMA, E_TRANSITION, Issue, PMUsageError
from .io_utils import (
    append_csv_rows_lf,
    load_json_strict,
    parse_iso_date,
    parse_iso_datetime,
    resolve_now,
    write_json_atomic,
)
from .metrics import CICLOS_CSV_HEADER
from .schema import load_schema, validate_instance
from .validate import validate_project


def _normalize_timestamp(val: str) -> str:
    val = val.strip()
    if not val:
        return ""
    try:
        dt = parse_iso_datetime(val)
        return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    except ValueError:
        dt = parse_iso_date(val[:10])
        return dt.strftime("%Y-%m-%dT00:00:00Z")


def _load_existing_ids(csv_path: Path) -> Tuple[Set[str], Set[str]]:
    row_ids: Set[str] = set()
    ciclos: Set[str] = set()
    if csv_path.is_file():
        with csv_path.open("r", encoding="utf-8-sig", newline="") as handle:
            for row in csv.DictReader(handle):
                if row.get("id"):
                    row_ids.add(row["id"].strip())
                if row.get("ciclo"):
                    ciclos.add(row["ciclo"].strip())
    return row_ids, ciclos


def ingest_csv(
    root: Path,
    tipo: str,
    mapa_path: Path,
    csv_path: Path,
    commit: bool = False,
    agora: Optional[str] = None,
) -> Tuple[bool, Dict[str, Any], List[Issue], List[Issue]]:
    if tipo not in ("itens", "ciclos"):
        raise PMUsageError(f"--tipo inválido: '{tipo}' (use 'itens' ou 'ciclos')", "--tipo")
    if not mapa_path.is_file():
        raise PMUsageError(f"Arquivo --mapa não encontrado: '{mapa_path}'", "--mapa")
    if not csv_path.is_file():
        raise PMUsageError(f"Arquivo CSV não encontrado: '{csv_path}'", str(csv_path))

    try:
        now_dt = resolve_now(agora)
    except ValueError as exc:
        raise PMUsageError(f"--agora inválido: {exc}", "--agora")

    mapa = load_json_strict(mapa_path)
    if not isinstance(mapa, dict) or not isinstance(mapa.get("colunas"), dict):
        return False, {}, [Issue(E_SCHEMA, "Mapa JSON inválido: exige objeto 'colunas'", str(mapa_path))], []

    col_map: Dict[str, str] = mapa["colunas"]
    status_map: Dict[str, str] = mapa.get("mapa_status", {})
    mapa_fonte: Optional[str] = mapa.get("fonte")
    registrado_str = now_dt.strftime("%Y-%m-%dT%H:%M:%SZ")

    pm_dir = root / "pm"
    projeto = load_json_strict(pm_dir / "estado" / "projeto.json")
    status_source = projeto.get("fonte_por_campo", {}).get("status", "git")
    dest = pm_dir / "metricas" / ("itens.csv" if tipo == "itens" else "ciclos.csv")
    existing_row_ids, existing_ciclos = _load_existing_ids(dest)

    # Indexa backlog local por id e por ext_ref para ligar chaves externas (ex.: PROJ-123)
    backlog_by_id: Dict[str, Dict[str, Any]] = {}
    id_by_ext_ref: Dict[str, str] = {}
    bdir = pm_dir / "estado" / "backlog"
    if bdir.is_dir():
        for p in sorted(bdir.glob("*.json")):
            doc = load_json_strict(p)
            backlog_by_id[doc["id"]] = doc
            if doc.get("ext_ref"):
                id_by_ext_ref[str(doc["ext_ref"])] = doc["id"]

    out_rows: List[Dict[str, str]] = []
    backlog_updates: Dict[str, Dict[str, Any]] = {}
    skipped_dups = 0
    errors: List[Issue] = []

    with csv_path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if not reader.fieldnames:
            return False, {}, [Issue(E_SCHEMA, f"CSV vazio ou sem cabeçalho: '{csv_path}'", str(csv_path))], []

        if tipo == "itens":
            row_schema = load_schema("itens-csv")
            # Descobre última transição já gravada por item
            existing_by_item: Dict[str, str] = {}
            if dest.is_file():
                with dest.open("r", encoding="utf-8-sig", newline="") as h_ex:
                    rows_ex = list(csv.DictReader(h_ex))
                    rows_ex.sort(key=lambda r: (r["efetivo_em"], r["registrado_em"], r["id"]))
                    for r in rows_ex:
                        existing_by_item[r["item_id"].strip()] = r["para"].strip()

            for idx, src in enumerate(reader, start=2):
                raw_key = (src.get(col_map.get("item_id", ""), "") or "").strip()
                created_raw = (src.get(col_map.get("criado_em", ""), "") or "").strip()
                resolved_raw = (src.get(col_map.get("resolvido_em", ""), "") or "").strip()
                status_raw = (src.get(col_map.get("status", ""), "") or "").strip()
                mapped_status = status_map.get(status_raw, status_raw.lower() if status_raw else "backlog")

                if not raw_key or not created_raw:
                    errors.append(Issue(E_SCHEMA, f"Linha {idx} sem item_id ou criado_em", f"{csv_path}:linha-{idx}"))
                    continue

                resolved_id = raw_key if raw_key in backlog_by_id else id_by_ext_ref.get(raw_key)
                if not resolved_id:
                    errors.append(
                        Issue(
                            E_REF,
                            f"Item '{raw_key}' (linha {idx}) não corresponde a nenhum id ou ext_ref em pm/estado/backlog/",
                            f"{csv_path}:linha-{idx}",
                        )
                    )
                    continue

                try:
                    created_iso = _normalize_timestamp(created_raw)
                except ValueError as exc:
                    errors.append(Issue(E_DATE_ORDER, f"Data criado_em inválida na linha {idx} ('{created_raw}'): {exc}", f"{csv_path}:linha-{idx}"))
                    continue

                create_uuid = str(uuid.uuid5(uuid.NAMESPACE_URL, f"ingest:{resolved_id}:create:{created_iso}"))
                if create_uuid in existing_row_ids:
                    skipped_dups += 1
                elif resolved_id not in existing_by_item:
                    row_create = {
                        "id": create_uuid,
                        "item_id": resolved_id,
                        "de": "",
                        "para": "backlog",
                        "efetivo_em": created_iso,
                        "registrado_em": registrado_str,
                        "origem": "ingest",
                    }
                    sch_errs = validate_instance(row_create, row_schema, path=f"{csv_path}:linha-{idx}")
                    if sch_errs:
                        errors.extend(sch_errs)
                        continue
                    out_rows.append(row_create)
                    existing_row_ids.add(create_uuid)
                    existing_by_item[resolved_id] = "backlog"

                if resolved_raw and mapped_status == "concluido":
                    try:
                        resolved_iso = _normalize_timestamp(resolved_raw)
                    except ValueError as exc:
                        errors.append(Issue(E_DATE_ORDER, f"Data resolvido_em inválida na linha {idx} ('{resolved_raw}'): {exc}", f"{csv_path}:linha-{idx}"))
                        continue

                    done_uuid = str(uuid.uuid5(uuid.NAMESPACE_URL, f"ingest:{resolved_id}:done:{resolved_iso}"))
                    if done_uuid in existing_row_ids:
                        skipped_dups += 1
                    else:
                        prev_st = existing_by_item.get(resolved_id, "backlog")
                        # R-2: não alterar status se fonte_por_campo.status não corresponder à fonte do mapa, nem reabrir descartado
                        if prev_st != "concluido":
                            if not mapa_fonte or status_source != mapa_fonte:
                                errors.append(
                                    Issue(
                                        E_TRANSITION,
                                        f"Ingestão de status bloqueada para '{resolved_id}': fonte_por_campo.status='{status_source}' != mapa.fonte='{mapa_fonte}'",
                                        f"{csv_path}:linha-{idx}",
                                    )
                                )
                                continue
                            if backlog_by_id[resolved_id].get("status") == "descartado":
                                errors.append(
                                    Issue(
                                        E_TRANSITION,
                                        f"Item '{resolved_id}' está 'descartado' e não pode ser concluído via ingest",
                                        f"{csv_path}:linha-{idx}",
                                    )
                                )
                                continue
                            # R-1: NÃO cria transição sintética backlog -> em_progresso; grava backlog -> concluido real
                            row_done = {
                                "id": done_uuid,
                                "item_id": resolved_id,
                                "de": prev_st,
                                "para": "concluido",
                                "efetivo_em": resolved_iso,
                                "registrado_em": registrado_str,
                                "origem": "ingest",
                            }
                            sch_errs = validate_instance(row_done, row_schema, path=f"{csv_path}:linha-{idx}")
                            if sch_errs:
                                errors.extend(sch_errs)
                                continue
                            out_rows.append(row_done)
                            existing_row_ids.add(done_uuid)
                            existing_by_item[resolved_id] = "concluido"
                            updated_doc = dict(backlog_by_id[resolved_id])
                            updated_doc["status"] = "concluido"
                            updated_doc["atualizado_em"] = resolved_iso
                            backlog_updates[resolved_id] = updated_doc
        else:  # ciclos
            row_schema = load_schema("ciclos-csv")
            for idx, src in enumerate(reader, start=2):
                ciclo_id = (src.get(col_map.get("ciclo", "ciclo"), "") or "").strip()
                if ciclo_id in existing_ciclos:
                    skipped_dups += 1
                    continue
                row_uuid = str(uuid.uuid5(uuid.NAMESPACE_URL, f"ingest-ciclo:{ciclo_id}"))
                if row_uuid in existing_row_ids:
                    skipped_dups += 1
                    continue
                parsed: Dict[str, Any] = {
                    "id": row_uuid,
                    "ciclo": ciclo_id,
                    "inicio": (src.get(col_map.get("inicio", "inicio"), "") or "").strip(),
                    "fim": (src.get(col_map.get("fim", "fim"), "") or "").strip(),
                }
                conv_ok = True
                for f in ("planejado", "entregue", "bugs_abertos", "bugs_fechados", "scope_creep"):
                    try:
                        parsed[f] = int((src.get(col_map.get(f, f), "0") or "0").strip())
                    except ValueError:
                        errors.append(Issue(E_SCHEMA, f"Campo '{f}' não numérico na linha {idx}", f"{csv_path}:linha-{idx}"))
                        conv_ok = False
                if not conv_ok:
                    continue
                sch_errs = validate_instance(parsed, row_schema, path=f"{csv_path}:linha-{idx}")
                if sch_errs:
                    errors.extend(sch_errs)
                    continue
                out_rows.append({k: str(v) for k, v in parsed.items()})
                existing_row_ids.add(row_uuid)
                existing_ciclos.add(ciclo_id)

    if errors:
        return False, {"modo": "commit" if commit else "dry_run", "linhas_validas": len(out_rows)}, errors, []

    header = ITENS_CSV_HEADER if tipo == "itens" else CICLOS_CSV_HEADER

    # Simula e valida o repositório inteiro antes de gravar no disco real
    with tempfile.TemporaryDirectory(prefix="pmctl-ingest-") as tmp_str:
        sim_root = Path(tmp_str) / "repo"
        sim_root.mkdir(parents=True)
        shutil.copytree(pm_dir, sim_root / "pm")
        if (root / "sdd").is_dir():
            shutil.copytree(root / "sdd", sim_root / "sdd")

        for iid, udoc in backlog_updates.items():
            write_json_atomic(sim_root / "pm" / "estado" / "backlog" / f"{iid}.json", udoc)
        if out_rows:
            sim_dest = sim_root / "pm" / "metricas" / ("itens.csv" if tipo == "itens" else "ciclos.csv")
            append_csv_rows_lf(sim_dest, header, out_rows)

        ok, _, val_errs, val_warns = validate_project(sim_root, agora=registrado_str)
        if not ok:
            return False, {"modo": "commit" if commit else "dry_run", "linhas_processadas": len(out_rows)}, val_errs, val_warns

        if commit:
            for iid, udoc in backlog_updates.items():
                write_json_atomic(pm_dir / "estado" / "backlog" / f"{iid}.json", udoc)
            if out_rows:
                append_csv_rows_lf(dest, header, out_rows)

    return (
        True,
        {
            "modo": "commit" if commit else "dry_run",
            "aplicado": commit,
            "destino": str(dest.relative_to(root)),
            "linhas_processadas": len(out_rows),
            "duplicatas_ignoradas": skipped_dups,
            "itens_backlog_atualizados": sorted(backlog_updates.keys()),
        },
        [],
        val_warns,
    )
