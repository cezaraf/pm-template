"""Previsão probabilística via Monte Carlo determinístico (--seed, Beta-PERT com capacidade/CRN e Throughput empírico)."""
from __future__ import annotations

import csv
import math
import random
from datetime import timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from .errors import E_CYCLE, W_FALLBACK_PERT, W_ITEM_SEM_ESTIMATIVA, Issue, PMUsageError
from .io_utils import load_json_strict, resolve_now


def sample_beta_pert(rng: random.Random, o: float, m: float, p: float, lam: float = 4.0) -> float:
    """Distribuição Beta-PERT (média=(O+4M+P)/6). Trata O==M==P sem divisão por zero."""
    if p <= o or math.isclose(o, p, rel_tol=1e-12, abs_tol=1e-12):
        return m
    alpha = 1.0 + lam * (m - o) / (p - o)
    beta = 1.0 + lam * (p - m) / (p - o)
    u = rng.betavariate(alpha, beta)
    return o + u * (p - o)


def _percentile(sorted_vals: List[float], pct: int) -> float:
    if not sorted_vals:
        return 0.0
    # Nearest-rank: ceil(p*n/100) - 1
    idx = max(0, min(len(sorted_vals) - 1, int(math.ceil(pct * len(sorted_vals) / 100.0)) - 1))
    return sorted_vals[idx]


def _toposort(open_items: Dict[str, Dict[str, Any]]) -> Optional[List[str]]:
    in_deg = {iid: 0 for iid in open_items}
    children: Dict[str, List[str]] = {iid: [] for iid in open_items}
    for iid, it in open_items.items():
        for dep in it.get("dependencias", []):
            if dep in open_items:
                in_deg[iid] += 1
                children[dep].append(iid)
    ready = sorted(iid for iid, d in in_deg.items() if d == 0)
    order: List[str] = []
    while ready:
        u = ready.pop(0)
        order.append(u)
        for v in sorted(children[u]):
            in_deg[v] -= 1
            if in_deg[v] == 0:
                ready.append(v)
                ready.sort()
    return order if len(order) == len(open_items) else None


def _effective_people(projeto: Dict[str, Any], regras: Dict[str, Any]) -> float:
    """Calcula pessoas efetivas em paralelo considerando capacidade_fator_inicial e capacidade nominal."""
    time_list = projeto.get("time", [])
    if not time_list:
        return 1.0
    fator = float(regras["capacidade_fator_inicial"])
    horas_dia = float(regras.get("horas_por_dia_util", 6.0))
    dias_sem = float(regras["dias_uteis_por_semana"])
    semanas_ciclo = max(1.0 / 7.0, float(projeto["cadencia"]["duracao_dias"]) / 7.0)
    horas_sem_ref = horas_dia * dias_sem

    total_nom_sem = sum(float(m["capacidade_nominal_horas_ciclo"]) / semanas_ciclo for m in time_list)
    eff = (total_nom_sem * fator) / horas_sem_ref
    # Nunca excede o número físico de pessoas nem cai abaixo de 0.1
    return max(0.1, min(float(len(time_list)), eff))


def _run_beta_pert_mc(
    open_items: Dict[str, Dict[str, Any]],
    projeto: Dict[str, Any],
    regras: Dict[str, Any],
    seed: int,
    iteracoes: int,
) -> Tuple[bool, List[float], List[Issue], List[Issue]]:
    topo = _toposort(open_items)
    if topo is None:
        return False, [], [Issue(E_CYCLE, "Dependência circular impede simulação Beta-PERT", "pm/estado/backlog")], []

    dias_sem = float(regras["dias_uteis_por_semana"])
    pessoas_efetivas = _effective_people(projeto, regras)
    rngs: Dict[str, random.Random] = {iid: random.Random(f"{seed}:{iid}") for iid in topo}

    omp_semanas: Dict[str, Tuple[float, float, float]] = {}
    min_start: Dict[str, float] = {}
    deps_map: Dict[str, List[str]] = {}
    resp_map: Dict[str, Optional[str]] = {}
    sem_estimativa: List[str] = []

    for iid in topo:
        it = open_items[iid]
        est = it.get("estimativa")
        if isinstance(est, dict):
            div = 1.0 if est["unidade"] == "semanas" else dias_sem
            omp_semanas[iid] = (float(est["o"]) / div, float(est["m"]) / div, float(est["p"]) / div)
        else:
            tshirt = it.get("tamanho_inicial")
            base_d = float(regras["priorizacao"]["tshirt_para_dias"].get(tshirt, 0.0)) if tshirt else 0.0
            if base_d <= 0.0:
                sem_estimativa.append(iid)
            w = base_d / dias_sem
            omp_semanas[iid] = (w, w, w)
        min_start[iid] = float(it.get("inicio_minimo_semana") or 0.0)
        deps_map[iid] = [d for d in it.get("dependencias", []) if d in open_items]
        resp_map[iid] = it.get("responsavel")

    warnings: List[Issue] = []
    if sem_estimativa:
        warnings.append(
            Issue(
                W_ITEM_SEM_ESTIMATIVA,
                f"{len(sem_estimativa)} item(ns) aberto(s) sem estimativa/tamanho entraram com duração 0: {', '.join(sem_estimativa)}",
                "pm/estado/backlog",
            )
        )

    totals: List[float] = []
    for _ in range(iteracoes):
        finish: Dict[str, float] = {}
        person_free: Dict[str, float] = {}
        total_work = 0.0
        for iid in topo:
            o, m, p = omp_semanas[iid]
            dur = sample_beta_pert(rngs[iid], o, m, p)
            total_work += dur
            start = min_start[iid]
            for d in deps_map[iid]:
                if finish[d] > start:
                    start = finish[d]
            resp = resp_map[iid]
            if resp and resp in person_free and person_free[resp] > start:
                start = person_free[resp]
            end = start + dur
            finish[iid] = end
            if resp:
                person_free[resp] = end
        dag_span = max(finish.values()) if finish else 0.0
        cap_span = total_work / pessoas_efetivas if total_work > 0 else 0.0
        totals.append(max(dag_span, cap_span))

    totals.sort()
    return True, totals, [], warnings


def _load_throughput_samples(root: Path) -> Tuple[List[int], float]:
    projeto = load_json_strict(root / "pm" / "estado" / "projeto.json")
    semanas_por_ciclo = float(projeto["cadencia"]["duracao_dias"]) / 7.0
    ciclos_path = root / "pm" / "metricas" / "ciclos.csv"
    samples: List[int] = []
    if ciclos_path.is_file():
        with ciclos_path.open("r", encoding="utf-8-sig", newline="") as handle:
            for row in csv.DictReader(handle):
                try:
                    samples.append(int(row["entregue"]))
                except (KeyError, ValueError):
                    continue
    return samples, semanas_por_ciclo


def _run_throughput_mc(
    samples: List[int],
    semanas_por_ciclo: float,
    itens_restantes: int,
    seed: int,
    iteracoes: int,
) -> List[float]:
    rng = random.Random(f"{seed}:throughput")
    if itens_restantes <= 0:
        return [0.0] * iteracoes
    if not any(s > 0 for s in samples):
        return [float("inf")] * iteracoes

    totals: List[float] = []
    max_ciclos = max(1000, itens_restantes * 20)
    for _ in range(iteracoes):
        done = 0
        ciclos = 0
        while done < itens_restantes and ciclos < max_ciclos:
            done += rng.choice(samples)
            ciclos += 1
        totals.append(ciclos * semanas_por_ciclo)
    totals.sort()
    return totals


def run_forecast(
    root: Path,
    mode: str,
    seed: int,
    agora: Optional[str] = None,
    itens_override: Optional[int] = None,
) -> Tuple[bool, Dict[str, Any], List[Issue], List[Issue]]:
    if mode not in ("throughput", "beta_pert"):
        raise PMUsageError(f"--mode inválido: '{mode}' (use 'throughput' ou 'beta_pert')", "--mode")
    try:
        now_dt = resolve_now(agora)
    except ValueError as exc:
        raise PMUsageError(f"--agora inválido: {exc}", "--agora")

    projeto = load_json_strict(root / "pm" / "estado" / "projeto.json")
    regras = load_json_strict(root / "pm" / "regras.json")
    fc_cfg = regras["forecast"]
    iteracoes = int(fc_cfg["iteracoes_mc"])
    percentis = list(fc_cfg["percentis"])
    tipos_tp = set(fc_cfg["tipos_throughput"])
    min_amostras = int(fc_cfg["minimo_amostras_throughput"])

    backlog: Dict[str, Dict[str, Any]] = {}
    bdir = root / "pm" / "estado" / "backlog"
    if bdir.is_dir():
        for p in sorted(bdir.glob("*.json")):
            doc = load_json_strict(p)
            backlog[doc["id"]] = doc

    open_items = {
        iid: it
        for iid, it in backlog.items()
        if it["tipo"] != "epico" and it["status"] not in ("concluido", "descartado")
    }

    warnings: List[Issue] = []
    metodo_efetivo = mode

    if mode == "throughput":
        samples, sem_por_ciclo = _load_throughput_samples(root)
        if len(samples) < min_amostras or not any(s > 0 for s in samples):
            warnings.append(
                Issue(
                    W_FALLBACK_PERT,
                    f"Amostras de throughput insuficientes ({len(samples)} < {min_amostras}); usando Beta-PERT como fallback",
                    "pm/metricas/ciclos.csv",
                )
            )
            metodo_efetivo = "beta_pert"
        else:
            elegiveis = sum(1 for it in open_items.values() if it["tipo"] in tipos_tp)
            alvo_itens = itens_override if itens_override is not None else elegiveis
            totals = _run_throughput_mc(samples, sem_por_ciclo, alvo_itens, seed, iteracoes)

    if metodo_efetivo == "beta_pert":
        ok, totals, errs, bp_warns = _run_beta_pert_mc(open_items, projeto, regras, seed, iteracoes)
        warnings.extend(bp_warns)
        if not ok:
            return False, {}, errs, warnings

    media = sum(totals) / len(totals) if totals else 0.0
    p_vals: Dict[str, float] = {}
    datas: Dict[str, str] = {}
    for pct in percentis:
        val = round(_percentile(totals, pct), 2)
        p_vals[f"p{pct}_semanas"] = val
        datas[f"data_p{pct}"] = (now_dt + timedelta(days=val * 7.0)).strftime("%Y-%m-%d")

    data: Dict[str, Any] = {
        "metodo_solicitado": mode,
        "metodo": metodo_efetivo,
        "seed": seed,
        "iteracoes": iteracoes,
        "pessoas_efetivas": round(_effective_people(projeto, regras), 2),
        "itens_abertos": len(open_items),
        "media_semanas": round(media, 2),
        **p_vals,
        **datas,
    }
    return True, data, [], warnings
