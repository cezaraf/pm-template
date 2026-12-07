"""Exportação (visões Markdown, JSON, snapshot de portfólio), importação de OKRs externos e agregação de portfólio."""
from __future__ import annotations

import copy
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from .errors import E_DATE_ORDER, E_DUP, E_STALE_SNAPSHOT, E_VERSION, Issue, PMUsageError
from .forecast import run_forecast
from .io_utils import load_json_strict, parse_iso_date, parse_iso_datetime, resolve_now, write_json_atomic
from .metrics import compute_metrics
from .schema import load_schema, validate_instance
from .validate import validate_project

MINOR_1X_RE = re.compile(r"^1\.[0-9]+$")


def _compute_kr_progress_pct(kr: Dict[str, Any]) -> Optional[float]:
    b, m, a = kr.get("baseline"), kr.get("meta"), kr.get("atual")
    if b is None or a is None or m is None or b == m:
        return None
    raw = ((float(a) - float(b)) / (float(m) - float(b))) * 100.0
    return round(max(0.0, min(200.0, raw)), 1)


def _md_escape(text: str) -> str:
    return text.replace("|", "\\|").replace("\n", " ")


def export_snapshot(
    root: Path,
    commit: bool = False,
    seed: Optional[int] = None,
    agora: Optional[str] = None,
) -> Tuple[bool, Dict[str, Any], List[Issue], List[Issue]]:
    try:
        now_dt = resolve_now(agora)
    except ValueError as exc:
        raise PMUsageError(f"--agora inválido: {exc}", "--agora")

    if commit:
        val_ok, _, val_errs, _ = validate_project(root, agora=agora)
        if not val_ok:
            return False, {"modo": "commit", "aplicado": False}, val_errs, []

    projeto = load_json_strict(root / "pm" / "estado" / "projeto.json")
    warns: List[Issue] = []

    # P1-2: roda forecast ANTES de compute_metrics para manter cockpit.prontidao_marco e forecast_resumo coerentes
    forecast_resumo: Optional[Dict[str, Any]] = None
    p85_override: Optional[float] = None
    if seed is not None:
        ok_fc, fc_data, _, fc_warns = run_forecast(root, mode="throughput", seed=seed, agora=agora)
        warns.extend(fc_warns)
        if ok_fc and "p50_semanas" in fc_data and "p85_semanas" in fc_data and "p95_semanas" in fc_data:
            p85_override = float(fc_data["p85_semanas"])
            forecast_resumo = {
                "metodo": fc_data["metodo"],
                "p50_semanas": fc_data["p50_semanas"],
                "p85_semanas": fc_data["p85_semanas"],
                "p95_semanas": fc_data["p95_semanas"],
                "seed": seed,
            }

    _, mdata, _, m_warns = compute_metrics(root, agora=agora, forecast_p85_override=p85_override)
    warns.extend(m_warns)

    okrs_resumo: List[Dict[str, Any]] = []
    for fname in ("okrs.json", "okrs.externos.json"):
        op = root / "pm" / "estado" / fname
        if op.is_file():
            okrs = load_json_strict(op)
            for obj in okrs.get("objetivos", []):
                for kr in obj.get("key_results", []):
                    okrs_resumo.append(
                        {
                            "kr_id": kr["id"],
                            "progresso_pct": _compute_kr_progress_pct(kr),
                            "status": kr["status"],
                        }
                    )
            break

    blockers_ativos: List[Dict[str, Any]] = []
    rdir = root / "pm" / "estado" / "raid"
    if rdir.is_dir():
        for p in sorted(rdir.glob("*.json")):
            r = load_json_strict(p)
            if r["status"] in ("aberto", "escalado") and r.get("bloqueador"):
                blockers_ativos.append(
                    {
                        "id": r["id"],
                        "titulo": r["titulo"],
                        "dono": r.get("dono"),
                        "tem_plano": bool((r.get("plano_mitigacao") or "").strip()),
                    }
                )

    # Identifica pessoas alocadas em itens abertos (critico=True se atribuído a item aberto ou bloqueado)
    active_owners = set()
    bdir = root / "pm" / "estado" / "backlog"
    if bdir.is_dir():
        for p in sorted(bdir.glob("*.json")):
            it = load_json_strict(p)
            if it["status"] not in ("concluido", "descartado") and it.get("responsavel"):
                active_owners.add(it["responsavel"])

    alocacoes = [
        {
            "pessoa_id": m["id"],
            "pessoa_ref": m.get("pessoa_ref"),
            "nome": m["nome"],
            "papel": m["papel"],
            "critico": (m["id"] in active_owners) or (m["nome"] in active_owners),
        }
        for m in projeto.get("time", [])
    ]

    snapshot = {
        "schema_version": "1.0",
        "projeto_id": projeto["id"],
        "projeto_nome": projeto["nome"],
        "trilha": projeto["trilha"],
        "gerado_em": now_dt.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "cadencia_dias": int(projeto["cadencia"]["duracao_dias"]),
        "saude_geral": mdata["saude_geral"],
        "cockpit": mdata["cockpit"],
        "okrs_resumo": okrs_resumo,
        "forecast_resumo": forecast_resumo,
        "blockers_ativos": blockers_ativos,
        "alocacoes_pessoas": alocacoes,
    }

    errs = validate_instance(snapshot, load_schema("snapshot"))
    if errs:
        return False, {"snapshot": snapshot}, errs, warns

    dest = root / "pm" / "publicado" / "snapshot.json"
    if commit:
        write_json_atomic(dest, snapshot)

    return (
        True,
        {
            "modo": "commit" if commit else "dry_run",
            "aplicado": commit,
            "destino": str(dest.relative_to(root)),
            "snapshot": snapshot,
        },
        [],
        warns,
    )


def export_markdown(root: Path, agora: Optional[str] = None) -> Tuple[bool, Dict[str, Any], List[Issue], List[Issue]]:
    projeto = load_json_strict(root / "pm" / "estado" / "projeto.json")
    _, mdata, _, warns = compute_metrics(root, agora=agora)

    lines = [
        f"# Visão Geral — {projeto['nome']}",
        "",
        f"- **Modo:** `{projeto['modo']}` | **Trilha:** `{projeto['trilha']}` | **Saúde Geral:** `{mdata['saude_geral'].upper()}`",
        "",
        "## Cockpit AIOps (5 dimensões)",
        "",
        "| Dimensão | Status |",
        "| --- | --- |",
    ]
    emoji = {"verde": "🟢 VERDE", "amarelo": "🟡 AMARELO", "vermelho": "🔴 VERMELHO", "sem_dado": "⚪ SEM DADO"}
    for dim, st in sorted(mdata["cockpit"].items()):
        lines.append(f"| {dim} | {emoji.get(st, st)} |")

    lines.extend(["", "## Backlog", "", "| ID | Tipo | Status | Título | Responsável |", "| --- | --- | --- | --- | --- |"])
    bdir = root / "pm" / "estado" / "backlog"
    if bdir.is_dir():
        for p in sorted(bdir.glob("*.json")):
            it = load_json_strict(p)
            lines.append(
                f"| {it['id']} | {it['tipo']} | {it['status']} | {_md_escape(it['titulo'])} | {_md_escape(str(it.get('responsavel') or '—'))} |"
            )

    md = "\n".join(lines) + "\n"
    return True, {"markdown": md}, [], warns


def import_okrs(
    root: Path,
    source_path: Path,
    commit: bool = False,
) -> Tuple[bool, Dict[str, Any], List[Issue], List[Issue]]:
    if not source_path.is_file():
        raise PMUsageError(f"Arquivo de OKRs de origem não encontrado: '{source_path}'", str(source_path))

    local_okrs = root / "pm" / "estado" / "okrs.json"
    if local_okrs.is_file():
        return (
            False,
            {},
            [Issue(E_DUP, "okrs.json local já existe; remova-o antes de importar okrs.externos.json", "pm/estado/okrs.json")],
            [],
        )

    src = load_json_strict(source_path)
    if not isinstance(src, dict) or not MINOR_1X_RE.match(str(src.get("schema_version", ""))):
        return False, {}, [Issue(E_VERSION, f"schema_version incompatível em '{source_path}'", str(source_path))], []

    imported = copy.deepcopy(src)
    imported["origem"] = "externo"
    imported["importado_de"] = source_path.name
    errs = validate_instance(imported, load_schema("okrs-externos"))
    if errs:
        return False, {}, errs, []

    # Validação semântica já no dry-run (datas do ciclo e unicidade de IDs)
    sem_errs: List[Issue] = []
    dt_ini = parse_iso_date(imported["inicio"])
    dt_fim = parse_iso_date(imported["fim"])
    if dt_ini > dt_fim:
        sem_errs.append(Issue(E_DATE_ORDER, f"Data inicio ({imported['inicio']}) posterior a fim ({imported['fim']})", "/inicio"))
    seen_obj = set()
    seen_kr = set()
    for oi, obj in enumerate(imported.get("objetivos", [])):
        oid = obj["id"]
        if oid in seen_obj:
            sem_errs.append(Issue(E_DUP, f"Objetivo duplicado: '{oid}'", f"/objetivos/{oi}/id"))
        seen_obj.add(oid)
        for ki, kr in enumerate(obj.get("key_results", [])):
            kid = kr["id"]
            if kid in seen_kr:
                sem_errs.append(Issue(E_DUP, f"Key Result duplicado: '{kid}'", f"/objetivos/{oi}/key_results/{ki}/id"))
            seen_kr.add(kid)
    if sem_errs:
        return False, {}, sem_errs, []

    dest = root / "pm" / "estado" / "okrs.externos.json"
    if commit:
        write_json_atomic(dest, imported)

    return (
        True,
        {
            "modo": "commit" if commit else "dry_run",
            "aplicado": commit,
            "destino": str(dest.relative_to(root)),
            "objetivos": len(imported["objetivos"]),
        },
        [],
        [],
    )


def aggregate_portfolio(
    root: Path,
    agora: Optional[str] = None,
) -> Tuple[bool, Dict[str, Any], List[Issue], List[Issue]]:
    """Agrega exclusivamente pm/publicado/snapshot.json de todos os projetos declarados no portfólio."""
    try:
        now_dt = resolve_now(agora)
    except ValueError as exc:
        raise PMUsageError(f"--agora inválido: {exc}", "--agora")

    projeto = load_json_strict(root / "pm" / "estado" / "projeto.json")
    regras = load_json_strict(root / "pm" / "regras.json")
    pf_cfg = regras["portfolio"]
    verde_min = float(pf_cfg["verde_min_proporcional"])
    amarelo_min = float(pf_cfg["amarelo_min_proporcional"])
    max_pautas = int(pf_cfg["max_pautas_reuniao"])
    snap_schema = load_schema("snapshot")

    progresso_ciclo: Optional[float] = None
    okrs_path = root / "pm" / "estado" / "okrs.json"
    if okrs_path.is_file():
        okrs = load_json_strict(okrs_path)
        dt_i = parse_iso_date(okrs["inicio"])
        dt_f = parse_iso_date(okrs["fim"])
        total_s = max(1.0, (dt_f - dt_i).total_seconds())
        elapsed = max(0.0, min(total_s, (now_dt - dt_i).total_seconds()))
        progresso_ciclo = elapsed / total_s

    scorecard: List[Dict[str, Any]] = []
    errors: List[Issue] = []
    pessoa_projetos: Dict[str, List[str]] = {}
    pessoa_nomes: Dict[str, str] = {}

    for entry in projeto.get("projetos", []):
        pid = entry["id"]
        pnome = entry["nome"]
        proj_path = Path(entry["path"])
        if not proj_path.is_absolute():
            proj_path = (root / proj_path).resolve()
        snap_path = proj_path / "pm" / "publicado" / "snapshot.json"

        if not snap_path.is_file():
            scorecard.append(
                {
                    "projeto_id": pid,
                    "projeto_nome": pnome,
                    "status": "sem_dado",
                    "motivo": "Snapshot pm/publicado/snapshot.json ausente",
                    "pauta_obrigatoria": True,
                }
            )
            errors.append(Issue(E_STALE_SNAPSHOT, f"Snapshot ausente para projeto '{pid}'", str(snap_path)))
            continue

        snap = load_json_strict(snap_path)
        ver = str(snap.get("schema_version", ""))
        if not MINOR_1X_RE.match(ver):
            errors.append(Issue(E_VERSION, f"Snapshot de '{pid}' com schema_version incompatível: {ver!r}", str(snap_path)))
            scorecard.append(
                {
                    "projeto_id": pid,
                    "projeto_nome": pnome,
                    "status": "incompativel",
                    "motivo": f"schema_version '{ver}' incompatível com 1.x",
                    "pauta_obrigatoria": True,
                }
            )
            continue

        sch_errs = validate_instance(snap, snap_schema, path=str(snap_path))
        if sch_errs:
            errors.extend(sch_errs)
            scorecard.append(
                {
                    "projeto_id": pid,
                    "projeto_nome": pnome,
                    "status": "incompativel",
                    "motivo": "Snapshot inválido contra snapshot.schema.json",
                    "pauta_obrigatoria": True,
                }
            )
            continue

        gen_dt = parse_iso_datetime(snap["gerado_em"])
        if gen_dt > now_dt:
            errors.append(Issue(E_DATE_ORDER, f"gerado_em de '{pid}' está no futuro em relação a --agora", str(snap_path)))
            scorecard.append(
                {
                    "projeto_id": pid,
                    "projeto_nome": pnome,
                    "status": "incompativel",
                    "motivo": "gerado_em no futuro em relação à data de referência",
                    "pauta_obrigatoria": True,
                }
            )
            continue

        age_days = (now_dt - gen_dt).total_seconds() / 86400.0
        max_age = min(int(snap["cadencia_dias"]), int(pf_cfg["max_idade_snapshot_dias"]))
        if age_days > max_age:
            errors.append(
                Issue(E_STALE_SNAPSHOT, f"Snapshot de '{pid}' desatualizado ({round(age_days, 1)}d > {max_age}d)", str(snap_path))
            )
            scorecard.append(
                {
                    "projeto_id": pid,
                    "projeto_nome": pnome,
                    "status": "sem_dado",
                    "motivo": f"Snapshot velho ({round(age_days, 1)} dias > limite {max_age} dias)",
                    "pauta_obrigatoria": True,
                }
            )
            continue

        blockers = snap.get("blockers_ativos", [])
        blocker_sem_dono = any(not b.get("dono") for b in blockers)
        blocker_com_dono = any(bool(b.get("dono")) for b in blockers)
        krs = snap.get("okrs_resumo", [])

        status_pf = "verde"
        motivo = "KRs dentro da meta proporcional e sem blockers sem dono"
        if blocker_sem_dono:
            status_pf = "vermelho"
            motivo = "Blocker ativo sem dono definido"
        elif progresso_ciclo is not None:
            expected_verde = progresso_ciclo * 100.0 * verde_min
            expected_amarelo = progresso_ciclo * 100.0 * amarelo_min
            if any(kr.get("progresso_pct") is not None and float(kr["progresso_pct"]) < expected_amarelo for kr in krs):
                status_pf = "vermelho"
                motivo = f"KR abaixo de {round(expected_amarelo, 1)}% ({int(amarelo_min * 100)}% proporcional ao ciclo)"
            elif blocker_com_dono or any(
                kr.get("progresso_pct") is not None and float(kr["progresso_pct"]) < expected_verde for kr in krs
            ):
                status_pf = "amarelo"
                motivo = f"Blocker com dono/plano ou KR entre {int(amarelo_min * 100)}% e {int(verde_min * 100)}% do proporcional"
        else:
            if any(
                kr.get("status") == "em_risco"
                or (kr.get("progresso_pct") is not None and float(kr["progresso_pct"]) < amarelo_min * 100.0)
                for kr in krs
            ):
                status_pf = "vermelho"
                motivo = f"KR em_risco ou abaixo de {int(amarelo_min * 100)}% (sem okrs.json no portfólio)"
            elif blocker_com_dono or any(
                kr.get("progresso_pct") is not None and float(kr["progresso_pct"]) < verde_min * 100.0 for kr in krs
            ):
                status_pf = "amarelo"
                motivo = f"Blocker com dono/plano ou KR abaixo de {int(verde_min * 100)}% (sem okrs.json no portfólio)"

        scorecard.append(
            {
                "projeto_id": pid,
                "projeto_nome": pnome,
                "status": status_pf,
                "motivo": motivo,
                "pauta_obrigatoria": status_pf in ("vermelho", "sem_dado", "incompativel"),
            }
        )

        for aloc in snap.get("alocacoes_pessoas", []):
            key = aloc.get("pessoa_ref") or f"local:{pid}:{aloc['pessoa_id']}"
            pessoa_projetos.setdefault(key, []).append(pid)
            pessoa_nomes[key] = aloc["nome"]

    riscos_transversais_spof = [
        {"pessoa_ref": ref, "nome": pessoa_nomes[ref], "projetos": sorted(set(projs))}
        for ref, projs in sorted(pessoa_projetos.items())
        if len(set(projs)) >= 2
    ]

    sev_rank = {"incompativel": 0, "vermelho": 1, "sem_dado": 2, "amarelo": 3, "verde": 4}
    pautas_urgentes = sorted(
        [
            {"projeto_id": s["projeto_id"], "status": s["status"], "motivo": s["motivo"]}
            for s in scorecard
            if s["pauta_obrigatoria"]
        ],
        key=lambda p: (sev_rank.get(p["status"], 9), p["projeto_id"]),
    )[:max_pautas]

    silencio_ok = len(pautas_urgentes) == 0 and len(errors) == 0
    return (
        len(errors) == 0,
        {
            "progresso_ciclo_pct": round(progresso_ciclo * 100.0, 1) if progresso_ciclo is not None else None,
            "scorecard": scorecard,
            "riscos_transversais_spof": riscos_transversais_spof,
            "pautas_reuniao": pautas_urgentes,
            "reuniao_dispensavel_silencio_ok": silencio_ok,
        },
        errors,
        [],
    )
