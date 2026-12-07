"""Testes automatizados da Fase F4 — OKRs, Portfólio 4-Projetos, SPOF, 13 Comandos e Benchmarks F4."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PMCTL = ROOT / "scripts" / "pmctl.py"
INSTALL_SH = ROOT / "install.sh"
REGRAS_DEFAULT = ROOT / "templates" / "regras.default.json"
CENARIO_VALIDO = ROOT / "evals" / "cenario-referencia" / "valido"

sys.path.insert(0, str(ROOT / "scripts"))
from pmctl_lib.schema import load_schema, validate_instance  # noqa: E402


def _run(cmd, cwd=None):
    return subprocess.run(
        cmd,
        cwd=str(cwd or ROOT),
        capture_output=True,
        text=True,
        check=False,
    )


def _write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def _make_snapshot(
    projeto_id: str,
    projeto_nome: str,
    gerado_em: str,
    *,
    schema_version: str = "1.0",
    saude_geral: str = "verde",
    kr_pct: float = 80.0,
    kr_status: str = "ativo",
    blockers: list | None = None,
    alocacoes: list | None = None,
    cadencia_dias: int = 14,
) -> dict:
    return {
        "schema_version": schema_version,
        "projeto_id": projeto_id,
        "projeto_nome": projeto_nome,
        "trilha": "squad",
        "gerado_em": gerado_em,
        "cadencia_dias": cadencia_dias,
        "saude_geral": saude_geral,
        "cockpit": {
            "fluxo_eficiencia": saude_geral if saude_geral != "sem_dado" else "sem_dado",
            "qualidade": "verde",
            "dependencias_externas": "verde",
            "escopo_entregas": "verde",
            "prontidao_marco": saude_geral if saude_geral != "sem_dado" else "sem_dado",
        },
        "okrs_resumo": [
            {"kr_id": "O1.KR1", "progresso_pct": kr_pct, "status": kr_status}
        ],
        "forecast_resumo": {
            "metodo": "beta_pert",
            "p50_semanas": 4.0,
            "p85_semanas": 5.5,
            "p95_semanas": 6.5,
            "seed": 42,
        },
        "blockers_ativos": blockers or [],
        "alocacoes_pessoas": alocacoes or [],
    }


class TestF4OkrsAndPortfolio(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_four_project_portfolio_deterministic_colors_stale_incompatible_and_spof(self) -> None:
        """Critério oficial da F4: 4 projetos (verde, vermelho, stale->sem_dado, 2.0->incompativel) + SPOF."""
        pf_root = self.tmp / "portfolio-central"
        proj_verde = self.tmp / "proj-agrosensor"
        proj_vermelho = self.tmp / "proj-pulsecare"
        proj_stale = self.tmp / "proj-faturafacil"
        proj_incomp = self.tmp / "proj-portofrio"

        # 1) Projeto verde (com pessoa_ref 'camila' compartilhada)
        _write_json(
            proj_verde / "pm" / "publicado" / "snapshot.json",
            _make_snapshot(
                "agrosensor",
                "AgroSensor",
                "2026-10-18T10:00:00Z",
                saude_geral="verde",
                kr_pct=65.0,
                alocacoes=[
                    {
                        "pessoa_id": "camila",
                        "pessoa_ref": "camila",
                        "nome": "Camila Souza",
                        "papel": "Tech Lead",
                        "critico": True,
                    }
                ],
            ),
        )

        # 2) Projeto vermelho (blocker ativo sem dono + mesma pessoa_ref 'camila' -> SPOF)
        _write_json(
            proj_vermelho / "pm" / "publicado" / "snapshot.json",
            _make_snapshot(
                "pulsecare",
                "PulseCare",
                "2026-10-19T12:00:00Z",
                saude_geral="vermelho",
                kr_pct=50.0,
                blockers=[
                    {
                        "id": "I-001",
                        "titulo": "RIPD pendente de assinatura",
                        "dono": None,
                        "tem_plano": False,
                    }
                ],
                alocacoes=[
                    {
                        "pessoa_id": "camila-pc",
                        "pessoa_ref": "camila",
                        "nome": "Camila Souza",
                        "papel": "Backend",
                        "critico": True,
                    }
                ],
            ),
        )

        # 3) Projeto com snapshot velho (2026-09-25 -> 25 dias > limite 14 -> E_STALE_SNAPSHOT + sem_dado)
        _write_json(
            proj_stale / "pm" / "publicado" / "snapshot.json",
            _make_snapshot(
                "faturafacil",
                "FaturaFácil",
                "2026-09-25T10:00:00Z",
                saude_geral="verde",
                kr_pct=95.0,
                cadencia_dias=14,
            ),
        )

        # 4) Projeto com schema_version 2.0 -> E_VERSION + incompativel
        _write_json(
            proj_incomp / "pm" / "publicado" / "snapshot.json",
            _make_snapshot(
                "portofrio",
                "PortoFrio",
                "2026-10-19T10:00:00Z",
                schema_version="2.0",
                saude_geral="verde",
                kr_pct=90.0,
            ),
        )

        # Configura repositório central de portfólio
        (pf_root / "pm").mkdir(parents=True, exist_ok=True)
        shutil.copy2(REGRAS_DEFAULT, pf_root / "pm" / "regras.json")
        _write_json(
            pf_root / "pm" / "estado" / "projeto.json",
            {
                "schema_version": "1.0",
                "id": "portfolio-vidaplena",
                "nome": "Portfólio Digital VidaPlena",
                "modo": "portfolio",
                "trilha": "programa",
                "fuso_horario": "America/Sao_Paulo",
                "cadencia": {"tipo": "semanal", "duracao_dias": 7},
                "criado_em": "2026-10-01T09:00:00Z",
                "gatilhos": {
                    "dados_pessoais": False,
                    "prazo_regulatorio": False,
                    "dependencia_externa": False,
                },
                "fonte_por_campo": {"status": "git"},
                "time": [
                    {
                        "id": "beatriz",
                        "nome": "Beatriz Alves",
                        "papel": "Diretora de Portfólio",
                        "capacidade_nominal_horas_ciclo": 40,
                        "pessoa_ref": "beatriz",
                    }
                ],
                "stakeholders": [{"nome": "Diretoria", "papel": "Sponsor", "tipo": "executivo"}],
                "marcos": [],
                "projetos": [
                    {"id": "agrosensor", "nome": "AgroSensor", "path": str(proj_verde)},
                    {"id": "pulsecare", "nome": "PulseCare", "path": str(proj_vermelho)},
                    {"id": "faturafacil", "nome": "FaturaFácil", "path": str(proj_stale)},
                    {"id": "portofrio", "nome": "PortoFrio", "path": str(proj_incomp)},
                ],
            },
        )
        _write_json(
            pf_root / "pm" / "estado" / "okrs.json",
            {
                "schema_version": "1.0",
                "ciclo": "2026-Q4",
                "inicio": "2026-10-01",
                "fim": "2026-12-31",
                "origem": "local",
                "objetivos": [
                    {
                        "id": "O1",
                        "titulo": "Aumentar previsibilidade do portfólio",
                        "responsavel": "beatriz",
                        "key_results": [
                            {
                                "id": "O1.KR1",
                                "descricao": "Manter 100% dos snapshots frescos",
                                "metrica": "snapshots_frescos_pct",
                                "baseline": 50,
                                "meta": 100,
                                "atual": 50,
                                "unidade": "%",
                                "prazo": "2026-12-20",
                                "dono": "beatriz",
                                "tipo_medida": "outcome",
                                "status": "ativo",
                            }
                        ],
                    }
                ],
            },
        )

        # Validação do próprio portfólio e guarda de skill
        r_val = _run([sys.executable, str(PMCTL), "validate", "--root", str(pf_root), "--json"])
        self.assertEqual(r_val.returncode, 0, r_val.stdout + r_val.stderr)

        r_guard = _run(
            [sys.executable, str(PMCTL), "next", "--root", str(pf_root), "--check-skill", "portfolio", "--json"]
        )
        self.assertEqual(r_guard.returncode, 0, r_guard.stdout)

        # Agregação determinística em 2026-10-20
        r_pf = _run(
            [
                sys.executable,
                str(PMCTL),
                "export",
                "portfolio",
                "--root",
                str(pf_root),
                "--agora",
                "2026-10-20T12:00:00Z",
                "--json",
            ]
        )
        # Retorna exit code 1 devido a E_STALE_SNAPSHOT + E_VERSION, mas entrega scorecard completo
        self.assertEqual(r_pf.returncode, 1, r_pf.stdout + r_pf.stderr)
        env = json.loads(r_pf.stdout)
        self.assertFalse(env["ok"])
        err_codes = {e["code"] for e in env["errors"]}
        self.assertIn("E_STALE_SNAPSHOT", err_codes)
        self.assertIn("E_VERSION", err_codes)

        by_id = {s["projeto_id"]: s for s in env["data"]["scorecard"]}
        self.assertEqual(by_id["agrosensor"]["status"], "verde")
        self.assertEqual(by_id["pulsecare"]["status"], "vermelho")
        self.assertEqual(by_id["faturafacil"]["status"], "sem_dado")
        self.assertEqual(by_id["portofrio"]["status"], "incompativel")

        # SPOF determinístico de 'camila' em agrosensor + pulsecare
        spofs = env["data"]["riscos_transversais_spof"]
        self.assertEqual(len(spofs), 1, spofs)
        self.assertEqual(spofs[0]["pessoa_ref"], "camila")
        self.assertEqual(spofs[0]["projetos"], ["agrosensor", "pulsecare"])

        # Reunião obrigatória e pautas ordenadas por severidade: incompativel -> vermelho -> sem_dado
        self.assertFalse(env["data"]["reuniao_dispensavel_silencio_ok"])
        pauta_ids = [p["projeto_id"] for p in env["data"]["pautas_reuniao"]]
        self.assertEqual(pauta_ids, ["portofrio", "pulsecare", "faturafacil"])

    def test_portfolio_all_green_silencio_ok_and_apply_okrs_with_achados(self) -> None:
        # 1) Portfólio 100% verde -> returncode 0, ok=True, reuniao_dispensavel_silencio_ok=True
        pf_ok = self.tmp / "pf-verde"
        p_a = self.tmp / "p-a"
        _write_json(
            p_a / "pm" / "publicado" / "snapshot.json",
            _make_snapshot("agrosensor", "AgroSensor", "2026-10-19T10:00:00Z", saude_geral="verde", kr_pct=85.0),
        )
        (pf_ok / "pm").mkdir(parents=True, exist_ok=True)
        shutil.copy2(REGRAS_DEFAULT, pf_ok / "pm" / "regras.json")
        _write_json(
            pf_ok / "pm" / "estado" / "projeto.json",
            {
                "schema_version": "1.0",
                "id": "pf-verde",
                "nome": "Portfólio Verde",
                "modo": "portfolio",
                "trilha": "programa",
                "fuso_horario": "America/Sao_Paulo",
                "cadencia": {"tipo": "semanal", "duracao_dias": 7},
                "criado_em": "2026-10-01T09:00:00Z",
                "gatilhos": {"dados_pessoais": False, "prazo_regulatorio": False, "dependencia_externa": False},
                "fonte_por_campo": {"status": "git"},
                "time": [
                    {
                        "id": "beatriz",
                        "nome": "Beatriz Alves",
                        "papel": "Diretora",
                        "capacidade_nominal_horas_ciclo": 40,
                        "pessoa_ref": "beatriz",
                    }
                ],
                "stakeholders": [{"nome": "Diretoria", "papel": "Sponsor", "tipo": "executivo"}],
                "marcos": [],
                "projetos": [{"id": "agrosensor", "nome": "AgroSensor", "path": str(p_a)}],
            },
        )
        r_green = _run(
            [
                sys.executable,
                str(PMCTL),
                "export",
                "portfolio",
                "--root",
                str(pf_ok),
                "--agora",
                "2026-10-20T12:00:00Z",
                "--json",
            ]
        )
        self.assertEqual(r_green.returncode, 0, r_green.stdout + r_green.stderr)
        eg = json.loads(r_green.stdout)
        self.assertTrue(eg["ok"])
        self.assertTrue(eg["data"]["reuniao_dispensavel_silencio_ok"])
        self.assertEqual(eg["data"]["pautas_reuniao"], [])

        # 2) pmctl apply --achados para entidade='okrs' com origem='okrs'
        proj = self.tmp / "proj-apply-okrs"
        shutil.copytree(CENARIO_VALIDO, proj)
        okrs_doc = json.loads((proj / "pm" / "estado" / "okrs.json").read_text(encoding="utf-8"))
        okrs_doc["objetivos"][0]["key_results"][0]["atual"] = 75
        patch_p = self.tmp / "patch-okrs.json"
        _write_json(
            patch_p,
            {
                "schema_version": "1.0",
                "origem": "okrs",
                "operacoes": [{"op": "upsert", "entidade": "okrs", "dados": okrs_doc}],
            },
        )
        ach_p = self.tmp / "achados-okrs.json"
        _write_json(
            ach_p,
            {
                "schema_version": "1.0",
                "agente": "cz-pm-critico",
                "ficha": "critico-okrs",
                "alvo": "pm/.staging/okrs-candidato.json",
                "veredito": "APROVADO",
                "achados": [],
                "resumo": "OKRs validados sem defeitos.",
            },
        )
        r_ap = _run(
            [
                sys.executable,
                str(PMCTL),
                "apply",
                str(patch_p),
                "--achados",
                str(ach_p),
                "--root",
                str(proj),
                "--commit",
                "--json",
            ]
        )
        self.assertEqual(r_ap.returncode, 0, r_ap.stdout + r_ap.stderr)
        r_val = _run([sys.executable, str(PMCTL), "validate", "--root", str(proj), "--json"])
        self.assertEqual(r_val.returncode, 0, r_val.stdout)

    def test_import_okrs_and_conflict_e_dup_and_portfolio_mode_guard(self) -> None:
        proj = self.tmp / "proj-okrs"
        shutil.copytree(CENARIO_VALIDO, proj)

        # Em projeto integrado, --check-skill portfolio DEVE falhar com E_MODE_MISMATCH
        r_bad = _run([sys.executable, str(PMCTL), "next", "--root", str(proj), "--check-skill", "portfolio", "--json"])
        self.assertNotEqual(r_bad.returncode, 0)
        self.assertIn("E_MODE_MISMATCH", r_bad.stdout)

        # --check-skill okrs é aceito
        r_ok = _run([sys.executable, str(PMCTL), "next", "--root", str(proj), "--check-skill", "okrs", "--json"])
        self.assertEqual(r_ok.returncode, 0, r_ok.stdout)

        # Prepara OKRs externos válidos
        ext_src = self.tmp / "okrs-portfolio.json"
        okrs_doc = json.loads((proj / "pm" / "estado" / "okrs.json").read_text(encoding="utf-8"))
        _write_json(ext_src, okrs_doc)

        # Com okrs.json local presente, import okrs DEVE rejeitar com E_DUP
        r_dup = _run([sys.executable, str(PMCTL), "import", "okrs", "--root", str(proj), str(ext_src), "--json"])
        self.assertNotEqual(r_dup.returncode, 0)
        self.assertIn("E_DUP", r_dup.stdout)

        # Removendo okrs.json local, import okrs valida datas (E_DATE_ORDER) e depois aceita dry-run/--commit
        (proj / "pm" / "estado" / "okrs.json").unlink()
        bad_dates = self.tmp / "okrs-bad-dates.json"
        bad_doc = json.loads(ext_src.read_text(encoding="utf-8"))
        bad_doc["inicio"], bad_doc["fim"] = "2026-12-31", "2026-10-01"
        _write_json(bad_dates, bad_doc)
        r_bd = _run([sys.executable, str(PMCTL), "import", "okrs", "--root", str(proj), str(bad_dates), "--json"])
        self.assertNotEqual(r_bd.returncode, 0)
        self.assertIn("E_DATE_ORDER", r_bd.stdout)

        r_dry = _run([sys.executable, str(PMCTL), "import", "okrs", "--root", str(proj), str(ext_src), "--json"])
        self.assertEqual(r_dry.returncode, 0, r_dry.stdout)
        self.assertFalse((proj / "pm" / "estado" / "okrs.externos.json").exists())

        r_com = _run(
            [sys.executable, str(PMCTL), "import", "okrs", "--root", str(proj), str(ext_src), "--commit", "--json"]
        )
        self.assertEqual(r_com.returncode, 0, r_com.stdout)
        self.assertTrue((proj / "pm" / "estado" / "okrs.externos.json").is_file())

        r_val = _run([sys.executable, str(PMCTL), "validate", "--root", str(proj), "--json"])
        self.assertEqual(r_val.returncode, 0, r_val.stdout)

    def test_installer_complete_v1_13_commands_3_agents_9_rubrics(self) -> None:
        proj_all = self.tmp / "inst_v1_all"
        proj_all.mkdir()
        p = _run(
            [
                "bash",
                str(INSTALL_SH),
                "--project",
                str(proj_all),
                "--modo",
                "todos",
                "--tools",
                "claude,codex,opencode,antigravity",
            ]
        )
        self.assertEqual(p.returncode, 0, p.stderr)

        expected_slugs = [
            "cz-pm",
            "cz-pm-setup",
            "cz-pm-okrs",
            "cz-pm-portfolio",
            "cz-pm-escopo",
            "cz-pm-priorizar",
            "cz-pm-planejar",
            "cz-pm-compliance",
            "cz-pm-ata",
            "cz-pm-status",
            "cz-pm-saude",
            "cz-pm-fechar-ciclo",
            "cz-pm-capturar",
        ]
        for slug in expected_slugs:
            self.assertTrue((proj_all / ".claude" / "skills" / slug / "SKILL.md").is_file(), slug)
            self.assertTrue((proj_all / ".agents" / "skills" / slug / "SKILL.md").is_file(), slug)
            self.assertTrue((proj_all / ".opencode" / "command" / f"{slug}.md").is_file(), slug)

        expected_fichas = [
            "auditor-escopo.md",
            "auditor-ata.md",
            "auditor-compliance.md",
            "curador-status.md",
            "curador-saude.md",
            "curador-portfolio.md",
            "critico-plano.md",
            "critico-raid.md",
            "critico-okrs.md",
        ]
        for f in expected_fichas:
            self.assertTrue((proj_all / "pm" / "prompts" / "fichas" / f).is_file(), f)

        # Modo portfolio instala 10-okrs e 11-portfolio e exclui 20-escopo
        proj_pf = self.tmp / "inst_v1_pf"
        proj_pf.mkdir()
        p2 = _run(
            ["bash", str(INSTALL_SH), "--project", str(proj_pf), "--modo", "portfolio", "--tools", "claude"]
        )
        self.assertEqual(p2.returncode, 0, p2.stderr)
        self.assertTrue((proj_pf / ".claude" / "skills" / "cz-pm-okrs" / "SKILL.md").is_file())
        self.assertTrue((proj_pf / ".claude" / "skills" / "cz-pm-portfolio" / "SKILL.md").is_file())
        self.assertFalse((proj_pf / ".claude" / "skills" / "cz-pm-escopo" / "SKILL.md").exists())

    def test_f4_benchmarks_valid_hint_free_and_readme_complete(self) -> None:
        g_schema = load_schema("gabarito")
        banned_hints = ["defeito", "plantado", "spoiler", "routewise", "inventado pelo autor"]
        for ficha in ("critico-okrs", "curador-portfolio"):
            gpath = ROOT / "evals" / "defeitos-plantados" / ficha / "gabarito.json"
            gab = json.loads(gpath.read_text(encoding="utf-8"))
            errs = validate_instance(gab, g_schema)
            self.assertEqual(errs, [], f"{ficha}: {errs}")

            dev_def = sum(len(c["defeitos"]) for c in gab["casos"] if c["conjunto"] == "dev")
            res_def = sum(len(c["defeitos"]) for c in gab["casos"] if c["conjunto"] == "reservado")
            limpos_dev = [c for c in gab["casos"] if c["limpo"] and c["conjunto"] == "dev"]
            limpos_res = [c for c in gab["casos"] if c["limpo"] and c["conjunto"] == "reservado"]
            self.assertGreaterEqual(dev_def, 10, ficha)
            self.assertGreaterEqual(res_def, 10, ficha)
            self.assertGreaterEqual(len(limpos_dev), 2, ficha)
            self.assertGreaterEqual(len(limpos_res), 2, ficha)
            self.assertGreaterEqual(len(limpos_dev) + len(limpos_res), 5, ficha)

            ficha_txt = (ROOT / "prompts" / "fichas" / f"{ficha}.md").read_text(encoding="utf-8")
            for caso in gab["casos"]:
                cpath = gpath.parent / caso["alvo"]
                self.assertTrue(cpath.is_file(), f"Ausente: {cpath}")
                low = cpath.read_text(encoding="utf-8").lower()
                for hint in banned_hints:
                    self.assertNotIn(hint, low, f"Possível hint '{hint}' em {cpath}")
                for d in caso["defeitos"]:
                    self.assertIn(d["categoria"], ficha_txt, f"{ficha}: {d['categoria']}")

        # P1 regression: 10-okrs.md e critico-okrs.md usam exclusivamente 'okr_ids' (nunca 'okr_refs')
        for p_rel in ("prompts/10-okrs.md", "prompts/fichas/critico-okrs.md"):
            txt = (ROOT / p_rel).read_text(encoding="utf-8")
            self.assertIn("okr_ids", txt, p_rel)
            self.assertNotIn("okr_refs", txt, p_rel)

        # README.md completo na raiz
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertNotIn("routewise", readme.lower())
        for token in [
            "/cz-pm",
            "/cz-pm-okrs",
            "/cz-pm-portfolio",
            "/cz-pm-compliance",
            "/cz-pm-capturar",
            "cz-pm-auditor",
            "cz-pm-curador",
            "cz-pm-critico",
            "standalone",
            "integrado",
            "portfolio",
            "install.sh",
            "mermaid",
        ]:
            self.assertIn(token, readme, f"Token ausente no README.md: {token}")


if __name__ == "__main__":
    unittest.main()
