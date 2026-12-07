"""Validação completa do repositório pm/ (schema, versão, integridade referencial, DAG iterativo, CSV e SDD)."""
from __future__ import annotations

import csv
import re
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

from . import SCHEMA_VERSION
from .errors import (
    E_CYCLE,
    E_DATE_ORDER,
    E_DRIFT,
    E_DUP,
    E_OMP_ORDER,
    E_REF,
    E_SCHEMA,
    E_TRANSITION,
    E_VERSION,
    W_CSV_DUP_IDENTICA,
    W_GATILHO_RAID,
    W_RESP_EXTERNO,
    W_SDD_AUSENTE,
    W_SDD_STATUS_DIVERGENTE,
    W_TZ_NAO_VERIFICADO,
    Issue,
    PMDomainError,
    PMUsageError,
)
from .io_utils import (
    join_pointer,
    load_json_strict,
    parse_iso_date,
    parse_iso_datetime,
    resolve_now,
    validate_timezone_name,
)
from .schema import load_schema, validate_instance
from .sdd_bridge import resolve_sdd_increment

MINOR_1X_RE = re.compile(r"^1\.[0-9]+$")

RAID_PREFIX_BY_TYPE = {
    "risco": "R-",
    "premissa": "A-",
    "issue": "I-",
    "dependencia": "D-",
}

ALLOWED_PARENT_TYPES: Dict[str, Set[Optional[str]]] = {
    "epico": {None},
    "feature": {"epico", None},
    "story": {"epico", "feature", None},
    "task": {"story", "feature", "epico", None},
    "bug": {"epico", "feature", "story", None},
}


def _check_schema_version(doc: Any, file_label: str, allow_1x: bool = False) -> Optional[Issue]:
    if isinstance(doc, dict) and "schema_version" in doc:
        val = doc["schema_version"]
        ok = (isinstance(val, str) and MINOR_1X_RE.match(val) is not None) if allow_1x else (val == SCHEMA_VERSION)
        if not ok:
            expected = "1.x" if allow_1x else SCHEMA_VERSION
            return Issue(
                E_VERSION,
                f"schema_version incompatível em '{file_label}': esperado '{expected}', recebido {val!r}",
                f"{file_label}#/schema_version",
            )
    return None


def _prefix_issues(issues: List[Issue], file_label: str) -> List[Issue]:
    return [Issue(code=i.code, msg=i.msg, path=f"{file_label}#{i.path}") for i in issues]


def detect_graph_cycles(adjacency: Dict[str, List[str]]) -> List[List[str]]:
    """Detecção iterativa de ciclos em grafos direcionados (segura para cadeias longas)."""
    white, gray, black = 0, 1, 2
    color: Dict[str, int] = {node: white for node in adjacency}
    cycles: List[List[str]] = []

    for start in sorted(adjacency):
        if color[start] != white:
            continue
        stack: List[Tuple[str, int]] = [(start, 0)]
        path_nodes: List[str] = [start]
        color[start] = gray

        while stack:
            node, idx = stack[-1]
            neighbors = adjacency.get(node, [])
            if idx < len(neighbors):
                stack[-1] = (node, idx + 1)
                nxt = neighbors[idx]
                if nxt not in color:
                    continue
                if color[nxt] == gray:
                    cut = path_nodes.index(nxt)
                    cycles.append(path_nodes[cut:] + [nxt])
                elif color[nxt] == white:
                    color[nxt] = gray
                    path_nodes.append(nxt)
                    stack.append((nxt, 0))
            else:
                stack.pop()
                path_nodes.pop()
                color[node] = black
    return cycles


def _validate_itens_csv(
    csv_path: Path,
    backlog: Dict[str, Dict[str, Any]],
    known_backlog_ids: Set[str],
    transicoes_permitidas: Optional[Dict[str, List[str]]],
    now_dt: datetime,
    errors: List[Issue],
    warnings: List[Issue],
) -> None:
    rel = "pm/metricas/itens.csv"
    row_schema = load_schema("itens-csv")
    seen_by_id: Dict[str, Tuple[int, Dict[str, str]]] = {}
    per_item_rows: Dict[str, List[Tuple[datetime, datetime, str, int, Dict[str, str]]]] = {}

    try:
        with csv_path.open("r", encoding="utf-8", newline="") as handle:
            reader = csv.DictReader(handle)
            expected_cols = {"id", "item_id", "de", "para", "efetivo_em", "registrado_em", "origem"}
            if not reader.fieldnames or set(reader.fieldnames) != expected_cols:
                errors.append(
                    Issue(E_SCHEMA, f"Cabeçalho inválido em '{rel}'; esperado exatamente {sorted(expected_cols)}", rel)
                )
                return

            for line_no, raw_row in enumerate(reader, start=2):
                row_path = f"{rel}:linha-{line_no}"
                row = {k: (v or "").strip() for k, v in raw_row.items() if k is not None}
                sch_errs = validate_instance(row, row_schema, path=row_path)
                if sch_errs:
                    errors.extend(sch_errs)
                    continue

                row_id = row["id"]
                if row_id in seen_by_id:
                    _, prev_row = seen_by_id[row_id]
                    if prev_row == row:
                        warnings.append(
                            Issue(W_CSV_DUP_IDENTICA, f"Linha duplicada idêntica em '{rel}' ignorada: {row_id}", row_path)
                        )
                        continue
                    errors.append(
                        Issue(E_DUP, f"ID UUID '{row_id}' duplicado com conteúdo conflitante em '{rel}'", row_path)
                    )
                    continue
                seen_by_id[row_id] = (line_no, row)

                item_id = row["item_id"]
                if item_id not in known_backlog_ids:
                    errors.append(Issue(E_REF, f"item_id '{item_id}' em '{rel}' não existe no backlog", row_path))

                efetivo_dt = parse_iso_datetime(row["efetivo_em"])
                registrado_dt = parse_iso_datetime(row["registrado_em"])
                if efetivo_dt > now_dt:
                    errors.append(
                        Issue(E_DATE_ORDER, f"efetivo_em '{row['efetivo_em']}' está no futuro em relação a --agora", row_path)
                    )
                if efetivo_dt > registrado_dt:
                    errors.append(
                        Issue(
                            E_DATE_ORDER,
                            f"efetivo_em ({row['efetivo_em']}) posterior a registrado_em ({row['registrado_em']})",
                            row_path,
                        )
                    )

                per_item_rows.setdefault(item_id, []).append((efetivo_dt, registrado_dt, row_id, line_no, row))
    except OSError as exc:
        errors.append(Issue(E_SCHEMA, f"Erro ao ler '{rel}': {exc}", rel))
        return

    # Valida cadeia por item após ordenar deterministicamente (tolerante a merge=union)
    for item_id, entries in sorted(per_item_rows.items()):
        entries.sort(key=lambda t: (t[0], t[1], t[2]))
        first_row = entries[0][4]
        first_path = f"{rel}:linha-{entries[0][3]}"
        if first_row["de"] != "":
            errors.append(
                Issue(
                    E_TRANSITION,
                    f"Primeiro registro de '{item_id}' deve ter coluna 'de' vazia (recebido '{first_row['de']}')",
                    first_path,
                )
            )
        prev_para = first_row["para"]
        for _, _, _, line_no, row in entries[1:]:
            row_path = f"{rel}:linha-{line_no}"
            if row["de"] != prev_para:
                errors.append(
                    Issue(
                        E_TRANSITION,
                        f"Cadeia de transições quebrada para '{item_id}': esperado de='{prev_para}', recebido de='{row['de']}'",
                        row_path,
                    )
                )
            elif transicoes_permitidas is not None:
                allowed = transicoes_permitidas.get(row["de"], [])
                is_ingest_direct_done = row["origem"] == "ingest" and row["de"] == "backlog" and row["para"] == "concluido"
                if row["para"] not in allowed and not is_ingest_direct_done:
                    errors.append(
                        Issue(
                            E_TRANSITION,
                            f"Transição não permitida para '{item_id}': '{row['de']}' -> '{row['para']}'",
                            row_path,
                        )
                    )
            prev_para = row["para"]

        if item_id in backlog and backlog[item_id].get("status") != prev_para:
            errors.append(
                Issue(
                    E_DRIFT,
                    f"Divergência de status para '{item_id}': backlog={backlog[item_id].get('status')!r} vs itens.csv={prev_para!r}",
                    f"pm/estado/backlog/{item_id}.json#/status",
                )
            )

    # Todo item em status não inicial (ou qualquer item quando há histórico) deve possuir linha inicial
    for item_id, item in sorted(backlog.items()):
        if item_id not in per_item_rows and item.get("status") != "backlog":
            errors.append(
                Issue(
                    E_DRIFT,
                    f"Item '{item_id}' está em status '{item.get('status')}' sem registro correspondente em '{rel}'",
                    f"pm/estado/backlog/{item_id}.json#/status",
                )
            )


def _validate_ciclos_csv(csv_path: Path, errors: List[Issue], warnings: List[Issue]) -> None:
    rel = "pm/metricas/ciclos.csv"
    row_schema = load_schema("ciclos-csv")
    seen_ids: Dict[str, Dict[str, Any]] = {}
    seen_ciclos: Set[str] = set()
    int_fields = ("planejado", "entregue", "bugs_abertos", "bugs_fechados", "scope_creep")

    try:
        with csv_path.open("r", encoding="utf-8", newline="") as handle:
            reader = csv.DictReader(handle)
            expected_cols = {
                "id",
                "ciclo",
                "inicio",
                "fim",
                "planejado",
                "entregue",
                "bugs_abertos",
                "bugs_fechados",
                "scope_creep",
            }
            if not reader.fieldnames or set(reader.fieldnames) != expected_cols:
                errors.append(
                    Issue(E_SCHEMA, f"Cabeçalho inválido em '{rel}'; esperado exatamente {sorted(expected_cols)}", rel)
                )
                return

            for line_no, raw_row in enumerate(reader, start=2):
                row_path = f"{rel}:linha-{line_no}"
                parsed: Dict[str, Any] = {k: (v or "").strip() for k, v in raw_row.items() if k is not None}
                conv_ok = True
                for field in int_fields:
                    try:
                        parsed[field] = int(parsed[field])
                    except ValueError:
                        errors.append(Issue(E_SCHEMA, f"Campo '{field}' deve ser inteiro em '{rel}'", row_path))
                        conv_ok = False
                if not conv_ok:
                    continue

                sch_errs = validate_instance(parsed, row_schema, path=row_path)
                if sch_errs:
                    errors.extend(sch_errs)
                    continue

                row_id = parsed["id"]
                if row_id in seen_ids:
                    if seen_ids[row_id] == parsed:
                        warnings.append(
                            Issue(W_CSV_DUP_IDENTICA, f"Linha duplicada idêntica em '{rel}' ignorada: {row_id}", row_path)
                        )
                        continue
                    errors.append(Issue(E_DUP, f"ID UUID '{row_id}' duplicado com conteúdo conflitante em '{rel}'", row_path))
                    continue
                seen_ids[row_id] = parsed

                if parsed["ciclo"] in seen_ciclos:
                    errors.append(Issue(E_DUP, f"Ciclo duplicado em '{rel}': '{parsed['ciclo']}'", row_path))
                seen_ciclos.add(parsed["ciclo"])

                if parse_iso_date(parsed["inicio"]) > parse_iso_date(parsed["fim"]):
                    errors.append(Issue(E_DATE_ORDER, f"inicio > fim para ciclo '{parsed['ciclo']}'", row_path))
    except OSError as exc:
        errors.append(Issue(E_SCHEMA, f"Erro ao ler '{rel}': {exc}", rel))


def validate_project(root: Path, agora: Optional[str] = None) -> Tuple[bool, Dict[str, Any], List[Issue], List[Issue]]:
    errors: List[Issue] = []
    warnings: List[Issue] = []
    pm_dir = root / "pm"

    try:
        now_dt = resolve_now(agora)
    except ValueError as exc:
        raise PMUsageError(f"--agora inválido: {exc}", "--agora")

    if not pm_dir.is_dir():
        errors.append(Issue(E_SCHEMA, f"Diretório 'pm/' não encontrado em '{root}'", "pm"))
        return False, {}, errors, warnings

    # 1. projeto.json
    projeto_path = pm_dir / "estado" / "projeto.json"
    projeto: Optional[Dict[str, Any]] = None
    if not projeto_path.is_file():
        errors.append(Issue(E_SCHEMA, "Arquivo obrigatório ausente: pm/estado/projeto.json", "pm/estado/projeto.json"))
    else:
        try:
            projeto = load_json_strict(projeto_path)
            ver_issue = _check_schema_version(projeto, "pm/estado/projeto.json")
            if ver_issue:
                errors.append(ver_issue)
            else:
                sch_errs = _prefix_issues(validate_instance(projeto, load_schema("projeto")), "pm/estado/projeto.json")
                errors.extend(sch_errs)
                if not sch_errs:
                    tz_status = validate_timezone_name(projeto["fuso_horario"])
                    if tz_status == "invalid":
                        errors.append(
                            Issue(E_SCHEMA, f"fuso_horario IANA desconhecido: '{projeto['fuso_horario']}'", "pm/estado/projeto.json#/fuso_horario")
                        )
                    elif tz_status == "unverified":
                        warnings.append(
                            Issue(W_TZ_NAO_VERIFICADO, f"Base IANA indisponível; fuso '{projeto['fuso_horario']}' não verificado", "pm/estado/projeto.json#/fuso_horario")
                        )
                    if projeto.get("modo") == "portfolio" and not projeto.get("projetos"):
                        errors.append(
                            Issue(E_SCHEMA, "Modo 'portfolio' exige ao menos um projeto em 'projetos'", "pm/estado/projeto.json#/projetos")
                        )
        except PMDomainError as exc:
            errors.append(Issue(exc.issue.code, exc.issue.msg, f"pm/estado/projeto.json#{exc.issue.path}"))

    # 2. regras.json
    regras_path = pm_dir / "regras.json"
    regras: Optional[Dict[str, Any]] = None
    transicoes_permitidas: Optional[Dict[str, List[str]]] = None
    if not regras_path.is_file():
        errors.append(Issue(E_SCHEMA, "Arquivo obrigatório ausente: pm/regras.json", "pm/regras.json"))
    else:
        try:
            regras = load_json_strict(regras_path)
            ver_issue = _check_schema_version(regras, "pm/regras.json")
            if ver_issue:
                errors.append(ver_issue)
            else:
                sch_errs = _prefix_issues(validate_instance(regras, load_schema("regras")), "pm/regras.json")
                errors.extend(sch_errs)
                if not sch_errs:
                    transicoes_permitidas = regras["fluxo"]["transicoes_permitidas"]
                    sr = regras["status_reports"]
                    for prefix in ("tecnico", "gestor", "executivo"):
                        if sr[f"{prefix}_min_palavras"] > sr[f"{prefix}_max_palavras"]:
                            errors.append(
                                Issue(E_SCHEMA, f"{prefix}_min_palavras > {prefix}_max_palavras", "pm/regras.json#/status_reports")
                            )
                    pf = regras["portfolio"]
                    if pf["amarelo_min_proporcional"] > pf["verde_min_proporcional"]:
                        errors.append(Issue(E_SCHEMA, "amarelo_min_proporcional > verde_min_proporcional", "pm/regras.json#/portfolio"))
                    comp = regras["compliance"]
                    if comp["max_bloqueadores"] + comp["max_operacionais"] + comp["max_informativos"] > comp["max_total"]:
                        errors.append(
                            Issue(E_SCHEMA, "Soma de max_bloqueadores+max_operacionais+max_informativos excede max_total", "pm/regras.json#/compliance")
                        )
                    for dim_name, dim in regras["cockpit"]["dimensoes"].items():
                        am = dim["amarelo_a_partir_de"]
                        vm = dim["vermelho_a_partir_de"]
                        if dim["sentido"] == "maior_pior" and am > vm:
                            errors.append(Issue(E_SCHEMA, f"Dimensão '{dim_name}': amarelo > vermelho em maior_pior", f"pm/regras.json#/cockpit/dimensoes/{dim_name}"))
                        if dim["sentido"] == "menor_pior" and am < vm:
                            errors.append(Issue(E_SCHEMA, f"Dimensão '{dim_name}': amarelo < vermelho em menor_pior", f"pm/regras.json#/cockpit/dimensoes/{dim_name}"))
        except PMDomainError as exc:
            errors.append(Issue(exc.issue.code, exc.issue.msg, f"pm/regras.json#{exc.issue.path}"))

    # 3. okrs.json ou okrs.externos.json (mutuamente exclusivos)
    kr_ids: Set[str] = set()
    okrs_local = pm_dir / "estado" / "okrs.json"
    okrs_ext = pm_dir / "estado" / "okrs.externos.json"
    if okrs_local.is_file() and okrs_ext.is_file():
        errors.append(
            Issue(E_DUP, "okrs.json e okrs.externos.json não podem coexistir no mesmo repositório", "pm/estado")
        )
    for okrs_path, is_ext in ((okrs_local, False), (okrs_ext, True)):
        if not okrs_path.is_file():
            continue
        rel = f"pm/estado/{okrs_path.name}"
        try:
            okrs_doc = load_json_strict(okrs_path)
            ver_issue = _check_schema_version(okrs_doc, rel, allow_1x=is_ext)
            if ver_issue:
                errors.append(ver_issue)
                continue
            sch_name = "okrs-externos" if is_ext else "okrs"
            sch_errs = _prefix_issues(validate_instance(okrs_doc, load_schema(sch_name)), rel)
            errors.extend(sch_errs)
            if not sch_errs:
                if parse_iso_date(okrs_doc["inicio"]) > parse_iso_date(okrs_doc["fim"]):
                    errors.append(Issue(E_DATE_ORDER, "inicio do ciclo de OKRs posterior ao fim", f"{rel}#/inicio"))
                seen_objs: Set[str] = set()
                for obj in okrs_doc.get("objetivos", []):
                    oid = obj["id"]
                    if oid in seen_objs:
                        errors.append(Issue(E_DUP, f"Objetivo duplicado: '{oid}'", f"{rel}#/objetivos"))
                    seen_objs.add(oid)
                    for kr in obj.get("key_results", []):
                        kid = kr["id"]
                        if kid in kr_ids:
                            errors.append(Issue(E_DUP, f"KR duplicado: '{kid}'", f"{rel}#/objetivos"))
                        kr_ids.add(kid)
        except PMDomainError as exc:
            errors.append(Issue(exc.issue.code, exc.issue.msg, f"{rel}#{exc.issue.path}"))

    # 4. backlog/*.json (1 arquivo por item)
    backlog: Dict[str, Dict[str, Any]] = {}
    known_backlog_ids: Set[str] = set()
    backlog_dir = pm_dir / "estado" / "backlog"
    if backlog_dir.is_dir():
        backlog_schema = load_schema("backlog")
        for item_path in sorted(backlog_dir.glob("*.json")):
            known_backlog_ids.add(item_path.stem)
            rel = f"pm/estado/backlog/{item_path.name}"
            try:
                item = load_json_strict(item_path)
            except PMDomainError as exc:
                errors.append(Issue(exc.issue.code, exc.issue.msg, f"{rel}#{exc.issue.path}"))
                continue

            ver_issue = _check_schema_version(item, rel)
            if ver_issue:
                errors.append(ver_issue)
                continue

            sch_errs = _prefix_issues(validate_instance(item, backlog_schema), rel)
            errors.extend(sch_errs)
            if sch_errs:
                continue

            item_id = item["id"]
            if item_path.stem != item_id:
                errors.append(
                    Issue(E_DUP, f"Nome do arquivo '{item_path.name}' não coincide com id '{item_id}'", f"{rel}#/id")
                )
            if item_id in backlog:
                errors.append(Issue(E_DUP, f"ID de backlog duplicado: '{item_id}'", f"{rel}#/id"))
            backlog[item_id] = item

            est = item.get("estimativa")
            if isinstance(est, dict):
                o, m, p = est["o"], est["m"], est["p"]
                if not (0 < o <= m <= p):
                    errors.append(
                        Issue(E_OMP_ORDER, f"Estimativa inválida para '{item_id}': exige 0 < O <= M <= P (recebido {o}, {m}, {p})", f"{rel}#/estimativa")
                    )

    # Integridade referencial, hierarquia de tipos, ciclos (deps e pai_id) e sdd_slug
    team_ids = {m["id"] for m in (projeto.get("time", []) if isinstance(projeto, dict) else []) if isinstance(m, dict) and "id" in m}
    team_names = {m["nome"] for m in (projeto.get("time", []) if isinstance(projeto, dict) else []) if isinstance(m, dict) and "nome" in m}
    sdd_dir_exists = (root / "sdd").is_dir()

    for item_id, item in sorted(backlog.items()):
        rel = f"pm/estado/backlog/{item_id}.json"
        pai_id = item.get("pai_id")
        if pai_id is not None:
            if pai_id == item_id:
                errors.append(Issue(E_CYCLE, f"Item '{item_id}' não pode ser pai de si mesmo", f"{rel}#/pai_id"))
            elif pai_id not in known_backlog_ids:
                errors.append(Issue(E_REF, f"pai_id '{pai_id}' não encontrado no backlog", f"{rel}#/pai_id"))
            elif pai_id in backlog:
                parent_type = backlog[pai_id].get("tipo")
                allowed_parents = ALLOWED_PARENT_TYPES.get(item["tipo"], set())
                if parent_type not in allowed_parents:
                    errors.append(
                        Issue(E_SCHEMA, f"Hierarquia inválida: '{item['tipo']}' não pode ter pai do tipo '{parent_type}'", f"{rel}#/pai_id")
                    )

        for idx, dep_id in enumerate(item.get("dependencias", [])):
            if dep_id == item_id:
                errors.append(Issue(E_CYCLE, f"Item '{item_id}' depende de si mesmo", join_pointer(f"{rel}#/dependencias", str(idx))))
            elif dep_id not in known_backlog_ids:
                errors.append(Issue(E_REF, f"Dependência '{dep_id}' não encontrada no backlog", join_pointer(f"{rel}#/dependencias", str(idx))))

        for idx, kr_id in enumerate(item.get("okr_ids", [])):
            if kr_id not in kr_ids:
                errors.append(Issue(E_REF, f"KR '{kr_id}' não encontrado em okrs.json/okrs.externos.json", join_pointer(f"{rel}#/okr_ids", str(idx))))

        resp = item.get("responsavel")
        if resp and team_ids and resp not in team_ids and resp not in team_names:
            warnings.append(
                Issue(W_RESP_EXTERNO, f"Responsável '{resp}' em '{item_id}' não consta em projeto.json → time", f"{rel}#/responsavel")
            )

        slug = item.get("sdd_slug")
        if slug:
            if not sdd_dir_exists:
                if isinstance(projeto, dict) and projeto.get("modo") == "integrado":
                    warnings.append(
                        Issue(W_SDD_AUSENTE, f"Item '{item_id}' declara sdd_slug='{slug}', mas diretório 'sdd/' não existe", f"{rel}#/sdd_slug")
                    )
            else:
                try:
                    inc_info, sdd_warns = resolve_sdd_increment(root, slug)
                    warnings.extend(sdd_warns)
                    if inc_info is None:
                        warnings.append(
                            Issue(W_SDD_AUSENTE, f"Incremento SDD '{slug}' não encontrado em sdd/incrementos/ nem sdd/historico/", f"{rel}#/sdd_slug")
                        )
                    else:
                        sugerido = inc_info.get("pm_status_sugerido")
                        if sugerido and item.get("status") != sugerido:
                            warnings.append(
                                Issue(
                                    W_SDD_STATUS_DIVERGENTE,
                                    f"Item '{item_id}' tem status '{item.get('status')}', mas SDD '{slug}' sugere '{sugerido}'",
                                    f"{rel}#/status",
                                )
                            )
                except PMDomainError as exc:
                    errors.append(Issue(exc.issue.code, exc.issue.msg, f"{rel}#/sdd_slug"))

    dep_adj = {iid: list(it.get("dependencias", [])) for iid, it in backlog.items()}
    for cycle in detect_graph_cycles(dep_adj):
        errors.append(Issue(E_CYCLE, f"Ciclo de dependência detectado: {' -> '.join(cycle)}", "pm/estado/backlog"))

    pai_adj = {iid: ([it["pai_id"]] if it.get("pai_id") else []) for iid, it in backlog.items()}
    for cycle in detect_graph_cycles(pai_adj):
        errors.append(Issue(E_CYCLE, f"Ciclo de hierarquia pai_id detectado: {' -> '.join(cycle)}", "pm/estado/backlog"))

    # 5. raid/*.json
    raid: Dict[str, Dict[str, Any]] = {}
    raid_dir = pm_dir / "estado" / "raid"
    if raid_dir.is_dir():
        raid_schema = load_schema("raid")
        for raid_path in sorted(raid_dir.glob("*.json")):
            rel = f"pm/estado/raid/{raid_path.name}"
            try:
                entry = load_json_strict(raid_path)
            except PMDomainError as exc:
                errors.append(Issue(exc.issue.code, exc.issue.msg, f"{rel}#{exc.issue.path}"))
                continue

            ver_issue = _check_schema_version(entry, rel)
            if ver_issue:
                errors.append(ver_issue)
                continue

            sch_errs = _prefix_issues(validate_instance(entry, raid_schema), rel)
            errors.extend(sch_errs)
            if sch_errs:
                continue

            rid = entry["id"]
            if raid_path.stem != rid:
                errors.append(Issue(E_DUP, f"Nome do arquivo '{raid_path.name}' não coincide com id '{rid}'", f"{rel}#/id"))
            expected_prefix = RAID_PREFIX_BY_TYPE.get(entry["tipo"], "")
            if expected_prefix and not rid.startswith(expected_prefix):
                errors.append(
                    Issue(E_SCHEMA, f"Prefixo de ID '{rid}' incompatível com tipo '{entry['tipo']}' (esperado '{expected_prefix}')", f"{rel}#/id")
                )
            for idx, affected in enumerate(entry.get("itens_afetados", [])):
                if affected not in known_backlog_ids:
                    errors.append(
                        Issue(E_REF, f"Item afetado '{affected}' em '{rid}' não encontrado no backlog", join_pointer(f"{rel}#/itens_afetados", str(idx)))
                    )
            raid[rid] = entry

    if isinstance(projeto, dict) and projeto.get("gatilhos", {}).get("dependencia_externa"):
        has_dep = any(r.get("tipo") == "dependencia" for r in raid.values())
        if not has_dep:
            warnings.append(
                Issue(W_GATILHO_RAID, "gatilhos.dependencia_externa=true, mas não há entrada tipo 'dependencia' em pm/estado/raid/", "pm/estado/raid")
            )

    # 6. publicado/snapshot.json (compatível 1.x + campos extras permitidos)
    snapshot_path = pm_dir / "publicado" / "snapshot.json"
    if snapshot_path.is_file():
        rel = "pm/publicado/snapshot.json"
        try:
            snap = load_json_strict(snapshot_path)
            ver_issue = _check_schema_version(snap, rel, allow_1x=True)
            if ver_issue:
                errors.append(ver_issue)
            else:
                errors.extend(_prefix_issues(validate_instance(snap, load_schema("snapshot")), rel))
        except PMDomainError as exc:
            errors.append(Issue(exc.issue.code, exc.issue.msg, f"{rel}#{exc.issue.path}"))

    # 7. metricas/itens.csv e metricas/ciclos.csv
    itens_csv = pm_dir / "metricas" / "itens.csv"
    if itens_csv.is_file():
        _validate_itens_csv(itens_csv, backlog, known_backlog_ids, transicoes_permitidas, now_dt, errors, warnings)

    ciclos_csv = pm_dir / "metricas" / "ciclos.csv"
    if ciclos_csv.is_file():
        _validate_ciclos_csv(ciclos_csv, errors, warnings)

    summary = {
        "root": str(root),
        "schema_version": SCHEMA_VERSION,
        "backlog_itens": len(backlog),
        "raid_itens": len(raid),
        "krs": len(kr_ids),
        "erros": len(errors),
        "avisos": len(warnings),
    }
    return len(errors) == 0, summary, errors, warnings
