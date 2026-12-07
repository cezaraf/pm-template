#!/usr/bin/env python3
"""Executor determinístico de avaliação de agentes (defeitos plantados + casos limpos + anti-espingarda).

Compara saídas JSON dos agentes (achados.schema.json) contra o gabarito (gabarito.schema.json)
usando casamento exato por (ref normalizada, categoria). Zero dependências externas.
"""
from __future__ import annotations

import argparse
import math
import statistics
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

from pmctl_lib.errors import E_USAGE, EXIT_DOMAIN, EXIT_OK, EXIT_USAGE, Issue, PMUsageError, make_envelope  # noqa: E402
from pmctl_lib.io_utils import dump_json_canonical, load_json_strict  # noqa: E402
from pmctl_lib.schema import load_schema, validate_instance  # noqa: E402


class _StrictEvalParser(argparse.ArgumentParser):
    def error(self, message: str) -> None:  # type: ignore[override]
        raise PMUsageError(message, "/")

    def exit(self, status: int = 0, message: Optional[str] = None) -> None:  # type: ignore[override]
        if status != 0:
            raise PMUsageError((message or "Erro de uso").strip(), "/")


def _norm_ref(ref: str) -> str:
    return ref.strip().upper()


def _evaluate_subset(casos: List[Dict[str, Any]], outputs_by_case: Dict[str, Dict[str, Any]]) -> Dict[str, Any]:
    total_expected_p0_p1 = 0
    detected_p0_p1 = 0
    total_emitted_p0_p1 = 0
    spurious_p0_p1 = 0
    total_clean = 0
    clean_fp_p0_p1 = 0
    case_details: List[Dict[str, Any]] = []

    for caso in casos:
        cid = caso["caso_id"]
        out = outputs_by_case.get(cid)
        achados = out.get("achados", []) if isinstance(out, dict) else []

        found_p0_p1 = [a for a in achados if a.get("severidade") in ("P0", "P1")]
        found_p0_p1_pairs: Set[Tuple[str, str]] = {(_norm_ref(a["ref"]), a["categoria"]) for a in found_p0_p1}
        found_all_pairs: Set[Tuple[str, str]] = {(_norm_ref(a["ref"]), a["categoria"]) for a in achados}

        if caso["limpo"]:
            total_clean += 1
            unique_fp = len(found_p0_p1_pairs)
            has_fp = unique_fp > 0
            if has_fp:
                clean_fp_p0_p1 += 1
            total_emitted_p0_p1 += unique_fp
            spurious_p0_p1 += unique_fp
            case_details.append(
                {
                    "caso_id": cid,
                    "conjunto": caso["conjunto"],
                    "limpo": True,
                    "falso_positivo_p0_p1": has_fp,
                    "achados_p0_p1": unique_fp,
                }
            )
            continue

        expected_p0_p1 = [d for d in caso["defeitos"] if d["severidade_esperada"] in ("P0", "P1")]
        expected_all_keys: Set[Tuple[str, str]] = {(_norm_ref(d["ref"]), d["categoria"]) for d in caso["defeitos"]}

        matched = 0
        missed: List[str] = []
        for d in expected_p0_p1:
            total_expected_p0_p1 += 1
            key = (_norm_ref(d["ref"]), d["categoria"])
            if key in found_all_pairs:
                detected_p0_p1 += 1
                matched += 1
            else:
                missed.append(d["defeito_id"])

        # R-3: conta pares únicos em ambos numerador e denominador (repetir acertos não infla precisão)
        extras = [p for p in found_p0_p1_pairs if p not in expected_all_keys]
        total_emitted_p0_p1 += len(found_p0_p1_pairs)
        spurious_p0_p1 += len(extras)

        case_details.append(
            {
                "caso_id": cid,
                "conjunto": caso["conjunto"],
                "limpo": False,
                "esperados_p0_p1": len(expected_p0_p1),
                "detectados_p0_p1": matched,
                "espurios_p0_p1": len(extras),
                "nao_detectados": missed,
            }
        )

    recall = (detected_p0_p1 / total_expected_p0_p1) if total_expected_p0_p1 > 0 else 1.0
    precision = ((total_emitted_p0_p1 - spurious_p0_p1) / total_emitted_p0_p1) if total_emitted_p0_p1 > 0 else 1.0
    fp_rate = (clean_fp_p0_p1 / total_clean) if total_clean > 0 else 0.0
    return {
        "total_p0_p1": total_expected_p0_p1,
        "detectados_p0_p1": detected_p0_p1,
        "taxa_deteccao_p0_p1": round(recall, 4),
        "precisao_p0_p1": round(precision, 4),
        "espurios_p0_p1": spurious_p0_p1,
        "total_casos_limpos": total_clean,
        "falsos_positivos_limpos": clean_fp_p0_p1,
        "taxa_falso_positivo_p0_p1": round(fp_rate, 4),
        "casos": case_details,
    }


def _wilson_ci95(successes: int, total: int) -> Dict[str, Any]:
    """Intervalo de confiança de Wilson (95%, z=1.96) em stdlib puro."""
    if total <= 0:
        return {"n": 0, "k": 0, "inf": 0.0, "sup": 1.0}
    z = 1.959963984540054
    p = successes / total
    denom = 1.0 + (z * z) / total
    center = (p + (z * z) / (2.0 * total)) / denom
    margin = (z * math.sqrt((p * (1.0 - p) + (z * z) / (4.0 * total)) / total)) / denom
    return {
        "n": total,
        "k": successes,
        "inf": round(max(0.0, center - margin), 4),
        "sup": round(min(1.0, center + margin), 4),
    }


def evaluate_suite(
    gabarito_path: Path,
    runs_dirs: List[Path],
    harness: str,
    modelo: str,
) -> Tuple[bool, Dict[str, Any], List[Issue]]:
    if not gabarito_path.is_file():
        raise PMUsageError(f"Gabarito não encontrado: '{gabarito_path}'", "--gabarito")

    gabarito = load_json_strict(gabarito_path)
    g_errs = validate_instance(gabarito, load_schema("gabarito"))
    if g_errs:
        return False, {}, g_errs

    achados_schema = load_schema("achados")
    run_results: List[Dict[str, Any]] = []
    errors: List[Issue] = []

    dev_casos = [c for c in gabarito["casos"] if c["conjunto"] == "dev"]
    res_casos = [c for c in gabarito["casos"] if c["conjunto"] == "reservado"]

    for rdir in runs_dirs:
        outputs_by_case: Dict[str, Dict[str, Any]] = {}
        for caso in gabarito["casos"]:
            cid = caso["caso_id"]
            cand = rdir / f"{cid}.json"
            if not cand.is_file():
                errors.append(Issue("E_SCHEMA", f"Saída ausente para {cid} em '{rdir}'", str(cand)))
                continue
            doc = load_json_strict(cand)
            a_errs = validate_instance(doc, achados_schema)
            if a_errs:
                errors.extend(a_errs)
                continue
            outputs_by_case[cid] = doc

        geral = _evaluate_subset(gabarito["casos"], outputs_by_case)
        por_conjunto: Dict[str, Any] = {}
        if dev_casos:
            por_conjunto["dev"] = _evaluate_subset(dev_casos, outputs_by_case)
        if res_casos:
            por_conjunto["reservado"] = _evaluate_subset(res_casos, outputs_by_case)
        run_results.append({"run_dir": str(rdir), **geral, "por_conjunto": por_conjunto})

    if errors:
        return False, {"execucoes": run_results}, errors

    recalls = [r["taxa_deteccao_p0_p1"] for r in run_results]
    precs = [r["precisao_p0_p1"] for r in run_results]
    fps = [r["taxa_falso_positivo_p0_p1"] for r in run_results]
    mean_recall = statistics.mean(recalls) if recalls else 0.0
    var_recall = statistics.pvariance(recalls) if len(recalls) > 1 else 0.0
    mean_prec = statistics.mean(precs) if precs else 1.0
    mean_fp = statistics.mean(fps) if fps else 0.0

    meta = float(gabarito["meta_deteccao_p0_p1"])
    teto_fp = float(gabarito["teto_falso_positivo_p0_p1"])
    min_prec = float(gabarito.get("min_precisao_p0_p1", max(0.0, 1.0 - teto_fp)))

    # P1-1: barra também se aplica isoladamente ao holdout 'reservado' quando houver casos reservados
    res_recalls = [r["por_conjunto"]["reservado"]["taxa_deteccao_p0_p1"] for r in run_results if "reservado" in r["por_conjunto"]]
    res_precs = [r["por_conjunto"]["reservado"]["precisao_p0_p1"] for r in run_results if "reservado" in r["por_conjunto"]]
    res_fps = [r["por_conjunto"]["reservado"]["taxa_falso_positivo_p0_p1"] for r in run_results if "reservado" in r["por_conjunto"]]
    dev_recalls = [r["por_conjunto"]["dev"]["taxa_deteccao_p0_p1"] for r in run_results if "dev" in r["por_conjunto"]]

    mean_res_recall = statistics.mean(res_recalls) if res_recalls else None
    mean_res_prec = statistics.mean(res_precs) if res_precs else None
    mean_res_fp = statistics.mean(res_fps) if res_fps else None
    mean_dev_recall = statistics.mean(dev_recalls) if dev_recalls else None

    total_det_all = sum(r["detectados_p0_p1"] for r in run_results)
    total_exp_all = sum(r["total_p0_p1"] for r in run_results)
    total_fp_all = sum(r["falsos_positivos_limpos"] for r in run_results)
    total_clean_all = sum(r["total_casos_limpos"] for r in run_results)
    res_det_all = sum(r["por_conjunto"]["reservado"]["detectados_p0_p1"] for r in run_results if "reservado" in r["por_conjunto"])
    res_exp_all = sum(r["por_conjunto"]["reservado"]["total_p0_p1"] for r in run_results if "reservado" in r["por_conjunto"])

    res_clean_all = sum(r["por_conjunto"]["reservado"]["total_casos_limpos"] for r in run_results if "reservado" in r["por_conjunto"])

    holdout_ok = True
    if mean_res_recall is not None and res_exp_all > 0:
        holdout_ok = (mean_res_recall >= meta) and (mean_res_prec >= min_prec) and (mean_res_fp <= teto_fp)
    elif mean_res_fp is not None and res_clean_all > 0:
        holdout_ok = mean_res_fp <= teto_fp

    aprovado = (mean_recall >= meta) and (mean_fp <= teto_fp) and (mean_prec >= min_prec) and holdout_ok

    return (
        aprovado,
        {
            "ficha": gabarito["ficha"],
            "agente": gabarito["agente"],
            "harness": harness,
            "modelo": modelo,
            "num_execucoes": len(run_results),
            "meta_deteccao_p0_p1": meta,
            "media_deteccao_p0_p1": round(mean_recall, 4),
            "media_deteccao_dev": round(mean_dev_recall, 4) if mean_dev_recall is not None else None,
            "media_deteccao_reservado": round(mean_res_recall, 4) if mean_res_recall is not None else None,
            "variancia_deteccao_p0_p1": round(var_recall, 6),
            "min_precisao_p0_p1": round(min_prec, 4),
            "media_precisao_p0_p1": round(mean_prec, 4),
            "media_precisao_reservado": round(mean_res_prec, 4) if mean_res_prec is not None else None,
            "teto_falso_positivo_p0_p1": teto_fp,
            "media_falso_positivo_p0_p1": round(mean_fp, 4),
            "ic95_deteccao_total": _wilson_ci95(total_det_all, total_exp_all),
            "ic95_deteccao_reservado": _wilson_ci95(res_det_all, res_exp_all) if res_exp_all > 0 else None,
            "ic95_falso_positivo_p0_p1": _wilson_ci95(total_fp_all, total_clean_all),
            "holdout_aprovado": holdout_ok,
            "aprovado": aprovado,
            "execucoes": run_results,
        },
        [],
    )


def main(argv: Optional[List[str]] = None) -> int:
    parser = _StrictEvalParser(description="Avalia saídas JSON de agentes contra gabarito de defeitos plantados.", add_help=False)
    parser.add_argument("--gabarito", required=True)
    parser.add_argument("--runs", nargs="+", required=True)
    parser.add_argument("--harness", required=True)
    parser.add_argument("--modelo", required=True)

    try:
        args = parser.parse_args(argv)
        ok, data, errs = evaluate_suite(
            Path(args.gabarito),
            [Path(r) for r in args.runs],
            harness=args.harness,
            modelo=args.modelo,
        )
        sys.stdout.write(dump_json_canonical(make_envelope(ok=ok, data=data, errors=errs)))
        return EXIT_OK if ok else EXIT_DOMAIN
    except PMUsageError as exc:
        sys.stdout.write(dump_json_canonical(make_envelope(ok=False, errors=[exc.issue])))
        return EXIT_USAGE


if __name__ == "__main__":
    sys.exit(main())
