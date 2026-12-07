"""Testes completos da Fase F0: fundação, subconjunto JSON Schema 2020-12, teste diferencial por mutação,
ponte SDD, CSVs ordenáveis, envelope CLI em erros de uso e paridade de catálogo."""
from __future__ import annotations

import copy
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any, Dict, List, Tuple

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = REPO_ROOT / "scripts"
PMCTL = SCRIPTS_DIR / "pmctl.py"
VALID_SCENARIO = REPO_ROOT / "evals" / "cenario-referencia" / "valido"

sys.path.insert(0, str(SCRIPTS_DIR))

from pmctl_lib.errors import (  # noqa: E402
    ALL_ERROR_CODES,
    ALL_WARNING_CODES,
    E_CYCLE,
    E_DATE_ORDER,
    E_DRIFT,
    E_DUP,
    E_OMP_ORDER,
    E_REF,
    E_SCHEMA,
    E_SCHEMA_UNSUPPORTED,
    E_TRANSITION,
    E_USAGE,
    E_VERSION,
    EXIT_DOMAIN,
    EXIT_OK,
    EXIT_USAGE,
    W_CSV_DUP_IDENTICA,
    PMDomainError,
)
from pmctl_lib.io_utils import parse_iso_datetime  # noqa: E402
from pmctl_lib.schema import ENTITY_SCHEMA_MAP, assert_supported_schema, load_schema, validate_instance  # noqa: E402
from pmctl_lib.sdd_bridge import parse_incremento_yaml, resolve_sdd_increment  # noqa: E402


def run_pmctl(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(PMCTL), *args],
        capture_output=True,
        text=True,
        check=False,
    )


def _valid_sample_by_entity() -> Dict[str, Any]:
    return {
        "projeto": json.loads((VALID_SCENARIO / "pm/estado/projeto.json").read_text(encoding="utf-8")),
        "regras": json.loads((VALID_SCENARIO / "pm/regras.json").read_text(encoding="utf-8")),
        "okrs": json.loads((VALID_SCENARIO / "pm/estado/okrs.json").read_text(encoding="utf-8")),
        "okrs-externos": {
            **json.loads((VALID_SCENARIO / "pm/estado/okrs.json").read_text(encoding="utf-8")),
            "schema_version": "1.2",
            "origem": "externo",
            "campo_extra_futuro": True,
        },
        "backlog": json.loads((VALID_SCENARIO / "pm/estado/backlog/US-001.json").read_text(encoding="utf-8")),
        "raid": json.loads((VALID_SCENARIO / "pm/estado/raid/R-001.json").read_text(encoding="utf-8")),
        "snapshot": {
            **json.loads((VALID_SCENARIO / "pm/publicado/snapshot.json").read_text(encoding="utf-8")),
            "schema_version": "1.3",
            "campo_extra_futuro": "ok",
        },
        "achados": {
            "schema_version": "1.0",
            "agente": "cz-pm-auditor",
            "ficha": "auditor-escopo",
            "alvo": "pm/.staging/escopo.md",
            "veredito": "APROVADO",
            "achados": [],
            "resumo": "Sem achados bloqueantes.",
        },
        "patch": {
            "schema_version": "1.0",
            "origem": "ata",
            "efetivo_em": "2026-10-15T12:00:00Z",
            "operacoes": [
                {
                    "op": "update_fields",
                    "entidade": "backlog",
                    "id": "US-002",
                    "efetivo_em": "2026-10-14T15:00:00Z",
                    "esperado": {"status": "em_progresso"},
                    "dados": {"status": "concluido"},
                }
            ],
        },
        "gabarito": {
            "schema_version": "1.0",
            "ficha": "auditor-escopo",
            "agente": "cz-pm-auditor",
            "regra_casamento": "ref_normalizada_e_categoria",
            "meta_deteccao_p0_p1": 0.9,
            "teto_falso_positivo_p0_p1": 0.1,
            "casos": [
                {
                    "caso_id": "CASO-001",
                    "alvo": "evals/casos/escopo-01.md",
                    "limpo": False,
                    "conjunto": "dev",
                    "defeitos": [
                        {
                            "defeito_id": "DEF-001",
                            "ref": "US-003",
                            "categoria": "GOLD_PLATING",
                            "severidade_esperada": "P1",
                        }
                    ],
                },
                {
                    "caso_id": "CASO-002",
                    "alvo": "evals/casos/escopo-limpo-01.md",
                    "limpo": True,
                    "conjunto": "reservado",
                    "defeitos": [],
                },
            ],
        },
        "itens-csv": {
            "id": "11111111-1111-4111-8111-111111111101",
            "item_id": "US-001",
            "de": "backlog",
            "para": "em_progresso",
            "efetivo_em": "2026-10-05T10:00:00Z",
            "registrado_em": "2026-10-05T10:05:00Z",
            "origem": "ata",
        },
        "ciclos-csv": {
            "id": "22222222-2222-4222-8222-222222222201",
            "ciclo": "2026-C01",
            "inicio": "2026-09-14",
            "fim": "2026-09-27",
            "planejado": 4,
            "entregue": 4,
            "bugs_abertos": 2,
            "bugs_fechados": 2,
            "scope_creep": 0,
        },
    }


def _generate_mutations(schema: Dict[str, Any], valid_doc: Dict[str, Any]) -> List[Tuple[str, Any]]:
    mutations: List[Tuple[str, Any]] = [("valido", copy.deepcopy(valid_doc))]
    # 1. Remover cada campo obrigatório
    for req in schema.get("required", []):
        m = copy.deepcopy(valid_doc)
        m.pop(req, None)
        mutations.append((f"sem_obrigatorio:{req}", m))

    # 2. Propriedade extra (quando additionalProperties=false ou true)
    m_extra = copy.deepcopy(valid_doc)
    m_extra["__campo_extra_mutacao__"] = 123
    mutations.append(("campo_extra", m_extra))

    # 3. Para cada propriedade presente: tipo errado, enum fora, pattern quebrado, format quebrado, float-int
    for prop_name, prop_schema in schema.get("properties", {}).items():
        if prop_name not in valid_doc:
            continue
        p_type = prop_schema.get("type")
        types = p_type if isinstance(p_type, list) else ([p_type] if p_type else [])
        if types:
            wrong_val: Any = {"_tipo_errado": True} if "object" not in types else ["_tipo_errado"]
            m_type = copy.deepcopy(valid_doc)
            m_type[prop_name] = wrong_val
            mutations.append((f"tipo_errado:{prop_name}", m_type))
        if "enum" in prop_schema:
            m_enum = copy.deepcopy(valid_doc)
            m_enum[prop_name] = "__FORA_DO_ENUM__"
            mutations.append((f"enum_invalido:{prop_name}", m_enum))
        if "pattern" in prop_schema:
            m_pat = copy.deepcopy(valid_doc)
            m_pat[prop_name] = "!!!PADRAO_QUEBRADO!!!"
            mutations.append((f"pattern_invalido:{prop_name}", m_pat))
        if prop_schema.get("format") in ("date", "date-time", "uuid"):
            m_fmt = copy.deepcopy(valid_doc)
            m_fmt[prop_name] = "nao-e-formato-valido"
            mutations.append((f"format_invalido:{prop_name}", m_fmt))
        if "integer" in types and isinstance(valid_doc[prop_name], int) and not isinstance(valid_doc[prop_name], bool):
            m_flt = copy.deepcopy(valid_doc)
            m_flt[prop_name] = float(valid_doc[prop_name])
            mutations.append((f"float_inteiro:{prop_name}", m_flt))
            m_non_int = copy.deepcopy(valid_doc)
            m_non_int[prop_name] = float(valid_doc[prop_name]) + 0.5
            mutations.append((f"float_nao_inteiro:{prop_name}", m_non_int))
    return mutations


class TestF0Foundation(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp_root = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _copy_valid_scenario(self, name: str) -> Path:
        dest = self.tmp_root / name
        if dest.exists():
            shutil.rmtree(dest)
        shutil.copytree(VALID_SCENARIO, dest)
        return dest

    def test_valid_scenario_passes_cli_validate(self) -> None:
        proc = run_pmctl("validate", "--root", str(VALID_SCENARIO), "--agora", "2026-10-16T00:00:00Z", "--json")
        self.assertEqual(proc.returncode, EXIT_OK, proc.stdout + proc.stderr)
        self.assertEqual(proc.stderr, "")
        env = json.loads(proc.stdout)
        self.assertTrue(env["ok"])
        self.assertEqual(env["errors"], [])
        self.assertEqual(env["data"]["backlog_itens"], 6)
        self.assertEqual(env["data"]["raid_itens"], 3)
        self.assertEqual(env["data"]["krs"], 2)

    def test_cli_flags_before_subcommand_and_json_usage_errors(self) -> None:
        # Flags antes do subcomando não são sobrescritas pelo subparser
        proc = run_pmctl("--json", "--root", str(VALID_SCENARIO), "--agora", "2026-10-16T00:00:00Z", "validate")
        self.assertEqual(proc.returncode, EXIT_OK, proc.stdout)
        self.assertTrue(json.loads(proc.stdout)["ok"])

        # Erro de argumento desconhecido com --json devolve envelope JSON + código 2 + stderr vazio
        proc_bad = run_pmctl("validate", "--flag-inexistente", "--json")
        self.assertEqual(proc_bad.returncode, EXIT_USAGE)
        self.assertEqual(proc_bad.stderr, "")
        env = json.loads(proc_bad.stdout)
        self.assertFalse(env["ok"])
        self.assertEqual({e["code"] for e in env["errors"]}, {E_USAGE})

        # --agora malformado é erro de uso (E_USAGE, saída 2)
        proc_dt = run_pmctl("validate", "--root", str(VALID_SCENARIO), "--agora", "data-invalida", "--json")
        self.assertEqual(proc_dt.returncode, EXIT_USAGE)
        self.assertEqual({e["code"] for e in json.loads(proc_dt.stdout)["errors"]}, {E_USAGE})

    def test_version_help_and_all_schemas(self) -> None:
        p_ver = run_pmctl("version", "--json")
        self.assertEqual(p_ver.returncode, EXIT_OK)
        self.assertEqual(json.loads(p_ver.stdout)["data"]["schema_version"], "1.0")

        p_help = run_pmctl("help", "--json")
        self.assertEqual(p_help.returncode, EXIT_OK)
        hlp = json.loads(p_help.stdout)["data"]
        self.assertEqual(len(hlp["subcomandos"]), 15)
        self.assertEqual(set(hlp["codigos_erro"]), set(ALL_ERROR_CODES))
        self.assertEqual(set(hlp["codigos_aviso"]), set(ALL_WARNING_CODES))

        for entidade in ENTITY_SCHEMA_MAP:
            with self.subTest(entidade=entidade):
                p_sch = run_pmctl("schema", entidade, "--json")
                self.assertEqual(p_sch.returncode, EXIT_OK)
                data = json.loads(p_sch.stdout)["data"]
                self.assertIn("json_schema", data)
                self.assertIn("regras_semanticas", data)

    def test_rejects_unsupported_schema_keyword(self) -> None:
        bad_schema = {"type": "object", "oneOf": [{"required": ["a"]}, {"required": ["b"]}]}
        with self.assertRaises(PMDomainError) as ctx:
            assert_supported_schema(bad_schema)
        self.assertEqual(ctx.exception.issue.code, E_SCHEMA_UNSUPPORTED)

    def test_parse_iso_datetime_fractional_digits_py39_compat(self) -> None:
        for sample in (
            "2026-10-15T12:00:00Z",
            "2026-10-15T12:00:00.5Z",
            "2026-10-15T12:00:00.123Z",
            "2026-10-15T12:00:00.123456-03:00",
        ):
            with self.subTest(sample=sample):
                dt = parse_iso_datetime(sample)
                self.assertIsNotNone(dt.tzinfo)

    def test_sdd_bridge_scalar_reader_and_resolution(self) -> None:
        # 1. Fixture real arquivado
        inc, warns = resolve_sdd_increment(VALID_SCENARIO, "alerta-spo2")
        self.assertIsNotNone(inc)
        assert inc is not None
        self.assertEqual(inc["status"], "consolidado")
        self.assertEqual(inc["pm_status_sugerido"], "concluido")
        self.assertEqual(inc["localizacao"], "historico")
        self.assertEqual(inc["data_fechamento"], "2026-09-25")
        self.assertEqual(warns, [])

        # 2. Fixture real ativo
        inc2, _ = resolve_sdd_increment(VALID_SCENARIO, "painel-sinais-24h")
        self.assertIsNotNone(inc2)
        assert inc2 is not None
        self.assertEqual(inc2["status"], "em_execucao")
        self.assertEqual(inc2["localizacao"], "incrementos")

        # 3. Mesmo slug simultaneamente em incrementos e historico -> E_REF
        proj = self._copy_valid_scenario("sdd_duplo")
        dup_dir = proj / "sdd" / "incrementos" / "alerta-spo2"
        dup_dir.mkdir(parents=True)
        shutil.copy(
            proj / "sdd" / "historico" / "2026-09-25-alerta-spo2" / "incremento.yaml",
            dup_dir / "incremento.yaml",
        )
        res = run_pmctl("validate", "--root", str(proj), "--agora", "2026-10-16T00:00:00Z", "--json")
        self.assertEqual(res.returncode, EXIT_DOMAIN)
        self.assertEqual({e["code"] for e in json.loads(res.stdout)["errors"]}, {E_REF})

        # 4. incremento.yaml sem campo obrigatório -> E_SCHEMA
        bad_yaml = self.tmp_root / "bad_incremento.yaml"
        bad_yaml.write_text("id: teste\nrigor: small\n", encoding="utf-8")
        with self.assertRaises(PMDomainError) as ctx:
            parse_incremento_yaml(bad_yaml)
        self.assertEqual(ctx.exception.issue.code, E_SCHEMA)

    def test_broken_fixtures_exact_error_codes_with_subtests(self) -> None:
        scenarios = []

        # 1. E_VERSION
        def _mut_version(proj: Path) -> None:
            p = proj / "pm/estado/projeto.json"
            d = json.loads(p.read_text(encoding="utf-8"))
            d["schema_version"] = "2.0"
            p.write_text(json.dumps(d), encoding="utf-8")
        scenarios.append(("version_2", _mut_version, "2026-10-16T00:00:00Z", {E_VERSION}))

        # 2. E_DUP (chave JSON duplicada)
        def _mut_dup_key(proj: Path) -> None:
            p = proj / "pm/estado/backlog/US-004.json"
            raw = p.read_text(encoding="utf-8")
            p.write_text(raw.replace('"titulo":', '"titulo": "dup", "titulo":', 1), encoding="utf-8")
        scenarios.append(("dup_json_key", _mut_dup_key, "2026-10-16T00:00:00Z", {E_DUP}))

        # 3. E_DUP (okrs.json + okrs.externos.json juntos)
        def _mut_dup_okrs(proj: Path) -> None:
            d = json.loads((proj / "pm/estado/okrs.json").read_text(encoding="utf-8"))
            d["origem"] = "externo"
            (proj / "pm/estado/okrs.externos.json").write_text(json.dumps(d), encoding="utf-8")
        scenarios.append(("dup_okrs_files", _mut_dup_okrs, "2026-10-16T00:00:00Z", {E_DUP}))

        # 4. E_SCHEMA (campo extra proibido)
        def _mut_extra(proj: Path) -> None:
            p = proj / "pm/estado/backlog/US-004.json"
            d = json.loads(p.read_text(encoding="utf-8"))
            d["campo_proibido"] = 1
            p.write_text(json.dumps(d), encoding="utf-8")
        scenarios.append(("extra_field", _mut_extra, "2026-10-16T00:00:00Z", {E_SCHEMA}))

        # 5. E_OMP_ORDER (O > M)
        def _mut_omp(proj: Path) -> None:
            p = proj / "pm/estado/backlog/US-004.json"
            d = json.loads(p.read_text(encoding="utf-8"))
            d["estimativa"]["o"] = 9
            p.write_text(json.dumps(d), encoding="utf-8")
        scenarios.append(("omp_order", _mut_omp, "2026-10-16T00:00:00Z", {E_OMP_ORDER}))

        # 6. E_REF (dependência inexistente)
        def _mut_ref(proj: Path) -> None:
            p = proj / "pm/estado/backlog/US-004.json"
            d = json.loads(p.read_text(encoding="utf-8"))
            d["dependencias"] = ["US-999"]
            p.write_text(json.dumps(d), encoding="utf-8")
        scenarios.append(("missing_dep_ref", _mut_ref, "2026-10-16T00:00:00Z", {E_REF}))

        # 7. E_CYCLE (dependência circular)
        def _mut_cycle(proj: Path) -> None:
            p = proj / "pm/estado/backlog/US-002.json"
            d = json.loads(p.read_text(encoding="utf-8"))
            d["dependencias"].append("US-004")
            p.write_text(json.dumps(d), encoding="utf-8")
        scenarios.append(("dep_cycle", _mut_cycle, "2026-10-16T00:00:00Z", {E_CYCLE}))

        # 8. E_DRIFT (status JSON != último status no CSV)
        def _mut_drift(proj: Path) -> None:
            p = proj / "pm/estado/backlog/US-002.json"
            d = json.loads(p.read_text(encoding="utf-8"))
            d["status"] = "concluido"
            p.write_text(json.dumps(d), encoding="utf-8")
        scenarios.append(("status_drift", _mut_drift, "2026-10-16T00:00:00Z", {E_DRIFT}))

        # 9. E_DATE_ORDER (efetivo_em > registrado_em)
        def _mut_efetivo_gt_reg(proj: Path) -> None:
            p = proj / "pm/metricas/itens.csv"
            lines = p.read_text(encoding="utf-8").splitlines()
            lines[-1] = "11111111-1111-4111-8111-111111111109,BUG-001,backlog,em_progresso,2026-10-14T12:00:00Z,2026-10-14T11:00:00Z,ata"
            p.write_text("\n".join(lines) + "\n", encoding="utf-8")
        scenarios.append(("efetivo_gt_registrado", _mut_efetivo_gt_reg, "2026-10-16T00:00:00Z", {E_DATE_ORDER}))

        # 9b. E_DATE_ORDER (efetivo_em no futuro em relação a --agora)
        scenarios.append(("efetivo_no_futuro", lambda _proj: None, "2026-10-01T00:00:00Z", {E_DATE_ORDER}))

        # 10. E_TRANSITION (cadeia de transição quebrada / proibida)
        def _mut_transition(proj: Path) -> None:
            p = proj / "pm/metricas/itens.csv"
            with p.open("a", encoding="utf-8") as h:
                h.write("11111111-1111-4111-8111-111111111199,US-004,backlog,concluido,2026-10-10T10:00:00Z,2026-10-10T10:00:00Z,ata\n")
            u4 = proj / "pm/estado/backlog/US-004.json"
            d = json.loads(u4.read_text(encoding="utf-8"))
            d["status"] = "concluido"
            u4.write_text(json.dumps(d), encoding="utf-8")
        scenarios.append(("forbidden_transition", _mut_transition, "2026-10-16T00:00:00Z", {E_TRANSITION}))

        for label, mutator, agora, expected_codes in scenarios:
            with self.subTest(case=label):
                proj = self._copy_valid_scenario(f"mut_{label}")
                mutator(proj)
                res = run_pmctl("validate", "--root", str(proj), "--agora", agora, "--json")
                self.assertEqual(res.returncode, EXIT_DOMAIN, f"{label}: {res.stdout}")
                codes = {e["code"] for e in json.loads(res.stdout)["errors"]}
                self.assertEqual(codes, expected_codes, f"{label}: {json.loads(res.stdout)['errors']}")

    def test_csv_order_independence_and_merge_union_dedup(self) -> None:
        proj = self._copy_valid_scenario("csv_order")
        csv_path = proj / "pm/metricas/itens.csv"
        lines = csv_path.read_text(encoding="utf-8").splitlines()
        header, body = lines[0], lines[1:]
        # Inverte a ordem inteira das linhas e duplica uma linha idêntica (simulando merge=union)
        shuffled = [header] + list(reversed(body)) + [body[0]]
        csv_path.write_text("\n".join(shuffled) + "\n", encoding="utf-8")
        res = run_pmctl("validate", "--root", str(proj), "--agora", "2026-10-16T00:00:00Z", "--json")
        self.assertEqual(res.returncode, EXIT_OK, res.stdout)
        env = json.loads(res.stdout)
        self.assertEqual({w["code"] for w in env["warnings"]}, {W_CSV_DUP_IDENTICA})

    def test_snapshot_forward_compatibility_1x_and_extra_fields(self) -> None:
        proj = self._copy_valid_scenario("snap_1x")
        sp = proj / "pm/publicado/snapshot.json"
        snap = json.loads(sp.read_text(encoding="utf-8"))
        snap["schema_version"] = "1.4"
        snap["novo_campo_opcional_v14"] = {"ativo": True}
        sp.write_text(json.dumps(snap), encoding="utf-8")
        res = run_pmctl("validate", "--root", str(proj), "--agora", "2026-10-16T00:00:00Z", "--json")
        self.assertEqual(res.returncode, EXIT_OK, res.stdout)

    def test_differential_mutations_against_jsonschema_library(self) -> None:
        try:
            from jsonschema import Draft202012Validator, FormatChecker  # type: ignore
        except ImportError:
            if os.environ.get("PM_REQUIRE_JSONSCHEMA_DIFF") == "1":
                self.fail("jsonschema é obrigatório quando PM_REQUIRE_JSONSCHEMA_DIFF=1")
            self.skipTest("jsonschema não instalado neste ambiente")
            return

        fc = FormatChecker()
        dt_validator = Draft202012Validator({"type": "string", "format": "date-time"}, format_checker=fc)
        date_time_enforced = len(list(dt_validator.iter_errors("nao-e-data"))) > 0
        if os.environ.get("PM_REQUIRE_JSONSCHEMA_DIFF") == "1":
            self.assertTrue(
                date_time_enforced,
                "FormatChecker do jsonschema ignorou 'date-time' — instale jsonschema[format]==4.23.0",
            )

        samples = _valid_sample_by_entity()
        total_checked = 0
        for entidade, valid_doc in samples.items():
            schema = load_schema(entidade)
            Draft202012Validator.check_schema(schema)
            ref_validator = Draft202012Validator(schema, format_checker=fc)
            for mut_name, candidate in _generate_mutations(schema, valid_doc):
                if not date_time_enforced and mut_name.startswith("format_invalido:"):
                    continue
                with self.subTest(entidade=entidade, mutacao=mut_name):
                    ref_ok = len(list(ref_validator.iter_errors(candidate))) == 0
                    ours_ok = len(validate_instance(candidate, schema)) == 0
                    self.assertEqual(
                        ours_ok,
                        ref_ok,
                        f"Divergência em {entidade}/{mut_name}: ours={ours_ok}, jsonschema={ref_ok}",
                    )
                    total_checked += 1
        self.assertGreater(total_checked, 150)

    def test_error_and_warning_codes_parity_with_comum_md(self) -> None:
        comum_text = (REPO_ROOT / "prompts/_comum.md").read_text(encoding="utf-8")
        # Todos os códigos catalogados em errors.py devem existir em _comum.md
        for code in ALL_ERROR_CODES:
            self.assertIn(f"`{code}`", comum_text, f"Código de erro ausente em _comum.md: {code}")
        for code in ALL_WARNING_CODES:
            self.assertIn(f"`{code}`", comum_text, f"Código de aviso ausente em _comum.md: {code}")

        # Todos os códigos E_* e W_* referenciados em scripts/pmctl_lib/*.py devem estar no catálogo
        used_e = set()
        used_w = set()
        for py_file in (SCRIPTS_DIR / "pmctl_lib").glob("*.py"):
            src = py_file.read_text(encoding="utf-8")
            used_e.update(re.findall(r"\bE_[A-Z0-9_]+\b", src))
            used_w.update(re.findall(r"\bW_[A-Z0-9_]+\b", src))
        self.assertTrue(used_e.issubset(set(ALL_ERROR_CODES)), f"Erros não catalogados: {used_e - set(ALL_ERROR_CODES)}")
        self.assertTrue(used_w.issubset(set(ALL_WARNING_CODES)), f"Avisos não catalogados: {used_w - set(ALL_WARNING_CODES)}")

    def test_sdd_tag_parity_when_env_path_present(self) -> None:
        sdd_path_env = os.environ.get("SDD_TEMPLATE_PATH")
        if not sdd_path_env:
            self.skipTest("SDD_TEMPLATE_PATH não definido")
        sdd_comum = Path(sdd_path_env) / "_comum.md"
        self.assertTrue(sdd_comum.is_file(), f"_comum.md não encontrado em {sdd_comum}")
        pm_comum = (REPO_ROOT / "prompts/_comum.md").read_text(encoding="utf-8")
        sdd_text = sdd_comum.read_text(encoding="utf-8")
        for tag in (
            "[AMBIGUIDADE]",
            "[A CONFIRMAR]",
            "[CONFLITO]",
            "[VALIDAR COM EQUIPE]",
            "[ANTI-PADRÃO: tipo]",
            "@MANUAL-ONLY",
            "[ESPECIFICAÇÃO INVENTADA]",
            "[DEPENDÊNCIA NÃO MAPEADA]",
            "[VIABILIDADE TÉCNICA SILENCIOSA]",
            "[GOLD PLATING]",
        ):
            self.assertIn(tag, sdd_text)
            self.assertIn(tag, pm_comum)


if __name__ == "__main__":
    unittest.main()
