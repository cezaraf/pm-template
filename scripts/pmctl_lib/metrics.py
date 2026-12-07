"""Flow Metrics, Cockpit AIOps de 5 dimensões (verde/amarelo/vermelho/sem_dado) e metrics fechar-ciclo."""
from __future__ import annotations

import csv
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from .errors import E_DATE_ORDER, E_DUP, W_SEM_DADO_METRICA, Issue, PMUsageError
from .io_utils import append_csv_rows_lf, load_json_strict, parse_iso_date, parse_iso_datetime, resolve_now
from .schema import load_schema, validate_instance
from .sdd_bridge import resolve_sdd_increment

CICLOS_CSV_HEADER = [
    "id",
    "ciclo",
    "inicio",
    "fim",
    "planejado",
    "entregue",
    "bugs_abertos",
    "bugs_fechados",
    "scope_creep",
]


def _eval_dimension(value: Optional[float], dim_cfg: Dict[str, Any]) -> str:
    if value is None:
        return "sem_dado"
    am = float(dim_cfg["amarelo_a_partir_de"])
    vm = float(dim_cfg["vermelho_a_partir_de"])
    if dim_cfg["sentido"] == "maior_pior":
        if value >= vm:
            return "vermelho"
        if value >= am:
            return "amarelo"
        return "verde"
    else:
        if value <= vm:
            return "vermelho"
        if value <= am:
            return "amarelo"
        return "verde"


def compute_metrics(
    root: Path,
    agora: Optional[str] = None,
    forecast_p85_override: Optional[float] = None,
) -> Tuple[bool, Dict[str, Any], List[Issue], List[Issue]]:
    try:
        now_dt = resolve_now(agora)
    except ValueError as exc:
        raise PMUsageError(f"--agora inválido: {exc}", "--agora")

    projeto = load_json_strict(root / "pm" / "estado" / "projeto.json")
    regras = load_json_strict(root / "pm" / "regras.json")
    fluxo_cfg = regras["fluxo"]
    status_inicio = set(fluxo_cfg["status_inicio"])
    status_fim = set(fluxo_cfg["status_fim"])
    status_excl = set(fluxo_cfg["status_excluidos"])
    wip_parado_dias = int(regras["cockpit"]["wip_parado_dias"])

    backlog: Dict[str, Dict[str, Any]] = {}
    bdir = root / "pm" / "estado" / "backlog"
    if bdir.is_dir():
        for p in sorted(bdir.glob("*.json")):
            doc = load_json_strict(p)
            backlog[doc["id"]] = doc

    raid: Dict[str, Dict[str, Any]] = {}
    rdir = root / "pm" / "estado" / "raid"
    if rdir.is_dir():
        for p in sorted(rdir.glob("*.json")):
            doc = load_json_strict(p)
            raid[doc["id"]] = doc

    per_item: Dict[str, List[Tuple[datetime, Dict[str, str]]]] = {}
    itens_csv = root / "pm" / "metricas" / "itens.csv"
    if itens_csv.is_file():
        with itens_csv.open("r", encoding="utf-8-sig", newline="") as handle:
            for row in csv.DictReader(handle):
                dt = parse_iso_datetime(row["efetivo_em"].strip())
                per_item.setdefault(row["item_id"].strip(), []).append((dt, row))
        for entries in per_item.values():
            entries.sort(key=lambda t: (t[0], t[1]["registrado_em"], t[1]["id"]))

    lead_times: List[float] = []
    cycle_times: List[float] = []
    wip_ages: Dict[str, float] = {}
    wip_parado_itens: List[str] = []

    for iid, item in sorted(backlog.items()):
        if item["tipo"] == "epico" or item["status"] in status_excl:
            continue
        entries = per_item.get(iid, [])
        item_created = parse_iso_datetime(item["criado_em"])
        created_dt = min(entries[0][0], item_created) if entries else item_created
        start_dt: Optional[datetime] = None
        end_dt: Optional[datetime] = None
        last_dt = entries[-1][0] if entries else created_dt

        for dt, row in entries:
            if row["para"] in status_inicio and start_dt is None:
                start_dt = dt
            if row["para"] in status_fim:
                end_dt = dt

        if item["status"] in status_fim and end_dt is not None:
            lead_times.append(max(0.0, (end_dt - created_dt).total_seconds() / 86400.0))
            if start_dt is not None:
                cycle_times.append(max(0.0, (end_dt - start_dt).total_seconds() / 86400.0))
        elif item["status"] in status_inicio:
            age_days = max(0.0, (now_dt - (start_dt or last_dt)).total_seconds() / 86400.0)
            wip_ages[iid] = round(age_days, 2)
            days_stale = max(0.0, (now_dt - last_dt).total_seconds() / 86400.0)
            if days_stale > wip_parado_dias:
                wip_parado_itens.append(iid)

    warnings: List[Issue] = []
    lead_avg = round(sum(lead_times) / len(lead_times), 2) if lead_times else None
    cycle_avg = round(sum(cycle_times) / len(cycle_times), 2) if cycle_times else None
    if cycle_avg is None:
        warnings.append(
            Issue(W_SEM_DADO_METRICA, "Cycle Time indisponível (sem itens concluídos com transição de início registrada)", "pm/metricas/itens.csv")
        )

    ciclos_rows: List[Dict[str, Any]] = []
    ciclos_csv = root / "pm" / "metricas" / "ciclos.csv"
    if ciclos_csv.is_file():
        with ciclos_csv.open("r", encoding="utf-8-sig", newline="") as handle:
            for row in csv.DictReader(handle):
                ciclos_rows.append(
                    {
                        "ciclo": row["ciclo"],
                        "inicio": row["inicio"],
                        "fim": row["fim"],
                        "planejado": int(row["planejado"]),
                        "entregue": int(row["entregue"]),
                        "bugs_abertos": int(row["bugs_abertos"]),
                        "bugs_fechados": int(row["bugs_fechados"]),
                        "scope_creep": int(row["scope_creep"]),
                    }
                )
        ciclos_rows.sort(key=lambda r: r["inicio"])

    bugs_saldo_acum = sum(r["bugs_abertos"] - r["bugs_fechados"] for r in ciclos_rows)
    consec_bugs_pos = 0
    for r in reversed(ciclos_rows):
        if r["bugs_abertos"] > r["bugs_fechados"]:
            consec_bugs_pos += 1
        else:
            break

    taxa_entrega: Optional[float] = None
    scope_creep_ultimo = 0
    if ciclos_rows:
        ult = ciclos_rows[-1]
        taxa_entrega = round(ult["entregue"] / ult["planejado"], 4) if ult["planejado"] > 0 else None
        scope_creep_ultimo = ult["scope_creep"]

    blockers_ext_sem_dono = [
        r for r in raid.values() if r["status"] in ("aberto", "escalado") and r.get("bloqueador") and not r.get("dono")
    ]
    blockers_ext_ativos = [
        r for r in raid.values() if r["status"] in ("aberto", "escalado") and (r.get("bloqueador") or r["tipo"] == "dependencia")
    ]

    # P1-2: filtra apenas marcos futuros (data_alvo >= agora) e usa forecast_p85_override quando fornecido
    razao_marco: Optional[float] = None
    p85_semanas: Optional[float] = forecast_p85_override
    if p85_semanas is None:
        snap_path = root / "pm" / "publicado" / "snapshot.json"
        if snap_path.is_file():
            snap = load_json_strict(snap_path)
            fr = snap.get("forecast_resumo")
            if isinstance(fr, dict) and isinstance(fr.get("p85_semanas"), (int, float)):
                p85_semanas = float(fr["p85_semanas"])

    marcos_futuros = sorted(
        [
            m
            for m in projeto.get("marcos", [])
            if m.get("critico", True) and parse_iso_date(m["data_alvo"]) >= now_dt
        ],
        key=lambda m: m["data_alvo"],
    )
    if marcos_futuros and p85_semanas is not None:
        marco_dt = parse_iso_date(marcos_futuros[0]["data_alvo"])
        semanas_ate_marco = max(0.01, (marco_dt - now_dt).total_seconds() / (86400.0 * 7.0))
        razao_marco = round(p85_semanas / semanas_ate_marco, 4)

    metricas_vals: Dict[str, Optional[float]] = {
        "lead_time_medio_dias": lead_avg,
        "cycle_time_medio_dias": cycle_avg,
        "ciclos_consecutivos_saldo_bugs_positivo": float(consec_bugs_pos) if ciclos_rows else None,
        "bugs_saldo_acumulado": float(bugs_saldo_acum),
        "blockers_externos_com_dono": float(len(blockers_ext_ativos)),
        "taxa_entrega_ciclo": taxa_entrega,
        "razao_p85_sobre_prazo_marco": razao_marco,
        "wip_parado_itens": float(len(wip_parado_itens)),
        "scope_creep_itens": float(scope_creep_ultimo) if ciclos_rows else None,
    }

    cockpit: Dict[str, str] = {}
    for dim_name, dim_cfg in regras["cockpit"]["dimensoes"].items():
        m_key = dim_cfg["metrica"]
        color = _eval_dimension(metricas_vals.get(m_key), dim_cfg)
        if dim_name == "dependencias_externas" and blockers_ext_sem_dono:
            color = "vermelho"
        cockpit[dim_name] = color

    colors = set(cockpit.values())
    if "vermelho" in colors:
        saude_geral = "vermelho"
    elif "amarelo" in colors:
        saude_geral = "amarelo"
    elif "verde" in colors:
        saude_geral = "verde"
    else:
        saude_geral = "sem_dado"

    resumo_backlog = {
        "total": len(backlog),
        "backlog": sum(1 for i in backlog.values() if i["status"] == "backlog"),
        "em_progresso": sum(1 for i in backlog.values() if i["status"] == "em_progresso"),
        "bloqueados": sum(1 for i in backlog.values() if i["status"] == "bloqueado"),
        "concluidos": sum(1 for i in backlog.values() if i["status"] == "concluido"),
    }

    data = {
        "saude_geral": saude_geral,
        "cockpit": cockpit,
        "metricas": metricas_vals,
        "wip_idades_dias": wip_ages,
        "wip_parado_lista": wip_parado_itens,
        "ciclos_registrados": len(ciclos_rows),
        "tendencia_min_ciclos": regras["cockpit"]["tendencia_min_ciclos"],
        "resumo_backlog": resumo_backlog,
    }
    return True, data, [], warnings


def close_cycle(
    root: Path,
    ciclo: str,
    inicio: str,
    fim: str,
    planejado: Optional[int] = None,
    entregue: Optional[int] = None,
    bugs_abertos: int = 0,
    bugs_fechados: int = 0,
    scope_creep: int = 0,
    commit: bool = False,
    agora: Optional[str] = None,
) -> Tuple[bool, Dict[str, Any], List[Issue], List[Issue]]:
    try:
        dt_ini = parse_iso_date(inicio)
        dt_fim = parse_iso_date(fim)
    except ValueError as exc:
        raise PMUsageError(str(exc), "inicio/fim")
    try:
        now_dt = resolve_now(agora)
    except ValueError as exc:
        raise PMUsageError(f"--agora inválido: {exc}", "--agora")
    if dt_ini > dt_fim:
        return False, {}, [Issue(E_DATE_ORDER, f"inicio ({inicio}) > fim ({fim})", "ciclos.csv")], []
    if dt_fim.date() > now_dt.date():
        return (
            False,
            {},
            [Issue(E_DATE_ORDER, f"Não é permitido fechar ciclo com fim futuro ({fim} > {now_dt.date().isoformat()})", "ciclos.csv")],
            [],
        )

    regras = load_json_strict(root / "pm" / "regras.json")
    tipos_tp = set(regras["forecast"]["tipos_throughput"])

    ciclos_path = root / "pm" / "metricas" / "ciclos.csv"
    if ciclos_path.is_file():
        with ciclos_path.open("r", encoding="utf-8-sig", newline="") as handle:
            for row in csv.DictReader(handle):
                if row.get("ciclo") == ciclo:
                    return False, {}, [Issue(E_DUP, f"Ciclo '{ciclo}' já registrado em pm/metricas/ciclos.csv", "pm/metricas/ciclos.csv")], []

    backlog: Dict[str, Dict[str, Any]] = {}
    bdir = root / "pm" / "estado" / "backlog"
    if bdir.is_dir():
        for p in sorted(bdir.glob("*.json")):
            doc = load_json_strict(p)
            backlog[doc["id"]] = doc

    sdd_sync_notes: List[Dict[str, Any]] = []
    if (root / "sdd").is_dir():
        for iid, it in sorted(backlog.items()):
            slug = it.get("sdd_slug")
            if slug:
                inc, _ = resolve_sdd_increment(root, slug)
                if inc is not None:
                    sdd_sync_notes.append(
                        {"item_id": iid, "sdd_slug": slug, "status_pm": it["status"], "status_sdd_sugerido": inc["pm_status_sugerido"]}
                    )

    # Alinhado com forecast.tipos_throughput para manter numerador/denominador consistentes
    itens_do_ciclo = [it for it in backlog.values() if it.get("ciclo") == ciclo and it["tipo"] in tipos_tp]
    calc_planejado = planejado if planejado is not None else len(itens_do_ciclo)
    calc_entregue = entregue if entregue is not None else sum(1 for it in itens_do_ciclo if it["status"] == "concluido")

    row_typed: Dict[str, Any] = {
        "id": str(uuid.uuid4()),
        "ciclo": ciclo,
        "inicio": inicio,
        "fim": fim,
        "planejado": calc_planejado,
        "entregue": calc_entregue,
        "bugs_abertos": bugs_abertos,
        "bugs_fechados": bugs_fechados,
        "scope_creep": scope_creep,
    }
    sch_errs = validate_instance(row_typed, load_schema("ciclos-csv"), path="pm/metricas/ciclos.csv")
    if sch_errs:
        return False, {}, sch_errs, []

    row_str = {k: str(v) for k, v in row_typed.items()}
    if commit:
        append_csv_rows_lf(ciclos_path, CICLOS_CSV_HEADER, [row_str])

    return (
        True,
        {
            "modo": "commit" if commit else "dry_run",
            "aplicado": commit,
            "linha_ciclo": row_str,
            "sdd_verificados": sdd_sync_notes,
        },
        [],
        [],
    )
