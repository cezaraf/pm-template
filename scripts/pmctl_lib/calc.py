"""Cálculos determinísticos: PERT, RICE+WSJF combinados, confiança M9, render-report e text-audit."""
from __future__ import annotations

import math
import re
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from .errors import (
    E_NUMBER_UNGROUNDED,
    E_REF,
    E_SCHEMA,
    W_CALIBRACAO_WSJF,
    W_INPUT_PROPOSTO,
    Issue,
    PMUsageError,
)
from .io_utils import load_json_strict, resolve_now

CODE_FENCE_RE = re.compile(r"```.*?```", re.DOTALL)
MD_LINK_RE = re.compile(r"\[([^\]]+)\]\([^)]+\)")
PLACEHOLDER_RE = re.compile(r"\{\{\s*([a-zA-Z0-9_.-]+)\s*\}\}")
DATE_LITERAL_RE = re.compile(r"\b(?:[0-9]{4}-[0-9]{2}-[0-9]{2}|[0-9]{2}/[0-9]{2}/[0-9]{4})\b")
EXEMPT_PATTERNS = (
    re.compile(r"\b(?:EPIC|FEAT|US|TASK|BUG|DEC|AUD|M|R|A|I|D|B)-[0-9]{2,}\b"),
    re.compile(r"\b(?:LGPD|BLK|OPE|INF|PR|ACT|TOP)-[0-9]{2,}\b"),
    re.compile(r"\bO[0-9]+\.KR[0-9]+\b"),
    re.compile(r"\bO[0-9]+\b"),
    re.compile(r"\bP[0-3]\b"),
    re.compile(r"\b(?:Sprint|Ciclo|Fase|Módulo|Modulo)\s+[0-9]+\b", re.IGNORECASE),
    re.compile(r"\b20[0-9]{2}-(?:C[0-9]{2}|Q[1-4]|S[0-9]{2})\b"),
    re.compile(r"\bQ[1-4]\b"),
    re.compile(r"\b(?:Art\.?\s*[0-9]+º?|Lei\s+[0-9./-]+|TLS\s+[0-9.]+\+?)\b", re.IGNORECASE),
    re.compile(r"(?m)^\s*[0-9]+\.\s+"),
)
# P1-3: captura números colados a sufixos/unidades (24h, 10k, 3x, 5mil, R$1,5mi)
STANDALONE_NUMBER_RE = re.compile(r"(?<![A-Za-zÀ-ÿ0-9_.])[0-9]+(?:[.,][0-9]+)*(?:%|[^\W0-9_]+)?")


def round_half_up(value: float) -> int:
    return int(Decimal(str(value)).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def _load_backlog_and_regras(root: Path) -> Tuple[Dict[str, Dict[str, Any]], Dict[str, Any]]:
    regras = load_json_strict(root / "pm" / "regras.json")
    backlog: Dict[str, Dict[str, Any]] = {}
    bdir = root / "pm" / "estado" / "backlog"
    if bdir.is_dir():
        for p in sorted(bdir.glob("*.json")):
            doc = load_json_strict(p)
            backlog[doc["id"]] = doc
    return backlog, regras


def item_base_days(item: Dict[str, Any], regras: Dict[str, Any]) -> Optional[float]:
    """Tamanho único base em dias úteis. estimativa prevalece sobre tamanho_inicial."""
    dias_sem = float(regras["dias_uteis_por_semana"])
    est = item.get("estimativa")
    if isinstance(est, dict):
        pert = (float(est["o"]) + 4.0 * float(est["m"]) + float(est["p"])) / 6.0
        return pert * dias_sem if est["unidade"] == "semanas" else pert
    tshirt = item.get("tamanho_inicial")
    if tshirt and tshirt in regras["priorizacao"]["tshirt_para_dias"]:
        return float(regras["priorizacao"]["tshirt_para_dias"][tshirt])
    return None


def calc_pert(root: Path) -> Tuple[bool, Dict[str, Any], List[Issue], List[Issue]]:
    """P1-7: usa exatamente o mesmo filtro de itens abertos de plan e forecast (exclui epico, concluido, descartado)."""
    backlog, regras = _load_backlog_and_regras(root)
    dias_sem = float(regras["dias_uteis_por_semana"])
    opt_factor = float(regras["forecast"]["limite_otimismo_fator"])
    unc_pct = float(regras["forecast"]["limite_alta_incerteza_pct"])

    rows: List[Dict[str, Any]] = []
    warnings: List[Issue] = []
    total_pert_dias = 0.0
    total_var_dias = 0.0

    for item_id, item in sorted(backlog.items()):
        est = item.get("estimativa")
        if (
            not isinstance(est, dict)
            or item.get("tipo") == "epico"
            or item.get("status") in ("concluido", "descartado")
        ):
            continue
        mult = dias_sem if est["unidade"] == "semanas" else 1.0
        o = float(est["o"]) * mult
        m = float(est["m"]) * mult
        p = float(est["p"]) * mult
        pert = (o + 4.0 * m + p) / 6.0
        dp = (p - o) / 6.0
        var = dp * dp
        dp_pct = (dp / pert * 100.0) if pert > 0 else 0.0

        flags: List[str] = []
        if p < opt_factor * m:
            flags.append("VIES_OTIMISMO")
        if dp_pct > unc_pct:
            flags.append("ALTA_INCERTEZA")
        if est.get("estado") == "proposto":
            warnings.append(
                Issue(W_INPUT_PROPOSTO, f"Estimativa de '{item_id}' ainda está em estado 'proposto'", f"pm/estado/backlog/{item_id}.json#/estimativa")
            )

        total_pert_dias += pert
        total_var_dias += var
        rows.append(
            {
                "id": item_id,
                "titulo": item["titulo"],
                "o_dias": round(o, 2),
                "m_dias": round(m, 2),
                "p_dias": round(p, 2),
                "pert_dias": round(pert, 4),
                "variancia_dias2": round(var, 4),
                "desvio_padrao_dias": round(dp, 4),
                "incerteza_pct": round(dp_pct, 2),
                "estado": est["estado"],
                "flags": flags,
            }
        )

    top_incerteza = sorted(rows, key=lambda r: (-r["desvio_padrao_dias"], r["id"]))[:3]
    data = {
        "itens": rows,
        "total_pert_dias": round(total_pert_dias, 4),
        "total_pert_semanas": round(total_pert_dias / dias_sem, 4),
        "desvio_padrao_agregado_dias": round(math.sqrt(total_var_dias), 4),
        "desvio_padrao_agregado_semanas": round(math.sqrt(total_var_dias) / dias_sem, 4),
        "top_incerteza": [r["id"] for r in top_incerteza],
    }
    return True, data, [], warnings


def _assign_average_ranks(items: List[Dict[str, Any]], score_key: str) -> Dict[str, float]:
    ordered = sorted(items, key=lambda x: (-x[score_key], x["id"]))
    ranks: Dict[str, float] = {}
    i = 0
    while i < len(ordered):
        j = i
        while j + 1 < len(ordered) and math.isclose(ordered[j + 1][score_key], ordered[i][score_key], rel_tol=1e-9, abs_tol=1e-9):
            j += 1
        avg_rank = ((i + 1) + (j + 1)) / 2.0
        for k in range(i, j + 1):
            ranks[ordered[k]["id"]] = avg_rank
        i = j + 1
    return ranks


def calc_rice_wsjf(root: Path, tipo_filtro: Optional[str] = None) -> Tuple[bool, Dict[str, Any], List[Issue], List[Issue]]:
    backlog, regras = _load_backlog_and_regras(root)
    pr_cfg = regras["priorizacao"]
    dias_pm = float(pr_cfg["dias_por_pessoa_mes"])
    job_max_dias = float(pr_cfg["job_size_max_dias"])
    conf_alert = float(pr_cfg["limite_confidence_alerta"])
    div_alert = int(pr_cfg["limite_divergencia_rank"])

    warnings: List[Issue] = []
    by_type: Dict[str, List[Dict[str, Any]]] = {}
    for item_id, item in sorted(backlog.items()):
        if item.get("status") in ("concluido", "descartado"):
            continue
        if tipo_filtro and item["tipo"] != tipo_filtro:
            continue
        prio = item.get("priorizacao")
        if not isinstance(prio, dict):
            continue
        dias_base = item_base_days(item, regras)
        if dias_base is None or dias_base <= 0:
            continue
        by_type.setdefault(item["tipo"], []).append(item)

    resultados_por_nivel: Dict[str, Dict[str, Any]] = {}
    for tipo, group in sorted(by_type.items()):
        calibracoes = [it["priorizacao"]["calibrado_em"] for it in group]
        if calibracoes:
            mais_comum = max(set(calibracoes), key=calibracoes.count)
            divergentes = sum(1 for c in calibracoes if c != mais_comum)
            if divergentes / len(calibracoes) > 0.25:
                warnings.append(
                    Issue(
                        W_CALIBRACAO_WSJF,
                        f"Mais de 25% dos itens de nível '{tipo}' têm datas de calibração WSJF divergentes ({divergentes}/{len(calibracoes)})",
                        f"pm/estado/backlog/{tipo}",
                    )
                )

        computed: List[Dict[str, Any]] = []
        for item in group:
            prio = item["priorizacao"]
            dias_base = item_base_days(item, regras)
            assert dias_base is not None
            effort_pm = dias_base / dias_pm
            job_size = max(1, min(10, round_half_up((dias_base * 10.0) / job_max_dias)))
            rice = (float(prio["reach"]) * float(prio["impact"]) * (float(prio["confidence"]) / 100.0)) / effort_pm
            cod = int(prio["business_value"]) + int(prio["time_criticality"]) + int(prio["risk_reduction"])
            wsjf = cod / float(job_size)

            if prio.get("estado") == "proposto":
                warnings.append(
                    Issue(W_INPUT_PROPOSTO, f"Priorização de '{item['id']}' ainda está em estado 'proposto'", f"pm/estado/backlog/{item['id']}.json#/priorizacao")
                )

            computed.append(
                {
                    "id": item["id"],
                    "titulo": item["titulo"],
                    "tipo": tipo,
                    "dias_base": round(dias_base, 4),
                    "effort_pm": round(effort_pm, 4),
                    "job_size": job_size,
                    "rice_score": round(rice, 2),
                    "cod": cod,
                    "wsjf_score": round(wsjf, 2),
                    "confidence": prio["confidence"],
                    "estado_inputs": prio["estado"],
                    "dependencias": list(item.get("dependencias", [])),
                    "flags": [],
                }
            )

        ranks_rice = _assign_average_ranks(computed, "rice_score")
        ranks_wsjf = _assign_average_ranks(computed, "wsjf_score")

        for entry in computed:
            rr = ranks_rice[entry["id"]]
            rw = ranks_wsjf[entry["id"]]
            entry["rank_rice"] = rr
            entry["rank_wsjf"] = rw
            entry["rank_combinado"] = (rr + rw) / 2.0
            if float(entry["confidence"]) < conf_alert:
                entry["flags"].append("CONFIDENCE_BAIXA")
            if abs(rr - rw) >= div_alert:
                entry["flags"].append("DIVERGENCIA_RICE_WSJF")

        computed.sort(key=lambda e: (e["rank_combinado"], -e["cod"], e["dias_base"], e["id"]))
        pos_map = {e["id"]: idx + 1 for idx, e in enumerate(computed)}

        inversoes: List[Dict[str, Any]] = []
        for entry in computed:
            entry["posicao"] = pos_map[entry["id"]]
            for dep_id in entry["dependencias"]:
                if dep_id in pos_map and pos_map[dep_id] > entry["posicao"]:
                    entry["flags"].append(f"INVERSAO_DEPENDENCIA:{dep_id}")
                    inversoes.append(
                        {
                            "item": entry["id"],
                            "posicao_item": entry["posicao"],
                            "depende_de": dep_id,
                            "posicao_dependencia": pos_map[dep_id],
                        }
                    )

        resultados_por_nivel[tipo] = {
            "ranking": computed,
            "inversoes_dependencia": inversoes,
        }

    return True, {"por_nivel": resultados_por_nivel}, [], warnings


def calc_confidence(payload: Dict[str, Any]) -> Tuple[bool, Dict[str, Any], List[Issue], List[Issue]]:
    required_keys = (
        "entidade_conhecida",
        "campos_obrigatorios_completos",
        "acao_unica",
        "sem_referencia_ambigua",
    )
    for k in required_keys:
        if k not in payload or not isinstance(payload[k], bool):
            return False, {}, [Issue(E_SCHEMA, f"Campo booleano obrigatório ausente ou inválido: '{k}'", f"/{k}")], []

    score = sum(1 for k in required_keys if payload[k])
    if score == 4:
        nivel = "high"
        acao_sugerida = "propor_patch_pronto_para_confirmacao"
    elif score >= 2 and payload["campos_obrigatorios_completos"]:
        nivel = "medium"
        acao_sugerida = "solicitar_confirmacao_de_campos_inferidos"
    else:
        nivel = "low"
        acao_sugerida = "nao_criar_card_solicitar_detalhes"

    return (
        True,
        {
            "confidence": nivel,
            "criterios_atendidos": score,
            "total_criterios": 4,
            "acao_sugerida": acao_sugerida,
            "nota_transparencia": "Agregação determinística sobre critérios booleanos extraídos pelo LLM.",
        },
        [],
        [],
    )


HTML_COMMENT_RE = re.compile(r"<!--.*?-->", re.DOTALL)


def count_words_canonical(markdown_text: str) -> int:
    text = CODE_FENCE_RE.sub(" ", markdown_text)
    text = HTML_COMMENT_RE.sub(" ", text)
    text = MD_LINK_RE.sub(r"\1", text)
    text = re.sub(r"\|[-:\s|]+\|", " ", text)
    text = re.sub(r"[#*_~`>|]", " ", text)
    tokens = [tok for tok in re.split(r"\s+", text.strip()) if tok and re.search(r"[A-Za-zÀ-ÿ0-9]", tok)]
    return len(tokens)


def find_ungrounded_numbers(text: str, allowed_dates: Optional[set] = None) -> List[str]:
    cleaned = CODE_FENCE_RE.sub(" ", text)
    cleaned = HTML_COMMENT_RE.sub(" ", cleaned)
    cleaned = PLACEHOLDER_RE.sub(" ", cleaned)
    for pat in EXEMPT_PATTERNS:
        cleaned = pat.sub(" ", cleaned)

    ungrounded: List[str] = []
    allowed = allowed_dates or set()

    for m in DATE_LITERAL_RE.finditer(cleaned):
        val = m.group(0)
        if val not in allowed:
            ungrounded.append(val)
    cleaned_no_dates = DATE_LITERAL_RE.sub(" ", cleaned)

    for m in STANDALONE_NUMBER_RE.finditer(cleaned_no_dates):
        ungrounded.append(m.group(0))
    return ungrounded


def build_report_keys(root: Path, agora: Optional[str] = None) -> Dict[str, Any]:
    from .metrics import compute_metrics

    now_dt = resolve_now(agora)
    projeto = load_json_strict(root / "pm" / "estado" / "projeto.json")
    _, mdata, _, _ = compute_metrics(root, agora=agora)
    _, pert_data, _, _ = calc_pert(root)

    keys: Dict[str, Any] = {
        "meta.data_relatorio": now_dt.strftime("%Y-%m-%d"),
        "meta.projeto_nome": projeto["nome"],
        "p.total_backlog": mdata["resumo_backlog"]["total"],
        "p.em_progresso": mdata["resumo_backlog"]["em_progresso"],
        "p.bloqueados": mdata["resumo_backlog"]["bloqueados"],
        "p.concluidos": mdata["resumo_backlog"]["concluidos"],
        "m.lead_time_medio_dias": mdata["metricas"]["lead_time_medio_dias"],
        "m.cycle_time_medio_dias": mdata["metricas"]["cycle_time_medio_dias"],
        "m.wip_parado_itens": mdata["metricas"]["wip_parado_itens"],
        "m.bugs_saldo_acumulado": mdata["metricas"]["bugs_saldo_acumulado"],
        "m.ciclos_consecutivos_saldo_bugs_positivo": mdata["metricas"]["ciclos_consecutivos_saldo_bugs_positivo"],
        "m.taxa_entrega_ultimo_ciclo": mdata["metricas"]["taxa_entrega_ciclo"],
        "f.pert_total_semanas": pert_data["total_pert_semanas"],
        "f.pert_dp_semanas": pert_data["desvio_padrao_agregado_semanas"],
    }

    for marco in projeto.get("marcos", []):
        keys[f"marco.{marco['id']}.data_alvo"] = marco["data_alvo"]
        keys[f"marco.{marco['id']}.titulo"] = marco["titulo"]

    for fname in ("okrs.json", "okrs.externos.json"):
        op = root / "pm" / "estado" / fname
        if op.is_file():
            okrs = load_json_strict(op)
            for obj in okrs.get("objetivos", []):
                for kr in obj.get("key_results", []):
                    keys[f"okr.{kr['id']}.baseline"] = kr["baseline"]
                    keys[f"okr.{kr['id']}.meta"] = kr["meta"]
                    keys[f"okr.{kr['id']}.atual"] = kr["atual"]
                    keys[f"okr.{kr['id']}.prazo"] = kr["prazo"]
            break

    snap_path = root / "pm" / "publicado" / "snapshot.json"
    if snap_path.is_file():
        snap = load_json_strict(snap_path)
        fr = snap.get("forecast_resumo")
        if isinstance(fr, dict):
            keys["f.p50_semanas"] = fr["p50_semanas"]
            keys["f.p85_semanas"] = fr["p85_semanas"]
            keys["f.p95_semanas"] = fr["p95_semanas"]
    return keys


def render_report(
    root: Path,
    template_path: Optional[Path] = None,
    list_keys_only: bool = False,
    agora: Optional[str] = None,
) -> Tuple[bool, Dict[str, Any], List[Issue], List[Issue]]:
    keys = build_report_keys(root, agora=agora)
    if list_keys_only or template_path is None:
        return True, {"chaves": {k: keys[k] for k in sorted(keys)}}, [], []

    if not template_path.is_file():
        raise PMUsageError(f"Template não encontrado: '{template_path}'", "--template")

    raw_template = template_path.read_text(encoding="utf-8")
    errors: List[Issue] = []

    allowed_dates = {str(keys["meta.data_relatorio"])}
    ungrounded = find_ungrounded_numbers(raw_template, allowed_dates=allowed_dates)
    for token in ungrounded:
        errors.append(
            Issue(
                E_NUMBER_UNGROUNDED,
                f"[NÚMERO SEM FONTE] Valor literal '{token}' fora de placeholder {{{{...}}}}",
                str(template_path),
            )
        )

    def _replace(match: re.Match) -> str:
        k = match.group(1)
        if k not in keys:
            errors.append(Issue(E_REF, f"Placeholder desconhecido: '{{{{{k}}}}}'", str(template_path)))
            return match.group(0)
        val = keys[k]
        return "sem dado" if val is None else str(val)

    rendered = PLACEHOLDER_RE.sub(_replace, raw_template)
    return len(errors) == 0, {"renderizado": rendered, "palavras": count_words_canonical(rendered)}, errors, []


def text_audit(
    root: Path,
    arquivo: Path,
    tipo: str,
    agora: Optional[str] = None,
) -> Tuple[bool, Dict[str, Any], List[Issue], List[Issue]]:
    """Audita o TEMPLATE (com placeholders {{...}}) quanto a faixa de palavras, jargão, limites e [NÚMERO SEM FONTE]."""
    if not arquivo.is_file():
        raise PMUsageError(f"Arquivo não encontrado: '{arquivo}'", "--arquivo")

    regras = load_json_strict(root / "pm" / "regras.json")
    raw = arquivo.read_text(encoding="utf-8")
    words = count_words_canonical(raw)
    errors: List[Issue] = []
    warnings: List[Issue] = []

    now_dt = resolve_now(agora)
    allowed_dates = {now_dt.strftime("%Y-%m-%d")}
    ungrounded = find_ungrounded_numbers(raw, allowed_dates=allowed_dates)
    for tok in ungrounded:
        errors.append(Issue(E_NUMBER_UNGROUNDED, f"[NÚMERO SEM FONTE] '{tok}' encontrado fora de placeholder", str(arquivo)))

    sr = regras["status_reports"]
    if tipo in ("tecnico", "gestor", "executivo"):
        lo = sr[f"{tipo}_min_palavras"]
        hi = sr[f"{tipo}_max_palavras"]
        if words < lo or words > hi:
            errors.append(Issue(E_SCHEMA, f"Relatório '{tipo}' fora da faixa de palavras ({lo}–{hi}): {words}", str(arquivo)))

    if tipo == "executivo":
        lowered = raw.lower()
        for term in sr.get("termos_proibidos_executivo", []):
            if re.search(rf"\b{re.escape(term.lower())}\b", lowered):
                errors.append(Issue(E_SCHEMA, f"Jargão técnico proibido no relatório executivo: '{term}'", str(arquivo)))

    result_data: Dict[str, Any] = {"arquivo": str(arquivo), "tipo": tipo, "palavras": words, "numeros_sem_fonte": ungrounded}
    if tipo == "compliance":
        comp = regras["compliance"]
        item_re = re.compile(r"^\s*[-*]\s*\[\s*[xX ]?\s*\]")
        sec_counts = {"bloqueadores": 0, "operacionais": 0, "informativos": 0}
        current_sec: Optional[str] = None
        total_items = 0
        for line in raw.splitlines():
            h_match = re.match(r"^\s*#{1,6}\s+(.+)$", line)
            if h_match:
                htitle = h_match.group(1).strip().lower()
                if "bloqueador" in htitle:
                    current_sec = "bloqueadores"
                elif "operacion" in htitle:
                    current_sec = "operacionais"
                elif "informativ" in htitle:
                    current_sec = "informativos"
                else:
                    current_sec = None
                continue
            if item_re.match(line):
                total_items += 1
                if current_sec is not None:
                    sec_counts[current_sec] += 1
        result_data["total_itens_checklist"] = total_items
        result_data["itens_por_nivel"] = sec_counts
        if total_items == 0:
            errors.append(Issue(E_SCHEMA, "Checklist de compliance sem nenhum item verificável", str(arquivo)))
        elif total_items > comp["max_total"]:
            errors.append(Issue(E_SCHEMA, f"Checklist de compliance excede máximo de {comp['max_total']} itens ({total_items})", str(arquivo)))
        for sec, key in (
            ("bloqueadores", "max_bloqueadores"),
            ("operacionais", "max_operacionais"),
            ("informativos", "max_informativos"),
        ):
            if sec_counts[sec] > comp[key]:
                errors.append(
                    Issue(
                        E_SCHEMA,
                        f"Checklist de compliance excede {key}={comp[key]} na seção '{sec}' ({sec_counts[sec]})",
                        str(arquivo),
                    )
                )

    return len(errors) == 0, result_data, errors, warnings
