"""Testes automatizados da Fase F3 — Danger.js, Compliance, Captura NL e Benchmark."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PMCTL = ROOT / "scripts" / "pmctl.py"
INSTALL_SH = ROOT / "install.sh"
CENARIO_VALIDO = ROOT / "evals" / "cenario-referencia" / "valido"
DANGER_DIR = ROOT / "templates" / "danger"

sys.path.insert(0, str(ROOT / "scripts"))
from pmctl_lib.schema import load_schema, validate_instance  # noqa: E402


def _run(cmd, cwd=None, env=None):
    return subprocess.run(
        cmd,
        cwd=str(cwd or ROOT),
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )


def _node_run_dangerfile(project_root: Path, danger_mock: dict, extra_env: dict | None = None) -> dict:
    """Executa templates/danger/dangerfile.js via Node real com mock de Danger."""
    script = r"""
const path = require("path");
const mod = require(process.env.DANGERFILE_PATH);
const dangerMock = JSON.parse(process.env.DANGER_MOCK_JSON);
const fails = [];
const warns = [];
const messages = [];
const envelope = mod.runPmPrCheck({
  rootDir: process.env.TEST_PROJECT_ROOT,
  pmctlPath: process.env.TEST_PMCTL_PATH,
  danger: dangerMock,
  fail: (m) => fails.push(m),
  warn: (m) => warns.push(m),
  message: (m) => messages.push(m),
});
process.stdout.write(JSON.stringify({ envelope, fails, warns, messages }));
"""
    env = os.environ.copy()
    env["DANGERFILE_PATH"] = str(DANGER_DIR / "dangerfile.js")
    env["DANGER_MOCK_JSON"] = json.dumps(danger_mock, ensure_ascii=False)
    env["TEST_PROJECT_ROOT"] = str(project_root)
    env["TEST_PMCTL_PATH"] = str(PMCTL)
    env["PM_AGORA"] = "2026-10-15T12:00:00-03:00"
    if extra_env:
        env.update(extra_env)
    proc = _run(["node", "-e", script], cwd=project_root, env=env)
    assert proc.returncode == 0, f"node failed: stdout={proc.stdout} stderr={proc.stderr}"
    return json.loads(proc.stdout)


class TestF3DangerAndCapture(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _copy_valid_project(self) -> Path:
        dst = self.tmp / "proj"
        shutil.copytree(CENARIO_VALIDO, dst)
        return dst

    def test_dangerfile_valid_pr_passes(self) -> None:
        proj = self._copy_valid_project()
        mock = {
            "github": {
                "pr": {
                    "title": "US-002: Adiciona mascaramento de CPF no login",
                    "body": (
                        "Implementa US-002.\n"
                        "- [x] LGPD: base legal verificada\n"
                        "- [x] Dados pessoais mascarados em logs\n"
                    ),
                    "additions": 45,
                    "deletions": 10,
                },
                "reviews": [
                    {"user": {"login": "rafael"}, "state": "APPROVED"},
                    {"user": {"login": "camila"}, "state": "APPROVED"},
                ],
            },
            "git": {
                "created_files": [],
                "modified_files": ["src/auth/login.py"],
                "deleted_files": [],
            },
        }
        res = _node_run_dangerfile(proj, mock)
        self.assertEqual(res["fails"], [], res)
        self.assertTrue(res["envelope"]["ok"], res)
        # P1-1: dangerfile.js encaminha data.informacoes para message()
        joined_msgs = "\n".join(res["messages"])
        self.assertIn("US-002", joined_msgs, res["messages"])
        self.assertIn("aprovadores", joined_msgs, res["messages"])
        self.assertIn("LGPD", joined_msgs, res["messages"])

    def test_dangerfile_coverage_env_scalar_and_json_and_glob_critical(self) -> None:
        proj = self._copy_valid_project()
        # Também valida glob 'src/auth/**' (P2-3)
        rpath = proj / "pm" / "regras.json"
        regras = json.loads(rpath.read_text(encoding="utf-8"))
        regras["pr_check"]["arquivos_criticos"] = ["src/auth/**"]
        rpath.write_text(json.dumps(regras, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

        mock = {
            "github": {
                "pr": {
                    "title": "US-002: Refatora token",
                    "body": "Atualiza US-002 com testes.\n- [x] Checklist LGPD revisado\n",
                    "additions": 30,
                    "deletions": 10,
                },
                "reviews": [
                    {"user": {"login": "rafael"}, "state": "APPROVED"},
                    {"user": {"login": "camila"}, "state": "APPROVED"},
                ],
            },
            "git": {
                "created_files": [],
                "modified_files": ["src/auth/tokens/jwt.py"],
                "deleted_files": [],
            },
        }
        # P1-2: escalar numérico com queda > 2 pp gera aviso 'queda_cobertura'
        res_drop = _node_run_dangerfile(
            proj, mock, extra_env={"PM_COVERAGE": "72.0", "PM_BASE_COVERAGE": "80.0"}
        )
        self.assertTrue(res_drop["envelope"]["ok"], res_drop)
        self.assertTrue(any("queda_cobertura" in w for w in res_drop["warns"]), res_drop["warns"])
        self.assertTrue(any("aprovadores" in m for m in res_drop["messages"]), res_drop["messages"])

        # P1-2: objeto coverage-summary JSON dentro do limite gera message()
        res_ok = _node_run_dangerfile(
            proj,
            mock,
            extra_env={
                "PM_COVERAGE": json.dumps({"total": {"lines": {"pct": 85.5}}}),
                "PM_BASE_COVERAGE": json.dumps({"total": {"lines": {"pct": 85.0}}}),
            },
        )
        self.assertEqual(res_ok["warns"], [], res_ok)
        self.assertTrue(any("Cobertura de testes: 85.5%" in m for m in res_ok["messages"]), res_ok["messages"])

    def test_dangerfile_failing_pr_blocks_missing_id_reviewers_and_lgpd(self) -> None:
        proj = self._copy_valid_project()
        mock = {
            "github": {
                "pr": {
                    "title": "Ajuste rapido na tela de login",
                    "body": "Sem item de backlog nem checklist de privacidade.",
                    "additions": 650,
                    "deletions": 20,
                },
                "reviews": [
                    {"user": {"login": "rafael"}, "state": "APPROVED"},
                    {"user": {"login": "rafael"}, "state": "DISMISSED"},
                    {"user": {"login": "camila"}, "state": "CHANGES_REQUESTED"},
                ],
            },
            "git": {
                "created_files": ["src/auth/novo.py"],
                "modified_files": ["src/auth/login.py"],
                "deleted_files": [],
            },
        }
        res = _node_run_dangerfile(proj, mock)
        self.assertFalse(res["envelope"]["ok"], res)
        joined = "\n".join(res["fails"])
        self.assertIn("referencia_item", joined)
        self.assertIn("aprovadores_criticos", joined)
        self.assertIn("checklist_lgpd", joined)
        # PR grande gera aviso
        self.assertTrue(any("tamanho_pr" in w for w in res["warns"]), res["warns"])

    def test_dangerfile_immune_to_command_injection(self) -> None:
        proj = self._copy_valid_project()
        sentinel = self.tmp / "pwned_sentinel"
        mock = {
            "github": {
                "pr": {
                    "title": f"US-002 $(touch {sentinel}) ; touch {sentinel}",
                    "body": f"`touch {sentinel}`\n- [x] LGPD validado\n",
                    "additions": 10,
                    "deletions": 2,
                },
                "reviews": [
                    {"user": {"login": "rafael"}, "state": "APPROVED"},
                ],
            },
            "git": {
                "created_files": [],
                "modified_files": ["src/ui/home.py"],
                "deleted_files": [],
            },
        }
        res = _node_run_dangerfile(proj, mock)
        self.assertFalse(sentinel.exists(), "Command injection executada!")
        self.assertEqual(res["fails"], [], res)

    def test_workflows_and_lockfile_hardening(self) -> None:
        ci_text = (DANGER_DIR / "ci.yml").read_text(encoding="utf-8")
        post_text = (DANGER_DIR / "post-danger-comment.yml").read_text(encoding="utf-8")
        pkg = json.loads((DANGER_DIR / "package.json").read_text(encoding="utf-8"))
        lock = json.loads((DANGER_DIR / "package-lock.json").read_text(encoding="utf-8"))

        # Sem pull_request_target em nenhum workflow (ignorando comentários)
        for name, txt in [("ci.yml", ci_text), ("post-danger-comment.yml", post_text)]:
            non_comments = "\n".join(
                line for line in txt.splitlines() if not line.lstrip().startswith("#")
            )
            self.assertNotIn("pull_request_target", non_comments, f"{name} usa pull_request_target")
            # Todos os uses: pinados em SHA de 40 hex chars
            uses_matches = re.findall(r"uses:\s*([^\s#]+)", non_comments)
            self.assertTrue(uses_matches, f"{name} sem actions")
            for u in uses_matches:
                self.assertRegex(
                    u,
                    r"@[0-9a-f]{40}$",
                    f"Action não pinada por SHA 40-hex em {name}: {u}",
                )
            # Nenhuma interpolação perigosa de title/body em run:
            self.assertNotIn("github.event.pull_request.title", non_comments)
            self.assertNotIn("github.event.pull_request.body", non_comments)

        self.assertIn("contents: read", ci_text)
        self.assertIn("pull-requests: read", ci_text)
        self.assertIn("pull_request_review:", ci_text)
        self.assertIn("persist-credentials: false", ci_text)
        self.assertIn("npm ci --ignore-scripts", ci_text)
        self.assertIn("danger ci", ci_text)
        self.assertIn("--text-only", ci_text)
        self.assertIn("--failOnErrors", ci_text)
        self.assertIn("workflow_run:", post_text)
        self.assertIn("pull_request_review", post_text)
        self.assertIn('c.user.type === "Bot"', post_text)
        self.assertIn("actions: read", post_text)
        self.assertIn("pull-requests: write", post_text)
        self.assertIn("continue-on-error: true", post_text)
        self.assertIn("head_sha", post_text)
        self.assertIn("pm-template-danger-comment", post_text)

        self.assertEqual(pkg["devDependencies"]["danger"], "13.0.10")
        self.assertIn("node_modules/danger", lock.get("packages", {}))
        self.assertEqual(lock["packages"]["node_modules/danger"]["version"], "13.0.10")

    def test_installer_installs_f3_assets_and_respects_portfolio_mode(self) -> None:
        # Modo integrado: inclui compliance, capturar, auditor-compliance e templates/danger/*
        proj_int = self.tmp / "inst_int"
        proj_int.mkdir()
        p = _run(
            ["bash", str(INSTALL_SH), "--project", str(proj_int), "--modo", "integrado", "--tools", "claude,codex,opencode,antigravity"]
        )
        self.assertEqual(p.returncode, 0, p.stderr)

        for rel in [
            "pm/prompts/23-compliance.md",
            "pm/prompts/34-capturar.md",
            "pm/prompts/fichas/auditor-compliance.md",
            "pm/templates/danger/dangerfile.js",
            "pm/templates/danger/package.json",
            "pm/templates/danger/package-lock.json",
            "pm/templates/danger/ci.yml",
            "pm/templates/danger/post-danger-comment.yml",
            ".claude/skills/cz-pm-compliance/SKILL.md",
            ".claude/skills/cz-pm-capturar/SKILL.md",
            ".agents/skills/cz-pm-compliance/SKILL.md",
            ".agents/skills/cz-pm-capturar/SKILL.md",
            ".opencode/command/cz-pm-compliance.md",
            ".opencode/command/cz-pm-capturar.md",
        ]:
            self.assertTrue((proj_int / rel).is_file(), f"Ausente em integrado: {rel}")

        # Modo portfolio: exclui 23-compliance, mantém 34-capturar
        proj_port = self.tmp / "inst_port"
        proj_port.mkdir()
        p2 = _run(
            ["bash", str(INSTALL_SH), "--project", str(proj_port), "--modo", "portfolio", "--tools", "claude"]
        )
        self.assertEqual(p2.returncode, 0, p2.stderr)
        self.assertFalse((proj_port / ".claude/skills/cz-pm-compliance/SKILL.md").exists())
        self.assertTrue((proj_port / ".claude/skills/cz-pm-capturar/SKILL.md").is_file())

    def test_pmctl_compliance_text_audit_and_confidence_and_guards(self) -> None:
        proj = self._copy_valid_project()

        # 1) Checklist compliance válido (<= 14 itens)
        ok_md = self.tmp / "compliance_ok.md"
        ok_md.write_text(
            "# Checklist Compliance\n"
            "- [ ] **LGPD-01**: Base legal documentada.\n"
            "- [ ] **PR-01**: Dois aprovadores em arquivos criticos.\n"
            "- [ ] **INF-01**: Trilha imutavel ativa.\n",
            encoding="utf-8",
        )
        r_ok = _run(
            [sys.executable, str(PMCTL), "calc", "text-audit", "--root", str(proj), "--arquivo", str(ok_md), "--tipo", "compliance", "--json"]
        )
        self.assertEqual(r_ok.returncode, 0, r_ok.stdout + r_ok.stderr)
        d_ok = json.loads(r_ok.stdout)
        self.assertTrue(d_ok["ok"])
        self.assertEqual(d_ok["data"]["total_itens_checklist"], 3)

        # 2) Checklist compliance excedendo max_total (15 > 14)
        bad_md = self.tmp / "compliance_bad.md"
        bad_md.write_text(
            "# Checklist Compliance\n" + "\n".join(f"- [ ] **OPE-{i:02d}**: Controle verificavel." for i in range(1, 16)) + "\n",
            encoding="utf-8",
        )
        r_bad = _run(
            [sys.executable, str(PMCTL), "calc", "text-audit", "--root", str(proj), "--arquivo", str(bad_md), "--tipo", "compliance", "--json"]
        )
        self.assertNotEqual(r_bad.returncode, 0)
        d_bad = json.loads(r_bad.stdout)
        self.assertFalse(d_bad["ok"])
        self.assertEqual(d_bad["data"]["total_itens_checklist"], 15)
        self.assertTrue(any("excede máximo" in e["msg"] for e in d_bad["errors"]), d_bad)

        # 2b) Checklist compliance excedendo max_bloqueadores (7 > 6) com '*' e recuo
        bad_sec_md = self.tmp / "compliance_bad_sec.md"
        bad_sec_md.write_text(
            "# Checklist\n### Bloqueadores\n"
            + "\n".join(f"  * [ ] **BLK-{i:02d}**: Controle bloqueador." for i in range(1, 8))
            + "\n",
            encoding="utf-8",
        )
        r_bsec = _run(
            [sys.executable, str(PMCTL), "calc", "text-audit", "--root", str(proj), "--arquivo", str(bad_sec_md), "--tipo", "compliance", "--json"]
        )
        self.assertNotEqual(r_bsec.returncode, 0)
        d_bsec = json.loads(r_bsec.stdout)
        self.assertFalse(d_bsec["ok"])
        self.assertEqual(d_bsec["data"]["itens_por_nivel"]["bloqueadores"], 7)
        self.assertTrue(any("max_bloqueadores" in e["msg"] for e in d_bsec["errors"]), d_bsec)

        # 3) calc confidence para 34-capturar (high vs low)
        s_alta = self.tmp / "sinais_alta.json"
        s_alta.write_text(
            json.dumps(
                {
                    "entidade_conhecida": True,
                    "campos_obrigatorios_completos": True,
                    "acao_unica": True,
                    "sem_referencia_ambigua": True,
                }
            ),
            encoding="utf-8",
        )
        r_alta = _run([sys.executable, str(PMCTL), "calc", "confidence", "--input", str(s_alta), "--json"])
        self.assertEqual(r_alta.returncode, 0, r_alta.stdout)
        self.assertEqual(json.loads(r_alta.stdout)["data"]["confidence"], "high")

        s_baixa = self.tmp / "sinais_baixa.json"
        s_baixa.write_text(
            json.dumps(
                {
                    "entidade_conhecida": False,
                    "campos_obrigatorios_completos": False,
                    "acao_unica": False,
                    "sem_referencia_ambigua": False,
                }
            ),
            encoding="utf-8",
        )
        r_baixa = _run([sys.executable, str(PMCTL), "calc", "confidence", "--input", str(s_baixa), "--json"])
        self.assertEqual(r_baixa.returncode, 0, r_baixa.stdout)
        self.assertEqual(json.loads(r_baixa.stdout)["data"]["confidence"], "low")

        # 4) Guardas next --check-skill compliance & capturar
        r_comp = _run([sys.executable, str(PMCTL), "next", "--root", str(proj), "--check-skill", "compliance", "--json"])
        self.assertEqual(r_comp.returncode, 0, r_comp.stdout)
        r_cap = _run([sys.executable, str(PMCTL), "next", "--root", str(proj), "--check-skill", "capturar", "--json"])
        self.assertEqual(r_cap.returncode, 0, r_cap.stdout)

        # Em modo portfolio, compliance é rejeitado com E_MODE_MISMATCH e capturar é aceito
        pjson = proj / "pm" / "estado" / "projeto.json"
        pdata = json.loads(pjson.read_text(encoding="utf-8"))
        pdata["modo"] = "portfolio"
        pjson.write_text(json.dumps(pdata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

        r_comp_port = _run([sys.executable, str(PMCTL), "next", "--root", str(proj), "--check-skill", "compliance", "--json"])
        self.assertNotEqual(r_comp_port.returncode, 0)
        self.assertIn("E_MODE_MISMATCH", r_comp_port.stdout)
        r_cap_port = _run([sys.executable, str(PMCTL), "next", "--root", str(proj), "--check-skill", "capturar", "--json"])
        self.assertEqual(r_cap_port.returncode, 0, r_cap_port.stdout)

    def test_auditor_compliance_benchmark_valid_and_hint_free(self) -> None:
        gpath = ROOT / "evals" / "defeitos-plantados" / "auditor-compliance" / "gabarito.json"
        gabarito = json.loads(gpath.read_text(encoding="utf-8"))
        errs = validate_instance(gabarito, load_schema("gabarito"))
        self.assertEqual(errs, [], errs)

        defeitos_dev = sum(len(c["defeitos"]) for c in gabarito["casos"] if c["conjunto"] == "dev")
        defeitos_res = sum(len(c["defeitos"]) for c in gabarito["casos"] if c["conjunto"] == "reservado")
        limpos = [c for c in gabarito["casos"] if c["limpo"]]
        self.assertGreaterEqual(defeitos_dev, 10)
        self.assertGreaterEqual(defeitos_res, 10)
        self.assertGreaterEqual(len(limpos), 5)

        ficha_text = (ROOT / "prompts" / "fichas" / "auditor-compliance.md").read_text(encoding="utf-8")
        banned_hints = ["defeito", "plantado", "spoiler", "routewise", "inventado pelo autor"]
        for caso in gabarito["casos"]:
            cpath = gpath.parent / caso["alvo"]
            self.assertTrue(cpath.is_file(), f"Caso ausente: {cpath}")
            txt = cpath.read_text(encoding="utf-8").lower()
            for hint in banned_hints:
                self.assertNotIn(hint, txt, f"Possível vazamento '{hint}' em {cpath}")
            for d in caso["defeitos"]:
                self.assertIn(d["categoria"], ficha_text, f"Categoria {d['categoria']} ausente na ficha")


if __name__ == "__main__":
    unittest.main()
