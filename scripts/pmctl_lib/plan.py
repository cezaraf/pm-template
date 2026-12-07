"""Planejamento determinístico: ordenação topológica, caminho crítico (CPM) e capacidade por ciclo."""
from __future__ import annotations

from collections import deque
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from .calc import item_base_days
from .errors import E_CYCLE, E_OVERLOAD, Issue
from .io_utils import load_json_strict


def run_plan(root: Path, agora: Optional[str] = None) -> Tuple[bool, Dict[str, Any], List[Issue], List[Issue]]:
    projeto = load_json_strict(root / "pm" / "estado" / "projeto.json")
    regras = load_json_strict(root / "pm" / "regras.json")

    backlog: Dict[str, Dict[str, Any]] = {}
    bdir = root / "pm" / "estado" / "backlog"
    if bdir.is_dir():
        for p in sorted(bdir.glob("*.json")):
            doc = load_json_strict(p)
            backlog[doc["id"]] = doc

    # Itens planejáveis: não-épicos e não-descartados/concluídos
    open_items: Dict[str, Dict[str, Any]] = {
        iid: it
        for iid, it in backlog.items()
        if it["tipo"] != "epico" and it["status"] not in ("concluido", "descartado")
    }

    # Ordenação topológica (Kahn) com detecção de ciclo
    in_degree: Dict[str, int] = {iid: 0 for iid in open_items}
    children: Dict[str, List[str]] = {iid: [] for iid in open_items}
    for iid, it in open_items.items():
        for dep in it.get("dependencias", []):
            if dep in open_items:
                in_degree[iid] += 1
                children[dep].append(iid)

    queue = deque(sorted(iid for iid, deg in in_degree.items() if deg == 0))
    topo: List[str] = []
    while queue:
        u = queue.popleft()
        topo.append(u)
        for v in sorted(children[u]):
            in_degree[v] -= 1
            if in_degree[v] == 0:
                queue.append(v)

    if len(topo) != len(open_items):
        ciclicos = sorted(set(open_items.keys()) - set(topo))
        return (
            False,
            {"itens_em_ciclo": ciclicos},
            [Issue(E_CYCLE, f"Dependência circular impede planejamento: {', '.join(ciclicos)}", "pm/estado/backlog")],
            [],
        )

    dias_sem = float(regras["dias_uteis_por_semana"])
    duracao: Dict[str, float] = {}
    earliest_start: Dict[str, float] = {}
    earliest_finish: Dict[str, float] = {}

    for iid in topo:
        it = open_items[iid]
        d = item_base_days(it, regras)
        dur = d if d is not None else 0.0
        duracao[iid] = dur
        min_start_dias = float(it.get("inicio_minimo_semana") or 0.0) * dias_sem
        dep_finish = [earliest_finish[dep] for dep in it.get("dependencias", []) if dep in open_items]
        es = max([min_start_dias] + dep_finish)
        earliest_start[iid] = es
        earliest_finish[iid] = es + dur

    project_duration = max(earliest_finish.values()) if earliest_finish else 0.0

    # Backward pass (CPM)
    latest_finish: Dict[str, float] = {}
    latest_start: Dict[str, float] = {}
    for iid in reversed(topo):
        if children[iid]:
            lf = min(latest_start[c] for c in children[iid])
        else:
            lf = project_duration
        latest_finish[iid] = lf
        latest_start[iid] = lf - duracao[iid]

    caminho_critico = [
        iid for iid in topo if abs(latest_start[iid] - earliest_start[iid]) < 1e-6 and duracao[iid] > 0
    ]

    # Capacidade e sobrecarga por ciclo e pessoa
    fator = float(regras["capacidade_fator_inicial"])
    horas_dia = float(regras.get("horas_por_dia_util", 6.0))
    cap_por_pessoa: Dict[str, float] = {}
    cap_total_ciclo = 0.0
    for member in projeto.get("time", []):
        cap_eff = float(member["capacidade_nominal_horas_ciclo"]) * fator
        cap_por_pessoa[member["id"]] = round(cap_eff, 2)
        cap_total_ciclo += cap_eff

    alocacao_por_ciclo: Dict[str, Dict[str, Any]] = {}
    errors: List[Issue] = []
    for iid, it in sorted(open_items.items()):
        ciclo = it.get("ciclo")
        if not ciclo:
            continue
        horas_item = duracao[iid] * horas_dia
        c_entry = alocacao_por_ciclo.setdefault(
            ciclo,
            {"horas_alocadas": 0.0, "capacidade_disponivel_horas": round(cap_total_ciclo, 2), "por_pessoa": {}, "itens": []},
        )
        c_entry["horas_alocadas"] = round(c_entry["horas_alocadas"] + horas_item, 2)
        c_entry["itens"].append(iid)
        resp = it.get("responsavel") or "sem_responsavel"
        c_entry["por_pessoa"][resp] = round(c_entry["por_pessoa"].get(resp, 0.0) + horas_item, 2)

    for ciclo, c_entry in sorted(alocacao_por_ciclo.items()):
        if cap_total_ciclo > 0 and c_entry["horas_alocadas"] > cap_total_ciclo + 1e-6:
            errors.append(
                Issue(
                    E_OVERLOAD,
                    f"Ciclo '{ciclo}' excede capacidade efetiva do time: {c_entry['horas_alocadas']}h > {round(cap_total_ciclo, 2)}h",
                    f"pm/plan/{ciclo}",
                )
            )
        for resp, hrs in sorted(c_entry["por_pessoa"].items()):
            if resp in cap_por_pessoa and hrs > cap_por_pessoa[resp] + 1e-6:
                errors.append(
                    Issue(
                        E_OVERLOAD,
                        f"Sobrecarga de '{resp}' no ciclo '{ciclo}': {hrs}h > {cap_por_pessoa[resp]}h disponíveis",
                        f"pm/plan/{ciclo}/{resp}",
                    )
                )

    cronograma_dag = [
        {
            "id": iid,
            "titulo": open_items[iid]["titulo"],
            "duracao_dias": round(duracao[iid], 2),
            "es_dias": round(earliest_start[iid], 2),
            "ef_dias": round(earliest_finish[iid], 2),
            "ls_dias": round(latest_start[iid], 2),
            "lf_dias": round(latest_finish[iid], 2),
            "folga_dias": round(latest_start[iid] - earliest_start[iid], 2),
            "critico": iid in caminho_critico,
        }
        for iid in topo
    ]

    data = {
        "ordem_topologica": topo,
        "caminho_critico": caminho_critico,
        "duracao_total_dias": round(project_duration, 2),
        "duracao_total_semanas": round(project_duration / dias_sem, 2),
        "capacidade_fator": fator,
        "capacidade_time_horas_ciclo": round(cap_total_ciclo, 2),
        "capacidade_por_pessoa_horas": cap_por_pessoa,
        "alocacao_por_ciclo": alocacao_por_ciclo,
        "cronograma_dag": cronograma_dag,
    }
    return len(errors) == 0, data, errors, []
