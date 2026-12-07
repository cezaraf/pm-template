"""Interface de linha de comando canônica do pmctl (15 subcomandos, envelope JSON até em erros de uso)."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

from . import PMCTL_VERSION, SCHEMA_VERSION
from .apply import apply_patch
from .calc import calc_confidence, calc_pert, calc_rice_wsjf, render_report, text_audit
from .errors import (
    ALL_ERROR_CODES,
    ALL_WARNING_CODES,
    E_IMMUTABLE,
    E_INTERNAL,
    E_USAGE,
    EXIT_DOMAIN,
    EXIT_INTERNAL,
    EXIT_OK,
    EXIT_USAGE,
    Issue,
    PMDomainError,
    PMUsageError,
    make_envelope,
)
from .events import check_events, manage_precommit_hook
from .export_mod import aggregate_portfolio, export_markdown, export_snapshot, import_okrs
from .forecast import run_forecast
from .ingest import ingest_csv
from .io_utils import dump_json_canonical, find_pm_root, load_json_strict
from .metrics import close_cycle, compute_metrics
from .plan import run_plan
from .prcheck import run_pr_check
from .router import compute_next
from .schema import ENTITY_SCHEMA_MAP, get_schema_bundle
from .validate import validate_project

SUBCOMMANDS_CATALOG: List[Dict[str, str]] = [
    {"nome": "version", "resumo": "Mostra versão do pmctl e schema_version suportada."},
    {"nome": "help", "resumo": "Lista subcomandos, códigos de erro/aviso e convenções da CLI."},
    {"nome": "schema", "resumo": "Imprime o JSON Schema 2020-12 e regras semânticas de uma entidade."},
    {"nome": "validate", "resumo": "Valida estado, regras, referências, DAG, SDD e consistência com métricas."},
    {"nome": "apply", "resumo": "Aplica patch estruturado em pm/estado/ (dry-run por padrão; --commit grava)."},
    {"nome": "check-events", "resumo": "Verifica imutabilidade de pm/eventos/ via git diff (--staged ou --base)."},
    {"nome": "calc", "resumo": "Cálculos determinísticos: pert, rice-wsjf, confidence, render-report, text-audit."},
    {"nome": "plan", "resumo": "Ordenação topológica, caminho crítico e alocação por capacidade."},
    {"nome": "forecast", "resumo": "Monte Carlo 10k iterações (throughput ou beta_pert) com --seed."},
    {"nome": "metrics", "resumo": "Flow Metrics, cockpit 5 dimensões e fechamento de ciclo (metrics fechar-ciclo)."},
    {"nome": "next", "resumo": "Motor determinístico do roteador /cz-pm (e guarda de modo --check-skill)."},
    {"nome": "ingest", "resumo": "Ingestão declarativa de CSV para pm/metricas/ usando --mapa."},
    {"nome": "export", "resumo": "Exporta visões Markdown, JSON, snapshot ou scorecard de portfólio (alias: show)."},
    {"nome": "import", "resumo": "Importa okrs.externos.json (read-only) de um repositório de portfólio."},
    {"nome": "pr-check", "resumo": "Avalia governança de PR (consumido pelo Danger.js)."},
]


class _StrictParser(argparse.ArgumentParser):
    def error(self, message: str) -> None:  # type: ignore[override]
        raise PMUsageError(message, "/")

    def exit(self, status: int = 0, message: Optional[str] = None) -> None:  # type: ignore[override]
        if status != 0:
            raise PMUsageError((message or "Erro de uso da CLI").strip(), "/")


def _emit(payload: Dict[str, Any], as_json: bool) -> None:
    if as_json:
        sys.stdout.write(dump_json_canonical(payload))
        return
    if payload["ok"] and isinstance(payload["data"].get("markdown"), str):
        sys.stdout.write(payload["data"]["markdown"])
        return
    status = "OK" if payload["ok"] else "ERRO"
    sys.stdout.write(f"[{status}] {json.dumps(payload['data'], ensure_ascii=False)}\n")
    for err in payload["errors"]:
        sys.stdout.write(f"  ERRO {err['code']} ({err['path']}): {err['msg']}\n")
    for warn in payload["warnings"]:
        sys.stdout.write(f"  AVISO {warn['code']} ({warn['path']}): {warn['msg']}\n")


def _add_common_subflags(subparser: argparse.ArgumentParser) -> None:
    subparser.add_argument("--root", dest="root", default=argparse.SUPPRESS)
    subparser.add_argument("--agora", dest="agora", default=argparse.SUPPRESS)
    subparser.add_argument("--json", dest="as_json", action="store_true", default=argparse.SUPPRESS)


def _build_parser() -> _StrictParser:
    parser = _StrictParser(
        prog="pmctl",
        description="Núcleo determinístico da metodologia PM-as-Code (pm-template).",
        add_help=False,
    )
    parser.add_argument("--root", dest="root", default=None)
    parser.add_argument("--agora", dest="agora", default=None)
    parser.add_argument("--json", dest="as_json", action="store_true", default=False)
    parser.add_argument("-h", "--help", dest="show_help", action="store_true", default=False)

    sub = parser.add_subparsers(dest="command", parser_class=_StrictParser)

    # 1. version
    p_ver = sub.add_parser("version", add_help=False)
    _add_common_subflags(p_ver)

    # 2. help
    p_help = sub.add_parser("help", add_help=False)
    _add_common_subflags(p_help)

    # 3. schema
    p_schema = sub.add_parser("schema", add_help=False)
    p_schema.add_argument("entidade", choices=sorted(ENTITY_SCHEMA_MAP.keys()))
    _add_common_subflags(p_schema)

    # 4. validate
    p_val = sub.add_parser("validate", add_help=False)
    _add_common_subflags(p_val)

    # 5. apply
    p_apply = sub.add_parser("apply", add_help=False)
    p_apply.add_argument("patch", help="Caminho do arquivo JSON de patch.")
    p_apply.add_argument("--commit", action="store_true", default=False)
    p_apply.add_argument("--efetivo-em", dest="efetivo_em", default=None)
    p_apply.add_argument("--achados", dest="achados", default=None)
    _add_common_subflags(p_apply)

    # 6. check-events
    p_ev = sub.add_parser("check-events", add_help=False)
    p_ev.add_argument("--staged", action="store_true", default=True)
    p_ev.add_argument("--worktree", action="store_true", default=False)
    p_ev.add_argument("--install-hook", dest="install_hook", action="store_true", default=False)
    p_ev.add_argument("--uninstall-hook", dest="uninstall_hook", action="store_true", default=False)
    p_ev.add_argument("--base", dest="base_ref", default=None)
    _add_common_subflags(p_ev)

    # 7. calc
    p_calc = sub.add_parser("calc", add_help=False)
    calc_sub = p_calc.add_subparsers(dest="calc_cmd", parser_class=_StrictParser)

    p_c_pert = calc_sub.add_parser("pert", add_help=False)
    _add_common_subflags(p_c_pert)

    p_c_rw = calc_sub.add_parser("rice-wsjf", add_help=False)
    p_c_rw.add_argument("--tipo", dest="tipo_filtro", default=None)
    _add_common_subflags(p_c_rw)

    p_c_conf = calc_sub.add_parser("confidence", add_help=False)
    p_c_conf.add_argument("--input", dest="input_file", required=True)
    _add_common_subflags(p_c_conf)

    p_c_rep = calc_sub.add_parser("render-report", add_help=False)
    p_c_rep.add_argument("--chaves", action="store_true", default=False)
    p_c_rep.add_argument("--template", dest="template_file", default=None)
    p_c_rep.add_argument("--out", dest="out_file", default=None)
    _add_common_subflags(p_c_rep)

    p_c_ta = calc_sub.add_parser("text-audit", add_help=False)
    p_c_ta.add_argument("--arquivo", dest="arquivo", required=True)
    p_c_ta.add_argument("--tipo", dest="tipo_texto", choices=("tecnico", "gestor", "executivo", "compliance"), required=True)
    _add_common_subflags(p_c_ta)

    # 8. plan
    p_plan = sub.add_parser("plan", add_help=False)
    _add_common_subflags(p_plan)

    # 9. forecast
    p_fc = sub.add_parser("forecast", add_help=False)
    p_fc.add_argument("--mode", dest="fc_mode", choices=("throughput", "beta_pert"), required=True)
    p_fc.add_argument("--seed", dest="seed", type=int, required=True)
    p_fc.add_argument("--itens", dest="itens_override", type=int, default=None)
    _add_common_subflags(p_fc)

    # 10. metrics (com ação opcional fechar-ciclo)
    p_met = sub.add_parser("metrics", add_help=False)
    p_met.add_argument("acao", nargs="?", choices=("fechar-ciclo",), default=None)
    p_met.add_argument("--ciclo", dest="ciclo", default=None)
    p_met.add_argument("--inicio", dest="inicio", default=None)
    p_met.add_argument("--fim", dest="fim", default=None)
    p_met.add_argument("--planejado", dest="planejado", type=int, default=None)
    p_met.add_argument("--entregue", dest="entregue", type=int, default=None)
    p_met.add_argument("--bugs-abertos", dest="bugs_abertos", type=int, default=0)
    p_met.add_argument("--bugs-fechados", dest="bugs_fechados", type=int, default=0)
    p_met.add_argument("--scope-creep", dest="scope_creep", type=int, default=0)
    p_met.add_argument("--commit", action="store_true", default=False)
    _add_common_subflags(p_met)

    # 11. next
    p_next = sub.add_parser("next", add_help=False)
    p_next.add_argument("--check-skill", dest="check_skill", default=None)
    p_next.add_argument("--instalados", dest="instalados", default=None)
    _add_common_subflags(p_next)

    # 12. ingest
    p_ing = sub.add_parser("ingest", add_help=False)
    p_ing.add_argument("formato", choices=("csv",))
    p_ing.add_argument("--tipo", dest="ing_tipo", choices=("itens", "ciclos"), required=True)
    p_ing.add_argument("--mapa", dest="mapa", required=True)
    p_ing.add_argument("arquivo")
    p_ing.add_argument("--commit", action="store_true", default=False)
    _add_common_subflags(p_ing)

    # 13. export (alias: show)
    for alias in ("export", "show"):
        p_exp = sub.add_parser(alias, add_help=False)
        p_exp.add_argument("alvo", choices=("markdown", "snapshot", "json", "portfolio"), default="markdown", nargs="?")
        p_exp.add_argument("--commit", action="store_true", default=False)
        p_exp.add_argument("--seed", dest="seed", type=int, default=None)
        _add_common_subflags(p_exp)

    # 14. import
    p_imp = sub.add_parser("import", add_help=False)
    p_imp.add_argument("alvo", choices=("okrs",))
    p_imp.add_argument("caminho")
    p_imp.add_argument("--commit", action="store_true", default=False)
    _add_common_subflags(p_imp)

    # 15. pr-check
    p_pr = sub.add_parser("pr-check", add_help=False)
    p_pr.add_argument("--input", dest="pr_input", required=True)
    _add_common_subflags(p_pr)

    return parser


def main(argv: Optional[List[str]] = None) -> int:
    raw_argv = list(sys.argv[1:] if argv is None else argv)
    wants_json = "--json" in raw_argv
    parser = _build_parser()

    try:
        args = parser.parse_args(raw_argv)
    except PMUsageError as exc:
        payload = make_envelope(ok=False, errors=[exc.issue])
        _emit(payload, as_json=wants_json)
        return EXIT_USAGE

    as_json = bool(getattr(args, "as_json", False)) or wants_json

    if args.show_help or args.command in (None, "help"):
        payload = make_envelope(
            ok=True,
            data={
                "pmctl_version": PMCTL_VERSION,
                "schema_version": SCHEMA_VERSION,
                "subcomandos": SUBCOMMANDS_CATALOG,
                "codigos_erro": list(ALL_ERROR_CODES),
                "codigos_aviso": list(ALL_WARNING_CODES),
                "codigos_saida": {"ok": EXIT_OK, "dominio": EXIT_DOMAIN, "uso": EXIT_USAGE, "interno": EXIT_INTERNAL},
            },
        )
        _emit(payload, as_json=as_json or args.command == "help")
        return EXIT_OK

    try:
        cmd = args.command
        if cmd == "version":
            _emit(make_envelope(True, {"pmctl_version": PMCTL_VERSION, "schema_version": SCHEMA_VERSION}), as_json)
            return EXIT_OK

        if cmd == "schema":
            _emit(make_envelope(True, get_schema_bundle(args.entidade)), as_json)
            return EXIT_OK

        root = find_pm_root(args.root)

        if cmd == "validate":
            ok, data, errs, warns = validate_project(root, agora=args.agora)
        elif cmd == "apply":
            achados_p = Path(args.achados) if args.achados else None
            ok, data, errs, warns = apply_patch(
                root,
                Path(args.patch),
                commit=args.commit,
                efetivo_em_override=args.efetivo_em,
                achados_path=achados_p,
                agora=args.agora,
            )
        elif cmd == "check-events":
            if args.install_hook or args.uninstall_hook:
                ok, data, errs, warns = manage_precommit_hook(root, uninstall=args.uninstall_hook)
            else:
                ok, data, errs, warns = check_events(
                    root,
                    base_ref=args.base_ref,
                    staged=args.staged,
                    worktree=args.worktree,
                )
        elif cmd == "calc":
            sub_cmd = getattr(args, "calc_cmd", None)
            if sub_cmd == "pert":
                ok, data, errs, warns = calc_pert(root)
            elif sub_cmd == "rice-wsjf":
                ok, data, errs, warns = calc_rice_wsjf(root, tipo_filtro=args.tipo_filtro)
            elif sub_cmd == "confidence":
                ok, data, errs, warns = calc_confidence(load_json_strict(Path(args.input_file)))
            elif sub_cmd == "render-report":
                tpl = Path(args.template_file) if args.template_file else None
                ok, data, errs, warns = render_report(root, template_path=tpl, list_keys_only=args.chaves, agora=args.agora)
                if ok and args.out_file and "renderizado" in data:
                    out_p = Path(args.out_file)
                    eventos_dir = (root / "pm" / "eventos").resolve()
                    try:
                        out_resolved = out_p.resolve()
                        in_eventos = eventos_dir in out_resolved.parents
                    except OSError:
                        in_eventos = False
                    if in_eventos and out_p.exists():
                        ok = False
                        errs = [
                            Issue(
                                E_IMMUTABLE,
                                f"Recusado sobrescrever evento imutável existente via --out: '{out_p}'",
                                str(out_p),
                            )
                        ]
                    else:
                        out_p.parent.mkdir(parents=True, exist_ok=True)
                        out_p.write_text(data["renderizado"], encoding="utf-8")
            elif sub_cmd == "text-audit":
                ok, data, errs, warns = text_audit(root, Path(args.arquivo), args.tipo_texto, agora=args.agora)
            else:
                raise PMUsageError("Subcomando de calc obrigatório: pert | rice-wsjf | confidence | render-report | text-audit", "calc")
        elif cmd == "plan":
            ok, data, errs, warns = run_plan(root, agora=args.agora)
        elif cmd == "forecast":
            ok, data, errs, warns = run_forecast(
                root,
                mode=args.fc_mode,
                seed=args.seed,
                agora=args.agora,
                itens_override=args.itens_override,
            )
        elif cmd == "metrics":
            if args.acao == "fechar-ciclo":
                if not (args.ciclo and args.inicio and args.fim):
                    raise PMUsageError("metrics fechar-ciclo exige --ciclo, --inicio e --fim", "metrics")
                ok, data, errs, warns = close_cycle(
                    root,
                    ciclo=args.ciclo,
                    inicio=args.inicio,
                    fim=args.fim,
                    planejado=args.planejado,
                    entregue=args.entregue,
                    bugs_abertos=args.bugs_abertos,
                    bugs_fechados=args.bugs_fechados,
                    scope_creep=args.scope_creep,
                    commit=args.commit,
                    agora=args.agora,
                )
            else:
                ok, data, errs, warns = compute_metrics(root, agora=args.agora)
        elif cmd == "next":
            inst_list = args.instalados.split(",") if args.instalados is not None else None
            ok, data, errs, warns = compute_next(
                root,
                agora=args.agora,
                check_skill=args.check_skill,
                instalados=inst_list,
            )
        elif cmd == "ingest":
            ok, data, errs, warns = ingest_csv(
                root,
                tipo=args.ing_tipo,
                mapa_path=Path(args.mapa),
                csv_path=Path(args.arquivo),
                commit=args.commit,
                agora=args.agora,
            )
        elif cmd in ("export", "show"):
            if args.alvo == "snapshot":
                ok, data, errs, warns = export_snapshot(root, commit=args.commit, seed=args.seed, agora=args.agora)
            elif args.alvo == "portfolio":
                ok, data, errs, warns = aggregate_portfolio(root, agora=args.agora)
            elif args.alvo == "json":
                ok, data, errs, warns = compute_metrics(root, agora=args.agora)
            else:
                ok, data, errs, warns = export_markdown(root, agora=args.agora)
        elif cmd == "import":
            ok, data, errs, warns = import_okrs(root, Path(args.caminho), commit=args.commit)
        elif cmd == "pr-check":
            ok, data, errs, warns = run_pr_check(root, Path(args.pr_input))
        else:
            raise PMUsageError(f"Subcomando desconhecido: {cmd}", "/")

        payload = make_envelope(ok=ok, data=data, errors=errs, warnings=warns)
        _emit(payload, as_json=as_json)
        return EXIT_OK if ok else EXIT_DOMAIN

    except PMUsageError as exc:
        _emit(make_envelope(False, errors=[exc.issue]), as_json=as_json)
        return EXIT_USAGE
    except PMDomainError as exc:
        _emit(make_envelope(False, errors=[exc.issue]), as_json=as_json)
        return EXIT_DOMAIN
    except Exception as exc:  # pragma: no cover
        _emit(make_envelope(False, errors=[Issue(E_INTERNAL, f"Erro interno inesperado: {exc}", "/")]), as_json=as_json)
        return EXIT_INTERNAL
