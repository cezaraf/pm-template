"""Testes da Fase F2b: 4 harnesses, 3 agentes isolados read-only, 6 fichas, datasets e prompts 30-32."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
INSTALL_SH = REPO_ROOT / "install.sh"
sys.path.insert(0, str(REPO_ROOT / "scripts"))
from pmctl_lib.schema import load_schema, validate_instance  # noqa: E402


def _run_install(*args: str, env_extra: dict | None = None) -> subprocess.CompletedProcess:
    env = os.environ.copy()
    if env_extra:
        env.update(env_extra)
    return subprocess.run(
        ["bash", str(INSTALL_SH), *args],
        cwd=str(REPO_ROOT),
        env=env,
        capture_output=True,
        text=True,
    )


class TestF2bOperationAndHarnesses(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="pm-f2b-")
        self.tmp = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_four_harnesses_skills_and_three_readonly_agents(self) -> None:
        proj = self.tmp / "four_harnesses"
        proj.mkdir()
        p = _run_install("--project", str(proj), "--tools", "claude,codex,opencode,antigravity")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)

        expected_slugs = [
            "cz-pm",
            "cz-pm-setup",
            "cz-pm-escopo",
            "cz-pm-priorizar",
            "cz-pm-planejar",
            "cz-pm-ata",
            "cz-pm-status",
            "cz-pm-saude",
            "cz-pm-fechar-ciclo",
        ]
        for slug in expected_slugs:
            self.assertTrue((proj / ".claude/skills" / slug / "SKILL.md").is_file(), f"Claude faltando {slug}")
            self.assertTrue((proj / ".agents/skills" / slug / "SKILL.md").is_file(), f"Codex/AGY faltando {slug}")
            self.assertTrue((proj / ".opencode/command" / f"{slug}.md").is_file(), f"OpenCode faltando {slug}")

        # 3 agentes isolados read-only em todos os 4 harnesses (P1-6: permissões explícitas sem Write/Edit/Bash)
        for role in ("auditor", "curador", "critico"):
            aname = f"cz-pm-{role}"
            # Claude Code: exatamente Read, Grep, Glob (sem Bash/Write/Edit)
            c_ag = proj / ".claude/agents" / f"{aname}.md"
            self.assertTrue(c_ag.is_file())
            c_txt = c_ag.read_text(encoding="utf-8")
            self.assertIn("\ntools: Read, Grep, Glob\n", c_txt)
            self.assertNotIn("Bash", c_txt)
            self.assertNotIn("Write", c_txt)
            self.assertNotIn("Edit", c_txt)

            # Codex (.toml): sandbox_mode read-only explícito
            x_ag = proj / ".codex/agents" / f"{aname}.toml"
            self.assertTrue(x_ag.is_file())
            x_txt = x_ag.read_text(encoding="utf-8")
            self.assertIn(f'name = "{aname}"', x_txt)
            self.assertIn('sandbox_mode = "read-only"', x_txt)
            self.assertIn("developer_instructions =", x_txt)

            # OpenCode (.md): write, edit e bash explicitamente negados
            o_ag = proj / ".opencode/agent" / f"{aname}.md"
            self.assertTrue(o_ag.is_file())
            o_txt = o_ag.read_text(encoding="utf-8")
            self.assertIn("mode: subagent", o_txt)
            self.assertIn("  write: false\n", o_txt)
            self.assertIn("  edit: false\n", o_txt)
            self.assertIn("  bash: false\n", o_txt)

            # Antigravity (.md): exatamente read_file e send_message (sem run_command/write_file/edit_file)
            a_ag = proj / ".agents/agents" / f"{aname}.md"
            self.assertTrue(a_ag.is_file())
            a_txt = a_ag.read_text(encoding="utf-8")
            self.assertIn("subagent: true", a_txt)
            self.assertIn("tools:\n  - read_file\n  - send_message\n", a_txt)
            self.assertNotIn("run_command", a_txt)
            self.assertNotIn("write_file", a_txt)
            self.assertNotIn("edit_file", a_txt)

        # P1-2: argument-hint de 31-status deve refletir exatamente executivo|gestor|tecnico|todos
        st_skill = (proj / ".claude/skills/cz-pm-status/SKILL.md").read_text(encoding="utf-8")
        self.assertIn('argument-hint: "[executivo|gestor|tecnico|todos]"', st_skill)
        self.assertNotIn("squad|cliente", st_skill)

        # Fichas e guia para leigos instalados em pm/prompts/
        for ficha in ("auditor-escopo", "auditor-ata", "curador-status", "curador-saude", "critico-plano", "critico-raid"):
            self.assertTrue((proj / "pm/prompts/fichas" / f"{ficha}.md").is_file())
        self.assertTrue((proj / "pm/prompts/docs/guia-para-leigos.md").is_file())

    def test_single_harness_codex_and_antigravity_and_corrupted_markers(self) -> None:
        # Codex sozinho
        p_codex = self.tmp / "only_codex"
        p_codex.mkdir()
        self.assertEqual(_run_install("--project", str(p_codex), "--tools", "codex").returncode, 0)
        self.assertTrue((p_codex / ".agents/skills/cz-pm-ata/SKILL.md").is_file())
        self.assertTrue((p_codex / ".codex/agents/cz-pm-auditor.toml").is_file())
        self.assertFalse((p_codex / ".claude").exists())
        self.assertFalse((p_codex / "CLAUDE.md").exists())

        # Antigravity sozinho
        p_agy = self.tmp / "only_agy"
        p_agy.mkdir()
        self.assertEqual(_run_install("--project", str(p_agy), "--tools", "antigravity").returncode, 0)
        self.assertTrue((p_agy / ".agents/skills/cz-pm-ata/SKILL.md").is_file())
        self.assertTrue((p_agy / ".agents/agents/cz-pm-critico.md").is_file())
        self.assertFalse((p_agy / ".codex").exists())

        # Marcadores malformados em AGENTS.md não são corrompidos
        p_bad = self.tmp / "bad_markers"
        p_bad.mkdir()
        orig = "# Meu projeto\n<!-- pm-template:begin -->\nSem marcador de fim\n"
        (p_bad / "AGENTS.md").write_text(orig, encoding="utf-8")
        r_bad = _run_install("--project", str(p_bad), "--tools", "codex")
        self.assertEqual(r_bad.returncode, 0)
        self.assertEqual((p_bad / "AGENTS.md").read_text(encoding="utf-8"), orig)

        # Limpeza de órfãos em .agents/skills e .opencode/command ao trocar para portfolio
        p_orph = self.tmp / "orphan_multi"
        p_orph.mkdir()
        self.assertEqual(_run_install("--project", str(p_orph), "--modo", "standalone").returncode, 0)
        self.assertTrue((p_orph / ".agents/skills/cz-pm-saude/SKILL.md").is_file())
        self.assertTrue((p_orph / ".opencode/command/cz-pm-saude.md").is_file())
        self.assertEqual(_run_install("--project", str(p_orph), "--modo", "portfolio").returncode, 0)
        self.assertFalse((p_orph / ".agents/skills/cz-pm-saude").exists())
        self.assertFalse((p_orph / ".opencode/command/cz-pm-saude.md").exists())
        # 30-ata e 31-status permanecem permitidos no portfolio
        self.assertTrue((p_orph / ".agents/skills/cz-pm-ata/SKILL.md").is_file())
        self.assertTrue((p_orph / ".opencode/command/cz-pm-status.md").is_file())

    def test_f2b_planted_defects_benchmarks_schema_splits_and_originality(self) -> None:
        g_schema = load_schema("gabarito")
        f2_fichas = [
            "auditor-escopo",
            "auditor-ata",
            "curador-status",
            "curador-saude",
            "critico-plano",
            "critico-raid",
        ]
        for ficha in f2_fichas:
            gpath = REPO_ROOT / "evals/defeitos-plantados" / ficha / "gabarito.json"
            self.assertTrue(gpath.is_file(), f"Gabarito ausente para {ficha}")
            doc = json.loads(gpath.read_text(encoding="utf-8"))
            errs = validate_instance(doc, g_schema)
            self.assertEqual(errs, [], f"Gabarito inválido em {ficha}: {errs}")

            # N >= 20 defeitos P0/P1, split dev + reservado, e casos limpos nos dois conjuntos
            p0_p1 = [d for c in doc["casos"] for d in c["defeitos"] if d["severidade_esperada"] in ("P0", "P1")]
            self.assertGreaterEqual(len(p0_p1), 20, f"{ficha} precisa de >= 20 defeitos P0/P1")

            conjuntos_def = {c["conjunto"] for c in doc["casos"] if not c["limpo"]}
            conjuntos_limpos = {c["conjunto"] for c in doc["casos"] if c["limpo"]}
            clean_count = sum(1 for c in doc["casos"] if c["limpo"])
            self.assertGreaterEqual(clean_count, 5, f"{ficha} precisa de >= 5 casos limpos (P1-1)")
            self.assertEqual(conjuntos_def, {"dev", "reservado"}, f"{ficha} precisa de casos defeituosos em dev e reservado")
            self.assertEqual(conjuntos_limpos, {"dev", "reservado"}, f"{ficha} precisa de casos limpos em dev e reservado")

            for c in doc["casos"]:
                alvo_path = gpath.parent / c["alvo"]
                self.assertTrue(alvo_path.is_file(), f"Caso ausente: {alvo_path}")
                txt = alvo_path.read_text(encoding="utf-8")
                self.assertNotIn("routewise", txt.lower(), f"Referência ao curso encontrada em {alvo_path}")

    def test_ref_anchors_coherence_between_prompts_and_fichas_p1_5_and_visoes_overwrite_p2_4(self) -> None:
        """P1-5: garante que 30-ata, 31-status e 32-saude produzem exatamente os IDs de ref exigidos pelas fichas."""
        ata_txt = (REPO_ROOT / "prompts/30-ata.md").read_text(encoding="utf-8")
        for anchor in ("PARTICIPANTES", "DEC-NNNN", "ACT-01", "TOP-01", "pm/estado/raid/*.json"):
            self.assertIn(anchor, ata_txt)

        status_txt = (REPO_ROOT / "prompts/31-status.md").read_text(encoding="utf-8")
        for anchor in ("<!-- SEC-RESUMO -->", "<!-- SEC-RISCOS -->", "<!-- SEC-METRICAS -->", "<!-- SEC-PRAZO -->", "<!-- SEC-DECISOES -->", "pm/estado/raid/*.json"):
            self.assertIn(anchor, status_txt)

        saude_txt = (REPO_ROOT / "prompts/32-saude.md").read_text(encoding="utf-8")
        for anchor in ("<!-- DIM-FLUXO -->", "<!-- DIM-QUALIDADE -->", "<!-- DIM-DEPENDENCIAS -->", "<!-- DIM-ESCOPO -->", "<!-- DIM-MARCO -->", "<!-- TENDENCIA -->", "pm/estado/backlog/*.json"):
            self.assertIn(anchor, saude_txt)

        # P2-4: render-report --out em pm/visoes/ DEVE sobrescrever normalmente na 2ª execução (só pm/eventos/ bloqueia!)
        proj = self.tmp / "visoes_ow"
        import shutil
        shutil.copytree(REPO_ROOT / "evals/cenario-referencia/valido", proj)
        tpl = proj / "tpl.md"
        tpl.write_text("Projeto {{meta.projeto_nome}}.\n", encoding="utf-8")
        out_visao = proj / "pm/visoes/cockpit.md"
        for _ in range(2):
            r = subprocess.run(
                [
                    sys.executable, str(REPO_ROOT / "scripts/pmctl.py"), "calc", "render-report",
                    "--template", str(tpl), "--out", str(out_visao), "--root", str(proj),
                    "--agora", "2026-10-16T00:00:00Z", "--json",
                ],
                capture_output=True, text=True,
            )
            self.assertEqual(r.returncode, 0, r.stdout)
        self.assertTrue(out_visao.is_file())

    def test_status_flow_text_audit_then_render_report_with_html_anchors_p1_1(self) -> None:
        """P1-1: valida o fluxo exato de 31-status.md (text-audit no template + render-report) com placeholders e âncoras HTML."""
        import shutil

        proj = self.tmp / "status_e2e"
        shutil.copytree(REPO_ROOT / "evals/cenario-referencia/valido", proj)
        tpl = proj / "pm/.staging/status-executivo-tpl.md"
        tpl.parent.mkdir(parents=True, exist_ok=True)
        # Template executivo realista dentro de 80-120 palavras, com âncoras HTML e placeholders reais
        tpl.write_text(
            "<!-- SEC-RESUMO -->\n"
            "O projeto {{meta.projeto_nome}} encontra-se em alerta vermelho na data {{meta.data_relatorio}} devido ao risco de atraso no marco M-001 previsto para {{marco.M-001.data_alvo}}.\n\n"
            "<!-- SEC-RISCOS -->\n"
            "O principal bloqueador ativo corresponde ao atraso no lote de equipamentos Bluetooth do fornecedor externo, já sob coordenação direta da liderança do projeto com plano de contingência via ambiente simulado para preservar o cronograma clínico.\n\n"
            "<!-- SEC-METRICAS -->\n"
            "A taxa de entrega mais recente alcançou {{m.taxa_entrega_ultimo_ciclo}} e a estimativa probabilística atual aponta {{f.p85_semanas}} semanas de horizonte total até a conclusão do escopo.\n\n"
            "<!-- SEC-DECISOES -->\n"
            "Solicitamos decisão executiva entre liberar o piloto clínico sem integração física inicial ou aprovar rebaseline formal da data alvo.\n",
            encoding="utf-8",
        )
        # 1. text-audit no TEMPLATE (como manda 31-status.md passo 3.1)
        r_ta = subprocess.run(
            [
                sys.executable, str(REPO_ROOT / "scripts/pmctl.py"), "calc", "text-audit",
                "--arquivo", str(tpl), "--tipo", "executivo",
                "--root", str(proj), "--agora", "2026-10-16T00:00:00Z", "--json",
            ],
            capture_output=True, text=True,
        )
        self.assertEqual(r_ta.returncode, 0, r_ta.stdout)
        env_ta = json.loads(r_ta.stdout)
        self.assertTrue(env_ta["ok"], env_ta)
        self.assertEqual(env_ta["data"]["numeros_sem_fonte"], [])
        self.assertTrue(80 <= env_ta["data"]["palavras"] <= 120, env_ta["data"])

        # 2. render-report gerando o arquivo renderizado (passo 3.2)
        rendered = proj / "pm/.staging/status-executivo-render.md"
        r_rr = subprocess.run(
            [
                sys.executable, str(REPO_ROOT / "scripts/pmctl.py"), "calc", "render-report",
                "--template", str(tpl), "--out", str(rendered),
                "--root", str(proj), "--agora", "2026-10-16T00:00:00Z", "--json",
            ],
            capture_output=True, text=True,
        )
        self.assertEqual(r_rr.returncode, 0, r_rr.stdout)
        env_rr = json.loads(r_rr.stdout)
        self.assertTrue(env_rr["ok"], env_rr)
        txt = rendered.read_text(encoding="utf-8")
        self.assertIn("PulseCare", txt)
        self.assertIn("2026-11-30", txt)
        self.assertNotIn("{{", txt)

        # P3-3: verifica que evals/run.py reprova quando dev=100% mas reservado<90%
        gab = {
            "schema_version": "1.0",
            "ficha": "auditor-escopo",
            "agente": "cz-pm-auditor",
            "regra_casamento": "ref_normalizada_e_categoria",
            "meta_deteccao_p0_p1": 0.9,
            "min_precisao_p0_p1": 0.8,
            "teto_falso_positivo_p0_p1": 0.0,
            "casos": [
                {"caso_id": "CASO-001", "alvo": "a.md", "limpo": False, "conjunto": "dev", "defeitos": [{"defeito_id": "DEF-001", "ref": "US-001", "categoria": "GOLD_PLATING", "severidade_esperada": "P1"}]},
                {"caso_id": "CASO-002", "alvo": "b.md", "limpo": False, "conjunto": "reservado", "defeitos": [
                    {"defeito_id": "DEF-002", "ref": "US-002", "categoria": "GOLD_PLATING", "severidade_esperada": "P1"},
                    {"defeito_id": "DEF-003", "ref": "US-003", "categoria": "LGPD_AUSENTE", "severidade_esperada": "P0"},
                ]},
            ],
        }
        gpath = self.tmp / "gab_holdout.json"
        gpath.write_text(json.dumps(gab), encoding="utf-8")
        rdir = self.tmp / "run_holdout"
        rdir.mkdir()
        (rdir / "CASO-001.json").write_text(json.dumps({
            "schema_version": "1.0", "agente": "cz-pm-auditor", "ficha": "auditor-escopo", "alvo": "a.md",
            "veredito": "PRECISA_AJUSTES", "resumo": "achado dev",
            "achados": [{"id": "AUD-001", "ref": "US-001", "categoria": "GOLD_PLATING", "severidade": "P1", "evidencia": "funcionalidade extra", "correcao": "remover item"}],
        }), encoding="utf-8")
        (rdir / "CASO-002.json").write_text(json.dumps({
            "schema_version": "1.0", "agente": "cz-pm-auditor", "ficha": "auditor-escopo", "alvo": "b.md",
            "veredito": "PRECISA_AJUSTES", "resumo": "achado parcial",
            "achados": [{"id": "AUD-001", "ref": "US-002", "categoria": "GOLD_PLATING", "severidade": "P1", "evidencia": "funcionalidade extra", "correcao": "remover item"}],
        }), encoding="utf-8")
        r_ev = subprocess.run(
            [sys.executable, str(REPO_ROOT / "evals/run.py"), "--gabarito", str(gpath), "--runs", str(rdir), "--harness", "test", "--modelo", "mock"],
            capture_output=True, text=True,
        )
        self.assertEqual(r_ev.returncode, 1)
        ev_data = json.loads(r_ev.stdout)["data"]
        self.assertEqual(ev_data["media_deteccao_dev"], 1.0)
        self.assertEqual(ev_data["media_deteccao_reservado"], 0.5)
        self.assertFalse(ev_data["holdout_aprovado"])

    def test_guia_para_leigos_and_checklist_harnesses_present_and_original(self) -> None:
        for rel in ("docs/guia-para-leigos.md", "docs/checklist-harnesses.md"):
            p = REPO_ROOT / rel
            self.assertTrue(p.is_file(), f"Documento ausente: {rel}")
            txt = p.read_text(encoding="utf-8")
            self.assertGreater(len(txt), 500)
            self.assertNotIn("routewise", txt.lower())


if __name__ == "__main__":
    unittest.main()
