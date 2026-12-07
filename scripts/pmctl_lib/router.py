"""Motor determinístico do roteador /cz-pm (pmctl next) e guarda de modo."""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from .errors import E_MODE_MISMATCH, Issue, PMDomainError, PMUsageError
from .io_utils import load_json_strict, parse_iso_datetime, resolve_now
from .metrics import compute_metrics

SKILL_ALLOWED_MODES: Dict[str, Tuple[str, ...]] = {
    "setup": ("integrado", "standalone", "portfolio"),
    "okrs": ("integrado", "standalone", "portfolio"),
    "portfolio": ("portfolio",),
    "escopo": ("integrado", "standalone"),
    "priorizar": ("integrado", "standalone"),
    "planejar": ("integrado", "standalone"),
    "compliance": ("integrado", "standalone"),
    "ata": ("integrado", "standalone", "portfolio"),
    "status": ("integrado", "standalone", "portfolio"),
    "saude": ("integrado", "standalone"),
    "fechar-ciclo": ("integrado", "standalone"),
    "capturar": ("integrado", "standalone", "portfolio"),
}

SKILL_PROMPT_FILE: Dict[str, str] = {
    "setup": "00-setup.md",
    "okrs": "10-okrs.md",
    "portfolio": "11-portfolio.md",
    "escopo": "20-escopo.md",
    "priorizar": "21-priorizar.md",
    "planejar": "22-planejar.md",
    "compliance": "23-compliance.md",
    "ata": "30-ata.md",
    "status": "31-status.md",
    "saude": "32-saude.md",
    "fechar-ciclo": "33-fechar-ciclo.md",
    "capturar": "34-capturar.md",
}

PRIO_ORDER = {"alta": 0, "media": 1, "baixa": 2}


def _detect_installed_skills(root: Path, explicit: Optional[List[str]]) -> Optional[set]:
    if explicit is not None:
        return {s.strip() for s in explicit if s.strip()}
    prompts_dir = root / "pm" / "prompts"
    if not prompts_dir.is_dir():
        return None
    installed = set()
    for skill, fname in SKILL_PROMPT_FILE.items():
        if (prompts_dir / fname).is_file():
            installed.add(skill)
    return installed


def check_mode_compatibility(root: Path, skill: str) -> None:
    if skill not in SKILL_ALLOWED_MODES:
        raise PMUsageError(
            f"Skill desconhecida em --check-skill: '{skill}'. Válidas: {', '.join(sorted(SKILL_ALLOWED_MODES))}",
            "--check-skill",
        )
    projeto_path = root / "pm" / "estado" / "projeto.json"
    if not projeto_path.is_file():
        return
    projeto = load_json_strict(projeto_path)
    modo = projeto.get("modo")
    allowed = SKILL_ALLOWED_MODES[skill]
    if modo not in allowed:
        raise PMDomainError(
            E_MODE_MISMATCH,
            f"Skill '{skill}' não disponível no modo '{modo}' (permitido apenas em: {', '.join(allowed)})",
            "pm/estado/projeto.json#/modo",
        )


def compute_next(
    root: Path,
    agora: Optional[str] = None,
    check_skill: Optional[str] = None,
    instalados: Optional[List[str]] = None,
) -> Tuple[bool, Dict[str, Any], List[Issue], List[Issue]]:
    try:
        now_dt = resolve_now(agora)
    except ValueError as exc:
        raise PMUsageError(f"--agora inválido: {exc}", "--agora")

    if check_skill is not None:
        check_mode_compatibility(root, check_skill)

    prefix = os.environ.get("PM_PREFIX", "cz-pm").strip() or "cz-pm"

    projeto_path = root / "pm" / "estado" / "projeto.json"
    if not projeto_path.is_file():
        return (
            True,
            {
                "proximo_comando": f"/{prefix}-setup",
                "motivo": "Arquivo pm/estado/projeto.json não existe; inicialize o projeto primeiro.",
                "pendencias": [{"skill": "setup", "prioridade": "alta", "motivo": "Projeto não inicializado"}],
            },
            [],
            [],
        )

    projeto = load_json_strict(projeto_path)
    regras = load_json_strict(root / "pm" / "regras.json")
    modo = projeto["modo"]
    pendencias: List[Dict[str, Any]] = []
    installed_set = _detect_installed_skills(root, instalados)

    if modo == "portfolio":
        pend = {"skill": "portfolio", "prioridade": "alta", "motivo": "Consolidar scorecard a partir dos snapshots publicados."}
        if installed_set is not None:
            pend["instalado"] = "portfolio" in installed_set
        pendencias.append(pend)
        res_pf: Dict[str, Any] = {
            "modo": modo,
            "proximo_comando": f"/{prefix}-portfolio",
            "motivo": pendencias[0]["motivo"],
            "pendencias": pendencias,
        }
        if installed_set is not None:
            res_pf["skills_instaladas"] = sorted(s for s in installed_set if modo in SKILL_ALLOWED_MODES.get(s, ()))
            res_pf["proximo_comando_instalado"] = "portfolio" in installed_set
            res_pf["proximo_comando_disponivel"] = f"/{prefix}-portfolio" if "portfolio" in installed_set else None
        return True, res_pf, [], []

    backlog: List[Dict[str, Any]] = []
    bdir = root / "pm" / "estado" / "backlog"
    if bdir.is_dir():
        for p in sorted(bdir.glob("*.json")):
            backlog.append(load_json_strict(p))

    if not backlog:
        pendencias.append({"skill": "escopo", "prioridade": "alta", "motivo": "Backlog vazio; execute o discovery/escopo."})
    else:
        abertos = [i for i in backlog if i["tipo"] != "epico" and i["status"] not in ("concluido", "descartado")]
        sem_prio = [i["id"] for i in abertos if i.get("priorizacao") is None]
        sem_est = [i["id"] for i in abertos if i.get("estimativa") is None]
        if sem_prio:
            pendencias.append(
                {"skill": "priorizar", "prioridade": "media", "motivo": f"{len(sem_prio)} item(ns) aberto(s) sem priorização RICE/WSJF: {', '.join(sem_prio[:5])}"}
            )
        if sem_est:
            pendencias.append(
                {"skill": "planejar", "prioridade": "media", "motivo": f"{len(sem_est)} item(ns) aberto(s) sem estimativa O/M/P: {', '.join(sem_est[:5])}"}
            )

    _, mdata, _, _ = compute_metrics(root, agora=agora)
    if mdata["saude_geral"] == "vermelho":
        pendencias.append(
            {"skill": "saude", "prioridade": "alta", "motivo": "Cockpit AIOps em estado VERMELHO; gere diagnóstico e plano de mitigação."}
        )

    snap_path = root / "pm" / "publicado" / "snapshot.json"
    cadencia_dias = int(projeto["cadencia"]["duracao_dias"])
    max_idade = min(cadencia_dias, int(regras["portfolio"]["max_idade_snapshot_dias"]))
    if not snap_path.is_file():
        pendencias.append({"skill": "fechar-ciclo", "prioridade": "media", "motivo": "pm/publicado/snapshot.json ausente; feche ciclo ou exporte snapshot."})
    else:
        snap = load_json_strict(snap_path)
        age_days = (now_dt - parse_iso_datetime(snap["gerado_em"])).total_seconds() / 86400.0
        if age_days > max_idade:
            pendencias.append(
                {"skill": "fechar-ciclo", "prioridade": "alta", "motivo": f"Snapshot desatualizado há {round(age_days, 1)} dias (limite {max_idade}d)."}
            )

    com_dir = root / "pm" / "eventos" / "comunicados"
    if not com_dir.is_dir() or not any(com_dir.glob("*.md")):
        pendencias.append({"skill": "status", "prioridade": "baixa", "motivo": "Nenhum status report registrado em pm/eventos/comunicados/."})

    if projeto["gatilhos"].get("dados_pessoais"):
        pendencias.append({"skill": "compliance", "prioridade": "media", "motivo": "Gatilho dados_pessoais=true exige checklist LGPD antes de deploy/mudança."})

    # Ordena deterministicamente por prioridade (alta -> media -> baixa)
    pendencias.sort(key=lambda item: PRIO_ORDER.get(item["prioridade"], 9))
    if installed_set is not None:
        for item in pendencias:
            item["instalado"] = item["skill"] in installed_set

    top = pendencias[0] if pendencias else {"skill": "status", "motivo": "Estado saudável e atualizado; emita status periódico."}
    avail_pendencias = [p for p in pendencias if p.get("instalado", True)]
    top_avail = avail_pendencias[0] if avail_pendencias else None

    result: Dict[str, Any] = {
        "modo": modo,
        "trilha": projeto["trilha"],
        "saude_geral": mdata["saude_geral"],
        "proximo_comando": f"/{prefix}-{top['skill']}",
        "motivo": top["motivo"],
        "pendencias": pendencias,
    }
    if installed_set is not None:
        result["skills_instaladas"] = sorted(s for s in installed_set if modo in SKILL_ALLOWED_MODES.get(s, ()))
        result["proximo_comando_instalado"] = top["skill"] in installed_set
        result["proximo_comando_disponivel"] = f"/{prefix}-{top_avail['skill']}" if top_avail else None
    return True, result, [], []
