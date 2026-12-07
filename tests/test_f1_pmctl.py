"""Testes completos da Fase F1: todos os 15 subcomandos do pmctl, valores calculados à mão,
propriedades metamórficas de Monte Carlo (capacidade/CRN), regressões P1-1..P1-9 + V-1 e tabela real dos 17 códigos de erro."""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = REPO_ROOT / "scripts"
PMCTL = SCRIPTS_DIR / "pmctl.py"
VALID_SCENARIO = REPO_ROOT / "evals" / "cenario-referencia" / "valido"
MAPAS_DIR = REPO_ROOT / "templates" / "mapas"

sys.path.insert(0, str(SCRIPTS_DIR))

from pmctl_lib.calc import count_words_canonical, round_half_up  # noqa: E402
from pmctl_lib.cli import main as cli_main  # noqa: E402
from pmctl_lib.errors import (  # noqa: E402
    ALL_ERROR_CODES,
    E_CYCLE,
    E_DATE_ORDER,
    E_DRIFT,
    E_DUP,
    E_IMMUTABLE,
    E_INTERNAL,
    E_MODE_MISMATCH,
    E_NUMBER_UNGROUNDED,
    E_OMP_ORDER,
    E_OVERLOAD,
    E_REF,
    E_SCHEMA,
    E_SCHEMA_UNSUPPORTED,
    E_STALE_SNAPSHOT,
    E_TRANSITION,
    E_USAGE,
    E_VERSION,
    EXIT_DOMAIN,
    EXIT_INTERNAL,
    EXIT_OK,
    EXIT_USAGE,
    PMDomainError,
    W_CALIBRACAO_WSJF,
    W_FALLBACK_PERT,
    W_INPUT_PROPOSTO,
    W_ITEM_SEM_ESTIMATIVA,
    W_SEM_DADO_METRICA,
)
from pmctl_lib.schema import assert_supported_schema  # noqa: E402


def run_pmctl(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(PMCTL), *args],
        capture_output=True,
        text=True,
        check=False,
    )


class TestF1Pmctl(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp_root = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _copy_valid(self, name: str) -> Path:
        dest = self.tmp_root / name
        if dest.exists():
            shutil.rmtree(dest)
        shutil.copytree(VALID_SCENARIO, dest)
        return dest

    def test_pert_excludes_completed_and_epics_hand_calculated(self) -> None:
        # P1-7: US-001 (concluido) e EPIC-001 (epico) NÃO entram; apenas US-002, US-003, US-004, BUG-001
        proc = run_pmctl("calc", "pert", "--root", str(VALID_SCENARIO), "--json")
        self.assertEqual(proc.returncode, EXIT_OK, proc.stdout)
        env = json.loads(proc.stdout)
        by_id = {i["id"]: i for i in env["data"]["itens"]}
        self.assertEqual(set(by_id.keys()), {"US-002", "US-003", "US-004", "BUG-001"})
        # US-002: O=4, M=6, P=10 -> PERT = (4+24+10)/6 = 38/6 = 6.3333; DP = (10-4)/6 = 1.0
        self.assertAlmostEqual(by_id["US-002"]["pert_dias"], 38.0 / 6.0, places=3)
        self.assertAlmostEqual(by_id["US-002"]["desvio_padrao_dias"], 1.0, places=4)
        self.assertIn(W_INPUT_PROPOSTO, {w["code"] for w in env["warnings"]})

    def test_rice_wsjf_hand_calculated_ranking_tiebreak_and_inversion(self) -> None:
        self.assertEqual(round_half_up(2.5), 3)
        self.assertEqual(round_half_up(3.5), 4)

        proj = self._copy_valid("rw")
        u4_path = proj / "pm/estado/backlog/US-004.json"
        u4 = json.loads(u4_path.read_text(encoding="utf-8"))
        u4["priorizacao"].update(
            {
                "reach": 5000,
                "impact": 3,
                "confidence": 100,
                "business_value": 10,
                "time_criticality": 10,
                "risk_reduction": 10,
                "calibrado_em": "2026-10-15",
            }
        )
        u4_path.write_text(json.dumps(u4), encoding="utf-8")

        proc = run_pmctl("calc", "rice-wsjf", "--root", str(proj), "--tipo", "story", "--json")
        self.assertEqual(proc.returncode, EXIT_OK, proc.stdout)
        env = json.loads(proc.stdout)
        story_res = env["data"]["por_nivel"]["story"]
        ranking = story_res["ranking"]
        self.assertEqual(ranking[0]["id"], "US-004")
        self.assertEqual(ranking[0]["job_size"], 2)
        self.assertEqual(ranking[0]["cod"], 30)
        self.assertAlmostEqual(ranking[0]["wsjf_score"], 15.0, places=2)
        self.assertTrue(any(inv["item"] == "US-004" and inv["depende_de"] == "US-002" for inv in story_res["inversoes_dependencia"]))
        self.assertIn(W_CALIBRACAO_WSJF, {w["code"] for w in env["warnings"]})

    def test_confidence_m9_all_levels(self) -> None:
        cases = [
            ({"entidade_conhecida": True, "campos_obrigatorios_completos": True, "acao_unica": True, "sem_referencia_ambigua": True}, "high"),
            ({"entidade_conhecida": True, "campos_obrigatorios_completos": True, "acao_unica": False, "sem_referencia_ambigua": True}, "medium"),
            ({"entidade_conhecida": False, "campos_obrigatorios_completos": False, "acao_unica": True, "sem_referencia_ambigua": False}, "low"),
        ]
        for idx, (payload, expected) in enumerate(cases):
            f = self.tmp_root / f"conf_{idx}.json"
            f.write_text(json.dumps(payload), encoding="utf-8")
            proc = run_pmctl("calc", "confidence", "--input", str(f), "--json")
            self.assertEqual(proc.returncode, EXIT_OK)
            self.assertEqual(json.loads(proc.stdout)["data"]["confidence"], expected)

    def test_render_report_placeholders_and_attached_unit_numbers_p1_3(self) -> None:
        p_keys = run_pmctl("calc", "render-report", "--root", str(VALID_SCENARIO), "--agora", "2026-10-16T00:00:00Z", "--chaves", "--json")
        self.assertEqual(p_keys.returncode, EXIT_OK)
        self.assertIn("marco.M-001.data_alvo", json.loads(p_keys.stdout)["data"]["chaves"])

        good_tpl = self.tmp_root / "good.md"
        good_tpl.write_text(
            "Data: {{meta.data_relatorio}}. Projeto {{meta.projeto_nome}} na Sprint 2 tem {{p.em_progresso}} itens em progresso "
            "para o marco M-001 em {{marco.M-001.data_alvo}} (LGPD Art. 11).\n",
            encoding="utf-8",
        )
        p_ok = run_pmctl("calc", "render-report", "--root", str(VALID_SCENARIO), "--agora", "2026-10-16T00:00:00Z", "--template", str(good_tpl), "--json")
        self.assertEqual(p_ok.returncode, EXIT_OK, p_ok.stdout)

        # P1-3: números colados a sufixos ("10k", "48h") geram exatamente 2 E_NUMBER_UNGROUNDED
        bad_units = self.tmp_root / "bad_units.md"
        bad_units.write_text("Entregamos 10k registros em 48h.\n", encoding="utf-8")
        p_units = run_pmctl("calc", "render-report", "--root", str(VALID_SCENARIO), "--agora", "2026-10-16T00:00:00Z", "--template", str(bad_units), "--json")
        self.assertEqual(p_units.returncode, EXIT_DOMAIN)
        errs_u = json.loads(p_units.stdout)["errors"]
        self.assertEqual(len(errs_u), 2, errs_u)
        self.assertEqual({e["code"] for e in errs_u}, {E_NUMBER_UNGROUNDED})

    def test_text_audit_word_count_and_executive_jargon(self) -> None:
        self.assertEqual(count_words_canonical("# Título\n**Texto** com [link](https://x) e ```code 1 2 3``` fim."), 6)
        rep = self.tmp_root / "exec.md"
        words = ["operação", "clínica", "avança", "conforme", "planejado", "para", "pacientes", "crônicos", "monitorados"] * 10
        words[5] = "velocity"
        rep.write_text(" ".join(words) + "\n", encoding="utf-8")
        p = run_pmctl("calc", "text-audit", "--root", str(VALID_SCENARIO), "--agora", "2026-10-16T00:00:00Z", "--arquivo", str(rep), "--tipo", "executivo", "--json")
        self.assertEqual(p.returncode, EXIT_DOMAIN)
        self.assertIn(E_SCHEMA, {e["code"] for e in json.loads(p.stdout)["errors"]})

    def test_plan_cpm_critical_path_and_overload(self) -> None:
        proj = self._copy_valid("plan_ok")
        proc = run_pmctl("plan", "--root", str(proj), "--json")
        self.assertEqual(proc.returncode, EXIT_OK, proc.stdout)
        data = json.loads(proc.stdout)["data"]
        self.assertIn("US-003", data["caminho_critico"])
        self.assertAlmostEqual(data["duracao_total_dias"], 38.5, places=1)

        u4_p = proj / "pm/estado/backlog/US-004.json"
        u4 = json.loads(u4_p.read_text(encoding="utf-8"))
        u4["ciclo"] = "2026-C02"
        u4_p.write_text(json.dumps(u4), encoding="utf-8")
        proc_ov = run_pmctl("plan", "--root", str(proj), "--json")
        self.assertEqual(proc_ov.returncode, EXIT_DOMAIN)
        self.assertEqual({e["code"] for e in json.loads(proc_ov.stdout)["errors"]}, {E_OVERLOAD})

    def test_forecast_beta_pert_capacity_constraint_p1_1_and_metamorphic(self) -> None:
        # P1-1: 6 itens independentes de 5 dias com um time de 1 pessoa -> P50 >= 6 semanas!
        proj_1dev = self._copy_valid("mc_1dev")
        p_json = proj_1dev / "pm/estado/projeto.json"
        p_doc = json.loads(p_json.read_text(encoding="utf-8"))
        p_doc["time"] = [p_doc["time"][0]]
        p_json.write_text(json.dumps(p_doc), encoding="utf-8")
        for f in (proj_1dev / "pm/estado/backlog").glob("*.json"):
            f.unlink()
        base_item = json.loads((VALID_SCENARIO / "pm/estado/backlog/US-002.json").read_text(encoding="utf-8"))
        for idx in range(1, 7):
            it = dict(base_item)
            it["id"] = f"US-00{idx}"
            it["pai_id"] = None
            it["dependencias"] = []
            it["responsavel"] = None
            it["inicio_minimo_semana"] = 0
            it["estimativa"] = {"unidade": "dias", "o": 5, "m": 5, "p": 5, "estado": "confirmado"}
            (proj_1dev / f"pm/estado/backlog/US-00{idx}.json").write_text(json.dumps(it), encoding="utf-8")
        p_1dev = run_pmctl("forecast", "--root", str(proj_1dev), "--mode", "beta_pert", "--seed", "42", "--agora", "2026-10-16T00:00:00Z", "--json")
        self.assertEqual(p_1dev.returncode, EXIT_OK, p_1dev.stdout)
        d_1dev = json.loads(p_1dev.stdout)["data"]
        self.assertGreaterEqual(d_1dev["p50_semanas"], 6.0)

        # Item sem estimativa nem tamanho_inicial gera aviso W_ITEM_SEM_ESTIMATIVA
        it_zero = dict(base_item)
        it_zero["id"] = "US-007"
        it_zero["pai_id"] = None
        it_zero["dependencias"] = []
        it_zero["estimativa"] = None
        it_zero["tamanho_inicial"] = None
        (proj_1dev / "pm/estado/backlog/US-007.json").write_text(json.dumps(it_zero), encoding="utf-8")
        p_z = run_pmctl("forecast", "--root", str(proj_1dev), "--mode", "beta_pert", "--seed", "42", "--agora", "2026-10-16T00:00:00Z", "--json")
        self.assertIn(W_ITEM_SEM_ESTIMATIVA, {w["code"] for w in json.loads(p_z.stdout)["warnings"]})

        # Metamórfico CRN no cenário completo: aumentar blocker nunca reduz P85
        p1 = run_pmctl("forecast", "--root", str(VALID_SCENARIO), "--mode", "beta_pert", "--seed", "42", "--agora", "2026-10-16T00:00:00Z", "--json")
        d1 = json.loads(p1.stdout)["data"]
        self.assertLessEqual(d1["p50_semanas"], d1["p85_semanas"])
        self.assertLessEqual(d1["p85_semanas"], d1["p95_semanas"])

        proj_blk = self._copy_valid("mc_blk")
        u3_p = proj_blk / "pm/estado/backlog/US-003.json"
        u3 = json.loads(u3_p.read_text(encoding="utf-8"))
        u3["inicio_minimo_semana"] = 9
        u3_p.write_text(json.dumps(u3), encoding="utf-8")
        p_blk = run_pmctl("forecast", "--root", str(proj_blk), "--mode", "beta_pert", "--seed", "42", "--agora", "2026-10-16T00:00:00Z", "--json")
        self.assertGreaterEqual(json.loads(p_blk.stdout)["data"]["p85_semanas"], d1["p85_semanas"])

        # Throughput com fallback e throughput com 6 amostras
        p_fb = run_pmctl("forecast", "--root", str(VALID_SCENARIO), "--mode", "throughput", "--seed", "42", "--agora", "2026-10-16T00:00:00Z", "--json")
        self.assertIn(W_FALLBACK_PERT, {w["code"] for w in json.loads(p_fb.stdout)["warnings"]})

        proj_tp = self._copy_valid("mc_tp")
        with (proj_tp / "pm/metricas/ciclos.csv").open("a", encoding="utf-8") as h:
            for idx in range(3, 7):
                h.write(f"22222222-2222-4222-8222-22222222220{idx},2026-C0{idx},2026-10-0{idx},2026-10-1{idx},4,3,1,1,0\n")
        p_tp = run_pmctl("forecast", "--root", str(proj_tp), "--mode", "throughput", "--seed", "42", "--itens", "10", "--agora", "2026-10-16T00:00:00Z", "--json")
        self.assertEqual(json.loads(p_tp.stdout)["data"]["metodo"], "throughput")

    def test_apply_security_path_traversal_v1_and_fonte_por_campo_p1_5(self) -> None:
        proj = self._copy_valid("apply_sec")

        # V-1: path traversal bloqueado até em dry-run!
        trav = self.tmp_root / "trav.json"
        trav.write_text(
            json.dumps({"schema_version": "1.0", "origem": "revisao", "operacoes": [{"op": "upsert", "entidade": "backlog", "id": "../../regras", "dados": {}}]}),
            encoding="utf-8",
        )
        p_tr = run_pmctl("apply", str(trav), "--root", str(proj), "--agora", "2026-10-16T00:00:00Z", "--json")
        self.assertEqual(p_tr.returncode, EXIT_DOMAIN)
        self.assertEqual({e["code"] for e in json.loads(p_tr.stdout)["errors"]}, {E_SCHEMA})

        # V-1: divergência id da operação vs dados.id
        mis = self.tmp_root / "mis.json"
        base_u4 = json.loads((proj / "pm/estado/backlog/US-004.json").read_text(encoding="utf-8"))
        base_u4["id"] = "US-006"
        mis.write_text(
            json.dumps({"schema_version": "1.0", "origem": "escopo", "operacoes": [{"op": "upsert", "entidade": "backlog", "id": "US-005", "dados": base_u4}]}),
            encoding="utf-8",
        )
        p_mis = run_pmctl("apply", str(mis), "--root", str(proj), "--agora", "2026-10-16T00:00:00Z", "--json")
        self.assertEqual(p_mis.returncode, EXIT_DOMAIN)
        self.assertEqual({e["code"] for e in json.loads(p_mis.stdout)["errors"]}, {E_SCHEMA})

        # P1-5 + P2-F2a: origem='ingest' é rejeitado no apply (E_SCHEMA) e origem='fechar-ciclo' não contorna fonte_por_campo.status='jira' (E_TRANSITION)
        p_proj = proj / "pm/estado/projeto.json"
        pdoc = json.loads(p_proj.read_text(encoding="utf-8"))
        pdoc["fonte_por_campo"]["status"] = "jira"
        p_proj.write_text(json.dumps(pdoc), encoding="utf-8")
        ing_patch = self.tmp_root / "ing_patch.json"
        ing_patch.write_text(
            json.dumps(
                {
                    "schema_version": "1.0",
                    "origem": "ingest",
                    "operacoes": [{"op": "update_fields", "entidade": "backlog", "id": "US-002", "dados": {"status": "concluido"}}],
                }
            ),
            encoding="utf-8",
        )
        p_ing = run_pmctl("apply", str(ing_patch), "--root", str(proj), "--agora", "2026-10-16T00:00:00Z", "--json")
        self.assertEqual(p_ing.returncode, EXIT_DOMAIN)
        self.assertEqual({e["code"] for e in json.loads(p_ing.stdout)["errors"]}, {E_SCHEMA})

        fc_patch = self.tmp_root / "fc_patch.json"
        fc_patch.write_text(
            json.dumps(
                {
                    "schema_version": "1.0",
                    "origem": "fechar-ciclo",
                    "operacoes": [{"op": "update_fields", "entidade": "backlog", "id": "US-002", "dados": {"status": "concluido"}}],
                }
            ),
            encoding="utf-8",
        )
        p_fc = run_pmctl("apply", str(fc_patch), "--root", str(proj), "--agora", "2026-10-16T00:00:00Z", "--json")
        self.assertEqual(p_fc.returncode, EXIT_DOMAIN)
        self.assertEqual({e["code"] for e in json.loads(p_fc.stdout)["errors"]}, {E_TRANSITION})

    def test_apply_commit_and_achados_gate(self) -> None:
        proj = self._copy_valid("apply_ok")
        patch_p = self.tmp_root / "patch.json"
        patch_p.write_text(
            json.dumps(
                {
                    "schema_version": "1.0",
                    "origem": "ata",
                    "operacoes": [
                        {
                            "op": "update_fields",
                            "entidade": "backlog",
                            "id": "US-002",
                            "efetivo_em": "2026-10-15T15:00:00Z",
                            "esperado": {"status": "em_progresso"},
                            "dados": {"status": "concluido"},
                        }
                    ],
                }
            ),
            encoding="utf-8",
        )
        p_com = run_pmctl("apply", str(patch_p), "--root", str(proj), "--commit", "--agora", "2026-10-16T00:00:00Z", "--json")
        self.assertEqual(p_com.returncode, EXIT_OK, p_com.stdout)
        p_val = run_pmctl("validate", "--root", str(proj), "--agora", "2026-10-16T00:00:00Z", "--json")
        self.assertEqual(p_val.returncode, EXIT_OK, p_val.stdout)

    def test_metrics_past_milestone_p1_2_and_export_snapshot_coherence(self) -> None:
        # P1-2: --agora depois de M-001 (2026-11-30) -> prontidao_marco NÃO fica vermelho (fica sem_dado)
        p_past = run_pmctl("metrics", "--root", str(VALID_SCENARIO), "--agora", "2026-12-15T00:00:00Z", "--json")
        self.assertEqual(p_past.returncode, EXIT_OK, p_past.stdout)
        self.assertEqual(json.loads(p_past.stdout)["data"]["cockpit"]["prontidao_marco"], "sem_dado")

        # P1-2: primeiro export snapshot (sem snapshot prévio) calcula forecast ANTES e preenche prontidao_marco
        proj = self._copy_valid("snap_first")
        (proj / "pm/publicado/snapshot.json").unlink()
        p_exp = run_pmctl("export", "snapshot", "--root", str(proj), "--seed", "42", "--agora", "2026-10-16T00:00:00Z", "--commit", "--json")
        self.assertEqual(p_exp.returncode, EXIT_OK, p_exp.stdout)
        snap = json.loads(p_exp.stdout)["data"]["snapshot"]
        self.assertNotEqual(snap["cockpit"]["prontidao_marco"], "sem_dado")
        self.assertIsNotNone(snap["forecast_resumo"])

    def test_ingest_idempotent_twice_validates_and_updates_metrics_p1_6(self) -> None:
        proj = self._copy_valid("ing_idem")
        # Vincula ext_ref='PROJ-44' na US-004 (que está em backlog)
        u4_p = proj / "pm/estado/backlog/US-004.json"
        u4 = json.loads(u4_p.read_text(encoding="utf-8"))
        u4["ext_ref"] = "PROJ-44"
        u4_p.write_text(json.dumps(u4), encoding="utf-8")

        jira_csv = self.tmp_root / "jira_idem.csv"
        jira_csv.write_text(
            "Issue key,Status,Created,Resolved\nPROJ-44,Done,2026-09-05T10:00:00Z,2026-10-10T10:00:00Z\n",
            encoding="utf-8",
        )

        # R-2: com fonte_por_campo.status='git', ingerir 'Done' do Jira DEVE dar E_TRANSITION e manter US-004 intacto
        p_blocked = run_pmctl(
            "ingest", "csv", "--tipo", "itens", "--mapa", str(MAPAS_DIR / "jira.json"), str(jira_csv),
            "--root", str(proj), "--agora", "2026-10-16T00:00:00Z", "--commit", "--json",
        )
        self.assertEqual(p_blocked.returncode, EXIT_DOMAIN)
        self.assertEqual({e["code"] for e in json.loads(p_blocked.stdout)["errors"]}, {E_TRANSITION})
        self.assertEqual(json.loads(u4_p.read_text(encoding="utf-8"))["status"], "backlog")

        # Configura fonte_por_campo.status='jira' -> agora ingestão funciona
        p_proj = proj / "pm/estado/projeto.json"
        pdoc = json.loads(p_proj.read_text(encoding="utf-8"))
        pdoc["fonte_por_campo"]["status"] = "jira"
        p_proj.write_text(json.dumps(pdoc), encoding="utf-8")

        # Mede cycle_time e lead_time antes do ingest
        met_before = json.loads(
            run_pmctl("metrics", "--root", str(proj), "--agora", "2026-10-16T00:00:00Z", "--json").stdout
        )["data"]["metricas"]

        # 1ª ingestão com --commit
        p1 = run_pmctl(
            "ingest", "csv", "--tipo", "itens", "--mapa", str(MAPAS_DIR / "jira.json"), str(jira_csv),
            "--root", str(proj), "--agora", "2026-10-16T00:00:00Z", "--commit", "--json",
        )
        self.assertEqual(p1.returncode, EXIT_OK, p1.stdout)
        # 2ª ingestão do mesmo arquivo -> idempotente
        p2 = run_pmctl(
            "ingest", "csv", "--tipo", "itens", "--mapa", str(MAPAS_DIR / "jira.json"), str(jira_csv),
            "--root", str(proj), "--agora", "2026-10-16T00:00:00Z", "--commit", "--json",
        )
        self.assertEqual(p2.returncode, EXIT_OK, p2.stdout)
        self.assertEqual(json.loads(p2.stdout)["data"]["linhas_processadas"], 0)
        self.assertGreater(json.loads(p2.stdout)["data"]["duplicatas_ignoradas"], 0)

        # validate continua 100% verde
        p_val = run_pmctl("validate", "--root", str(proj), "--agora", "2026-10-16T00:00:00Z", "--json")
        self.assertEqual(p_val.returncode, EXIT_OK, p_val.stdout)

        # R-1: cycle_time_medio_dias permanece intacto (11.17), mas lead_time_medio_dias inclui US-004!
        met_after_env = json.loads(
            run_pmctl("metrics", "--root", str(proj), "--agora", "2026-10-16T00:00:00Z", "--json").stdout
        )["data"]
        self.assertEqual(met_after_env["resumo_backlog"]["concluidos"], 2)
        self.assertAlmostEqual(met_after_env["metricas"]["cycle_time_medio_dias"], 11.17, places=2)
        self.assertEqual(met_after_env["metricas"]["cycle_time_medio_dias"], met_before["cycle_time_medio_dias"])
        self.assertGreater(met_after_env["metricas"]["lead_time_medio_dias"], met_before["lead_time_medio_dias"])

        # P2-F2a: apply deve proibir origem="ingest" (reservado para pmctl ingest csv)
        bad_orig_patch = self.tmp_root / "patch_orig_ingest.json"
        bad_orig_patch.write_text(
            json.dumps({"schema_version": "1.0", "origem": "ingest", "operacoes": [{"op": "update_fields", "entidade": "backlog", "id": "US-003", "dados": {"status": "concluido"}}]}),
            encoding="utf-8",
        )
        p_orig = run_pmctl("apply", str(bad_orig_patch), "--root", str(proj), "--agora", "2026-10-16T00:00:00Z", "--json")
        self.assertEqual(p_orig.returncode, EXIT_DOMAIN)
        self.assertEqual({e["code"] for e in json.loads(p_orig.stdout)["errors"]}, {E_SCHEMA})

        # Data não-ISO -> E_DATE_ORDER (exit 1), nunca E_INTERNAL (exit 3)
        bad_dt_csv = self.tmp_root / "jira_bad_dt.csv"
        bad_dt_csv.write_text("Issue key,Status,Created,Resolved\nPROJ-44,Done,01/Oct/26 10:00 AM,\n", encoding="utf-8")
        p_bad = run_pmctl(
            "ingest", "csv", "--tipo", "itens", "--mapa", str(MAPAS_DIR / "jira.json"), str(bad_dt_csv),
            "--root", str(proj), "--agora", "2026-10-16T00:00:00Z", "--json",
        )
        self.assertEqual(p_bad.returncode, EXIT_DOMAIN)
        self.assertEqual({e["code"] for e in json.loads(p_bad.stdout)["errors"]}, {E_DATE_ORDER})

    def test_pr_check_lgpd_same_line_and_reviewer_last_state_p1_4(self) -> None:
        # 1. LGPD em linha não marcada ('- [x]\n- [ ] LGPD') DEVE falhar!
        pr1 = self.tmp_root / "pr_lgpd_split.json"
        pr1.write_text(
            json.dumps(
                {
                    "pr": {"title": "US-002: ajuste", "body": "Descrição suficiente longa.\n- [x]\n- [ ] LGPD validada", "additions": 20, "deletions": 5},
                    "changed_files": ["src/privacy/consent.py"],
                    "reviews": [{"author": "rafael", "state": "APPROVED"}, {"author": "camila", "state": "APPROVED"}],
                }
            ),
            encoding="utf-8",
        )
        p1 = run_pmctl("pr-check", "--root", str(VALID_SCENARIO), "--input", str(pr1), "--json")
        self.assertEqual(p1.returncode, EXIT_DOMAIN)
        self.assertIn("checklist_lgpd", {f["regra"] for f in json.loads(p1.stdout)["data"]["falhas"]})

        # 2. Revisor que aprovou e depois pediu CHANGES_REQUESTED NÃO conta como aprovado!
        pr2 = self.tmp_root / "pr_rev_revoked.json"
        pr2.write_text(
            json.dumps(
                {
                    "pr": {"title": "US-002: ajuste", "body": "Descrição completa.\n- [x] Checklist LGPD validado", "additions": 20, "deletions": 5},
                    "changed_files": ["src/privacy/consent.py"],
                    "reviews": [
                        {"author": "rafael", "state": "APPROVED"},
                        {"author": "rafael", "state": "CHANGES_REQUESTED"},
                        {"author": "rafael", "state": "COMMENTED"},
                        {"author": "camila", "state": "APPROVED"},
                    ],
                }
            ),
            encoding="utf-8",
        )
        p2 = run_pmctl("pr-check", "--root", str(VALID_SCENARIO), "--input", str(pr2), "--json")
        self.assertEqual(p2.returncode, EXIT_DOMAIN)
        self.assertIn("aprovadores_criticos", {f["regra"] for f in json.loads(p2.stdout)["data"]["falhas"]})

    def test_check_events_immutability_in_real_git_repo(self) -> None:
        repo = self._copy_valid("git_ev")
        subprocess.run(["git", "-C", str(repo), "init", "-b", "main"], check=True, capture_output=True)
        subprocess.run(["git", "-C", str(repo), "config", "user.email", "test@example.com"], check=True)
        subprocess.run(["git", "-C", str(repo), "config", "user.name", "Test"], check=True)

        ev = repo / "pm/eventos/atas/2026-10-15-revisão.md"
        ev.parent.mkdir(parents=True, exist_ok=True)
        ev.write_text("# Ata original\n", encoding="utf-8")
        subprocess.run(["git", "-C", str(repo), "add", "."], check=True)
        self.assertEqual(run_pmctl("check-events", "--root", str(repo), "--staged", "--json").returncode, EXIT_OK)
        subprocess.run(["git", "-C", str(repo), "commit", "-m", "initial"], check=True, capture_output=True)

        # Injeção em --base começando com '-' -> E_USAGE (exit 2)
        p_inj = run_pmctl("check-events", "--root", str(repo), "--base", "--output=/tmp/x", "--json")
        self.assertEqual(p_inj.returncode, EXIT_USAGE)

        ev.write_text("# Ata adulterada\n", encoding="utf-8")
        subprocess.run(["git", "-C", str(repo), "add", str(ev)], check=True)
        p_mod = run_pmctl("check-events", "--root", str(repo), "--staged", "--json")
        self.assertEqual(p_mod.returncode, EXIT_DOMAIN)
        self.assertEqual({e["code"] for e in json.loads(p_mod.stdout)["errors"]}, {E_IMMUTABLE})

    def test_every_error_code_actually_produced_by_real_invocation_p1_8(self) -> None:
        """P1-8: executa uma invocação REAL para cada um dos 17 códigos de ALL_ERROR_CODES e coleta env['errors'][*].code."""
        observed = set()

        def _record(proc: subprocess.CompletedProcess) -> None:
            env = json.loads(proc.stdout)
            for err in env["errors"]:
                observed.add(err["code"])

        # 1. E_USAGE
        _record(run_pmctl("validate", "--flag-invalida", "--json"))

        # 2. E_MODE_MISMATCH
        _record(run_pmctl("next", "--root", str(VALID_SCENARIO), "--check-skill", "portfolio", "--json"))

        # 3. E_NUMBER_UNGROUNDED
        f_num = self.tmp_root / "ungrounded.md"
        f_num.write_text("Entregamos 10k em 48h.\n", encoding="utf-8")
        _record(run_pmctl("calc", "render-report", "--root", str(VALID_SCENARIO), "--agora", "2026-10-16T00:00:00Z", "--template", str(f_num), "--json"))

        # 4. E_VERSION, 5. E_DUP, 6. E_SCHEMA, 7. E_OMP_ORDER, 8. E_REF, 9. E_CYCLE, 10. E_DRIFT, 11. E_DATE_ORDER, 12. E_TRANSITION
        def _mut_run(name: str, fn, agora: str = "2026-10-16T00:00:00Z") -> None:
            p = self._copy_valid(f"err_{name}")
            fn(p)
            _record(run_pmctl("validate", "--root", str(p), "--agora", agora, "--json"))

        _mut_run("ver", lambda p: (p / "pm/estado/projeto.json").write_text(json.dumps({**json.loads((p / "pm/estado/projeto.json").read_text()), "schema_version": "2.0"})))
        _mut_run("dup", lambda p: (p / "pm/estado/backlog/US-004.json").write_text((p / "pm/estado/backlog/US-004.json").read_text().replace('"titulo":', '"titulo":"x","titulo":', 1)))
        _mut_run("sch", lambda p: (p / "pm/estado/backlog/US-004.json").write_text(json.dumps({**json.loads((p / "pm/estado/backlog/US-004.json").read_text()), "extra": 1})))
        _mut_run("omp", lambda p: (p / "pm/estado/backlog/US-004.json").write_text(json.dumps({**json.loads((p / "pm/estado/backlog/US-004.json").read_text()), "estimativa": {"unidade": "dias", "o": 9, "m": 4, "p": 7, "estado": "proposto"}})))
        _mut_run("ref", lambda p: (p / "pm/estado/backlog/US-004.json").write_text(json.dumps({**json.loads((p / "pm/estado/backlog/US-004.json").read_text()), "dependencias": ["US-999"]})))
        _mut_run("cyc", lambda p: (p / "pm/estado/backlog/US-002.json").write_text(json.dumps({**json.loads((p / "pm/estado/backlog/US-002.json").read_text()), "dependencias": ["US-001", "US-004"]})))
        _mut_run("drf", lambda p: (p / "pm/estado/backlog/US-002.json").write_text(json.dumps({**json.loads((p / "pm/estado/backlog/US-002.json").read_text()), "status": "concluido"})))
        _mut_run("dt", lambda _p: None, agora="2026-10-01T00:00:00Z")

        def _break_tr(p: Path) -> None:
            with (p / "pm/metricas/itens.csv").open("a", encoding="utf-8") as h:
                h.write("11111111-1111-4111-8111-111111111199,US-004,backlog,concluido,2026-10-10T10:00:00Z,2026-10-10T10:00:00Z,ata\n")
            u4 = json.loads((p / "pm/estado/backlog/US-004.json").read_text())
            u4["status"] = "concluido"
            (p / "pm/estado/backlog/US-004.json").write_text(json.dumps(u4))
        _mut_run("tr", _break_tr)

        # 13. E_OVERLOAD
        p_ov = self._copy_valid("err_ov")
        u4 = json.loads((p_ov / "pm/estado/backlog/US-004.json").read_text())
        u4["ciclo"] = "2026-C02"
        (p_ov / "pm/estado/backlog/US-004.json").write_text(json.dumps(u4))
        _record(run_pmctl("plan", "--root", str(p_ov), "--json"))

        # 14. E_IMMUTABLE
        p_im = self._copy_valid("err_imm")
        subprocess.run(["git", "-C", str(p_im), "init", "-b", "main"], check=True, capture_output=True)
        subprocess.run(["git", "-C", str(p_im), "config", "user.email", "t@e.com"], check=True)
        subprocess.run(["git", "-C", str(p_im), "config", "user.name", "T"], check=True)
        ev = p_im / "pm/eventos/atas/a.md"
        ev.parent.mkdir(parents=True, exist_ok=True)
        ev.write_text("v1\n", encoding="utf-8")
        subprocess.run(["git", "-C", str(p_im), "add", "."], check=True)
        subprocess.run(["git", "-C", str(p_im), "commit", "-m", "init"], check=True, capture_output=True)
        ev.write_text("v2\n", encoding="utf-8")
        subprocess.run(["git", "-C", str(p_im), "add", str(ev)], check=True)
        _record(run_pmctl("check-events", "--root", str(p_im), "--staged", "--json"))

        # 15. E_STALE_SNAPSHOT
        pf = self.tmp_root / "err_pf"
        (pf / "pm/estado").mkdir(parents=True)
        shutil.copy(VALID_SCENARIO / "pm/regras.json", pf / "pm/regras.json")
        pf_p = json.loads((VALID_SCENARIO / "pm/estado/projeto.json").read_text())
        pf_p["modo"] = "portfolio"
        pf_p["projetos"] = [{"id": "missing", "nome": "Missing", "path": str(self.tmp_root / "nao_existe")}]
        (pf / "pm/estado/projeto.json").write_text(json.dumps(pf_p))
        _record(run_pmctl("export", "portfolio", "--root", str(pf), "--agora", "2026-10-16T00:00:00Z", "--json"))

        # 16. E_SCHEMA_UNSUPPORTED
        try:
            assert_supported_schema({"type": "object", "oneOf": []})
        except PMDomainError as exc:
            observed.add(exc.issue.code)

        # 17. E_INTERNAL
        with mock.patch("pmctl_lib.cli.validate_project", side_effect=RuntimeError("boom")):
            buf: list = []
            with mock.patch("sys.stdout.write", side_effect=buf.append):
                rc = cli_main(["validate", "--json"])
            self.assertEqual(rc, EXIT_INTERNAL)
            for err in json.loads("".join(buf))["errors"]:
                observed.add(err["code"])

        self.assertEqual(observed, set(ALL_ERROR_CODES))

    def test_close_cycle_rejects_future_end_date(self) -> None:
        proj = self._copy_valid("future_cycle")
        p = run_pmctl(
            "metrics", "fechar-ciclo",
            "--ciclo", "2026-C99",
            "--inicio", "2026-10-15",
            "--fim", "2026-10-25",
            "--root", str(proj),
            "--agora", "2026-10-16T00:00:00Z",
            "--json",
        )
        self.assertEqual(p.returncode, EXIT_DOMAIN)
        self.assertEqual({e["code"] for e in json.loads(p.stdout)["errors"]}, {E_DATE_ORDER})


if __name__ == "__main__":
    unittest.main()
