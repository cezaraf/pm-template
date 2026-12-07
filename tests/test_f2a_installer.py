"""Testes da Fase F2a: install.sh (idempotência, anti-vazamento de pm/, modos, uninstall) e ciclo core."""
from __future__ import annotations

import hashlib
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
INSTALL_SH = REPO_ROOT / "install.sh"
VALID_SCENARIO = REPO_ROOT / "evals" / "cenario-referencia" / "valido"
sys.path.insert(0, str(REPO_ROOT / "scripts"))
from pmctl_lib.cli import _build_parser  # noqa: E402
from pmctl_lib.errors import E_DUP, E_IMMUTABLE, E_MODE_MISMATCH, E_SCHEMA, W_SEM_HISTORICO_GIT  # noqa: E402


def _snapshot_tree(root: Path) -> dict:
    snap = {}
    for p in sorted(root.rglob("*")):
        rel = str(p.relative_to(root))
        if rel.startswith(".git/") or rel == ".git":
            continue
        if p.is_file():
            snap[rel] = hashlib.sha256(p.read_bytes()).hexdigest()
        elif p.is_dir():
            snap[rel + "/"] = "DIR"
    return snap


def _run_install(*args: str, env_extra: dict | None = None, cwd: Path | None = None) -> subprocess.CompletedProcess:
    env = os.environ.copy()
    if env_extra:
        env.update(env_extra)
    return subprocess.run(
        ["bash", str(INSTALL_SH), *args],
        cwd=str(cwd or REPO_ROOT),
        env=env,
        capture_output=True,
        text=True,
    )


class TestF2aInstallerAndCore(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="pm-f2a-")
        self.tmp = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_idempotency_twice_zero_diff_and_sdd_coexistence(self) -> None:
        proj = self.tmp / "proj_idemp"
        proj.mkdir()
        agents_md = proj / "AGENTS.md"
        agents_md.write_text(
            "# Regras do Projeto\n\n<!-- sdd-template:begin -->\nBloco SDD preservado.\n<!-- sdd-template:end -->\n",
            encoding="utf-8",
        )

        p1 = _run_install("--project", str(proj))
        self.assertEqual(p1.returncode, 0, p1.stdout + p1.stderr)
        snap1 = _snapshot_tree(proj)

        # Segunda execução DEVE gerar zero diff em toda a árvore!
        p2 = _run_install("--project", str(proj))
        self.assertEqual(p2.returncode, 0, p2.stdout + p2.stderr)
        snap2 = _snapshot_tree(proj)
        self.assertEqual(snap1, snap2, "install.sh não é idempotente: segunda execução alterou arquivos")

        # Bloco SDD e texto do usuário preservados junto ao bloco PM
        content = agents_md.read_text(encoding="utf-8")
        self.assertIn("Bloco SDD preservado.", content)
        self.assertIn("<!-- pm-template:begin -->", content)
        self.assertEqual(content.count("<!-- pm-template:begin -->"), 1)

        # pmctl instalado dentro do projeto alvo funciona autonomamente
        p_ver = subprocess.run(
            [sys.executable, str(proj / "pm/scripts/pmctl.py"), "version", "--json"],
            capture_output=True,
            text=True,
        )
        self.assertEqual(p_ver.returncode, 0, p_ver.stdout + p_ver.stderr)
        self.assertTrue(json.loads(p_ver.stdout)["ok"])

    def test_never_leaks_template_dogfooding_pm_directory(self) -> None:
        # Pré-condição: o próprio repositório template DEVE ter dogfooding ativo em pm/estado/projeto.json
        self.assertTrue(
            (REPO_ROOT / "pm" / "estado" / "projeto.json").is_file(),
            "Dogfooding do pm-template deve estar inicializado em pm/estado/projeto.json",
        )
        self.assertTrue((REPO_ROOT / "pm" / "publicado" / "snapshot.json").is_file())

        proj = self.tmp / "proj_clean"
        proj.mkdir()
        p = _run_install("--project", str(proj))
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)

        # Garantia crítica: NENHUM dado de dogfooding do template pode vazar para o projeto alvo!
        for forbidden in ("estado", "eventos", "especificacoes", "metricas", "publicado", "regras.json", ".staging", "visoes"):
            self.assertFalse(
                (proj / "pm" / forbidden).exists(),
                f"VAZAMENTO CRÍTICO: pm/{forbidden} do template foi copiado para o projeto alvo!",
            )
        # Apenas prompts, scripts e templates devem estar presentes
        self.assertTrue((proj / "pm" / "prompts" / "_comum.md").is_file())
        self.assertTrue((proj / "pm" / "scripts" / "pmctl.py").is_file())
        self.assertTrue((proj / "pm" / "templates" / "regras.default.json").is_file())
        # Nenhum __pycache__ deve ter sido copiado
        self.assertFalse(list((proj / "pm" / "scripts").rglob("__pycache__")))

    def test_mode_filtering_and_orphan_cleanup(self) -> None:
        proj = self.tmp / "proj_modo"
        proj.mkdir()

        # Primeiro instala todos
        p1 = _run_install("--project", str(proj), "--modo", "standalone")
        self.assertEqual(p1.returncode, 0, p1.stdout + p1.stderr)
        self.assertTrue((proj / ".claude/skills/cz-pm-escopo/SKILL.md").is_file())
        self.assertTrue((proj / ".claude/skills/cz-pm-fechar-ciclo/SKILL.md").is_file())

        # Reinstala com --modo portfolio -> deve remover skills incompatíveis órfãs
        p2 = _run_install("--project", str(proj), "--modo", "portfolio")
        self.assertEqual(p2.returncode, 0, p2.stdout + p2.stderr)
        self.assertTrue((proj / ".claude/skills/cz-pm/SKILL.md").is_file())
        self.assertTrue((proj / ".claude/skills/cz-pm-setup/SKILL.md").is_file())
        self.assertFalse((proj / ".claude/skills/cz-pm-escopo").exists())
        self.assertFalse((proj / ".claude/skills/cz-pm-fechar-ciclo").exists())
        self.assertFalse((proj / "pm/prompts/20-escopo.md").exists())

    def test_global_install_dry_run_and_uninstall_preserves_user_data(self) -> None:
        fake_home = self.tmp / "fake_home"
        fake_home.mkdir()
        env = {"HOME": str(fake_home), "XDG_CONFIG_HOME": str(fake_home / ".config")}

        # Dry-run não cria absolutamente nada
        p_dry = _run_install("--global", "--dry-run", env_extra=env)
        self.assertEqual(p_dry.returncode, 0, p_dry.stdout + p_dry.stderr)
        self.assertEqual(list(fake_home.iterdir()), [])

        # Instalação global real nos 4 harnesses
        p_glob = _run_install("--global", env_extra=env)
        self.assertEqual(p_glob.returncode, 0, p_glob.stdout + p_glob.stderr)
        self.assertTrue((fake_home / ".pm-template/prompts/_comum.md").is_file())
        self.assertTrue((fake_home / ".pm-template/scripts/pmctl.py").is_file())
        self.assertTrue((fake_home / ".claude/skills/cz-pm/SKILL.md").is_file())
        self.assertTrue((fake_home / ".codex/skills/cz-pm/SKILL.md").is_file())
        self.assertTrue((fake_home / ".config/opencode/command/cz-pm.md").is_file())
        self.assertTrue((fake_home / ".gemini/config/skills/cz-pm/SKILL.md").is_file())

        # Uninstall em projeto preserva dados do usuário (pm/estado, pm/eventos, pm/especificacoes, pm/regras.json)
        proj = self.tmp / "proj_uninst"
        proj.mkdir()
        # Dry-run em escopo de projeto também não cria nada
        p_proj_dry = _run_install("--project", str(proj), "--dry-run")
        self.assertEqual(p_proj_dry.returncode, 0, p_proj_dry.stdout + p_proj_dry.stderr)
        self.assertEqual(list(proj.iterdir()), [])

        (proj / "pm/estado").mkdir(parents=True)
        (proj / "pm/estado/projeto.json").write_text('{"keep": true}\n', encoding="utf-8")
        (proj / "pm/eventos/atas").mkdir(parents=True)
        (proj / "pm/eventos/atas/ata.md").write_text("# Ata\n", encoding="utf-8")
        (proj / "pm/especificacoes").mkdir(parents=True)
        (proj / "pm/especificacoes/US-001.feature").write_text("Funcionalidade: Teste\n", encoding="utf-8")
        (proj / "AGENTS.md").write_text("# Meu repo\n", encoding="utf-8")

        self.assertEqual(_run_install("--project", str(proj)).returncode, 0)
        # P2-2: CLAUDE.md deve referenciar @AGENTS.md
        self.assertIn("@AGENTS.md", (proj / "CLAUDE.md").read_text(encoding="utf-8"))
        # P1-2: adaptador de 00-setup não chama --check-skill setup nem duplica caminho de pmctl
        setup_skill = (proj / ".claude/skills/cz-pm-setup/SKILL.md").read_text(encoding="utf-8")
        self.assertNotIn("--check-skill setup", setup_skill)
        self.assertNotIn("(ou `python3 pm/scripts/pmctl.py`", setup_skill)

        p_un = _run_install("--project", str(proj), "--uninstall")
        self.assertEqual(p_un.returncode, 0, p_un.stdout + p_un.stderr)

        self.assertFalse((proj / "pm/prompts").exists())
        self.assertFalse((proj / "pm/scripts").exists())
        self.assertFalse((proj / ".claude/skills/cz-pm").exists())
        self.assertFalse((proj / "CLAUDE.md").exists())
        self.assertTrue((proj / "pm/estado/projeto.json").is_file())
        self.assertTrue((proj / "pm/eventos/atas/ata.md").is_file())
        self.assertTrue((proj / "pm/especificacoes/US-001.feature").is_file())
        agents_after = (proj / "AGENTS.md").read_text(encoding="utf-8")
        self.assertIn("# Meu repo", agents_after)
        self.assertNotIn("<!-- pm-template:begin -->", agents_after)

    def test_f2a_prompts_contract_coherence(self) -> None:
        required = [
            "roteador.md",
            "00-setup.md",
            "20-escopo.md",
            "21-priorizar.md",
            "22-planejar.md",
            "33-fechar-ciclo.md",
        ]
        for fname in required:
            p = REPO_ROOT / "prompts" / fname
            self.assertTrue(p.is_file(), f"Prompt obrigatório ausente: {fname}")
            txt = p.read_text(encoding="utf-8")
            self.assertIn("_comum.md", txt, f"{fname} deve exigir leitura de _comum.md")
            self.assertNotIn("--patch", txt, f"{fname} usa flag inexistente --patch (apply usa argumento posicional)")
            if fname not in ("roteador.md", "00-setup.md"):
                self.assertIn("E_MODE_MISMATCH", txt, f"{fname} deve verificar guarda de modo E_MODE_MISMATCH")

    def test_e2e_core_cycle_on_installed_pulsecare(self) -> None:
        """Instala pm-template sobre cópia do PulseCare e percorre o ciclo F2a via pm/scripts/pmctl.py."""
        proj = self.tmp / "pulsecare_e2e"
        shutil.copytree(VALID_SCENARIO, proj)

        p_inst = _run_install("--project", str(proj))
        self.assertEqual(p_inst.returncode, 0, p_inst.stdout + p_inst.stderr)

        pmctl = proj / "pm/scripts/pmctl.py"

        def run_local(*args: str) -> dict:
            r = subprocess.run(
                [sys.executable, str(pmctl), *args, "--root", str(proj), "--agora", "2026-10-16T00:00:00Z", "--json"],
                capture_output=True,
                text=True,
            )
            self.assertEqual(r.returncode, 0, f"Falhou {args}: {r.stdout} {r.stderr}")
            env = json.loads(r.stdout)
            self.assertTrue(env["ok"], f"Envelope ok=False em {args}: {env}")
            return env["data"]

        # 1. Roteador & validação inicial
        run_local("validate")
        nxt = run_local("next")
        self.assertEqual(nxt["modo"], "integrado")

        # 2. Priorização RICE+WSJF
        rw = run_local("calc", "rice-wsjf", "--tipo", "story")
        self.assertGreaterEqual(len(rw["por_nivel"]["story"]["ranking"]), 3)

        # 3. Planejamento PERT + CPM + Forecast
        run_local("calc", "pert")
        run_local("plan")
        fc = run_local("forecast", "--mode", "beta_pert", "--seed", "42")
        self.assertGreater(fc["p85_semanas"], 0)

        # 4. Fechamento de ciclo + export snapshot + validação final
        run_local(
            "metrics", "fechar-ciclo",
            "--ciclo", "2026-C03", "--inicio", "2026-10-05", "--fim", "2026-10-16",
            "--bugs-abertos", "0", "--bugs-fechados", "1", "--scope-creep", "0",
            "--commit",
        )
        snap_res = run_local("export", "snapshot", "--seed", "42", "--commit")
        self.assertEqual(snap_res["snapshot"]["projeto_id"], "pulsecare")
        run_local("validate")

        # P2-10: rodar fechar-ciclo duas vezes com o mesmo ciclo deve falhar com E_DUP sem duplicar linha
        r_dup = subprocess.run(
            [
                sys.executable, str(pmctl), "metrics", "fechar-ciclo",
                "--ciclo", "2026-C03", "--inicio", "2026-10-05", "--fim", "2026-10-16",
                "--commit", "--root", str(proj), "--agora", "2026-10-16T00:00:00Z", "--json",
            ],
            capture_output=True,
            text=True,
        )
        self.assertEqual(r_dup.returncode, 1)
        self.assertEqual({e["code"] for e in json.loads(r_dup.stdout)["errors"]}, {E_DUP})

    def test_prompt_cli_commands_validated_against_real_argparse(self) -> None:
        """P2-7: extrai toda invocação python3 pm/scripts/pmctl.py dos prompts e valida no _build_parser real."""
        parser = _build_parser()
        checked = 0
        cmd_re = re.compile(r"python3\s+pm/scripts/pmctl\.py\s+([^\n`]+)")
        for md in sorted((REPO_ROOT / "prompts").glob("*.md")):
            text = md.read_text(encoding="utf-8")
            # Junta continuações de linha com '\'
            joined = re.sub(r"\\\n\s*", " ", text)
            for match in cmd_re.finditer(joined):
                raw_args = match.group(1).strip()
                # Remove redirecionamentos shell (>/dev/null, >&2, ||, etc.)
                raw_args = re.split(r"\s*(?:>&|>/|\|\||&&|;|\))", raw_args)[0].strip()
                if not raw_args or "<subcomando>" in raw_args:
                    continue
                # Substitui placeholders angulares/variáveis shell por valores sintaticamente válidos
                clean = re.sub(r"<N>", "1", raw_args)
                clean = re.sub(r"<inteiro>", "42", clean)
                clean = re.sub(r"<YYYY-Cnn>|<ciclo>", "2026-C01", clean)
                clean = re.sub(r"<YYYY-MM-DD>", "2026-10-16", clean)
                clean = re.sub(r"<[^>]+>", "dummy", clean)
                clean = re.sub(r'"?\$[A-Za-z_][A-Za-z0-9_]*"?', "/tmp/dummy", clean)
                clean = clean.replace("...", "dummy")
                argv = shlex.split(clean)
                try:
                    parser.parse_args(argv)
                except Exception as exc:
                    self.fail(f"Comando CLI inválido em {md.name}: 'pmctl.py {raw_args}' (argv={argv}) -> {exc}")
                checked += 1
        self.assertGreaterEqual(checked, 20, "Esperava validar >= 20 comandos pmctl reais nos prompts")

    def test_mode_guard_e_mode_mismatch_and_router_installed_awareness(self) -> None:
        """P1-2, P1-4, P2-7: --check-skill setup sem estado passa; portfolio recusa escopo; next sinaliza skills instaladas."""
        # 1. --check-skill setup sem projeto.json deve passar
        empty = self.tmp / "empty_proj"
        empty.mkdir()
        r_setup = subprocess.run(
            [sys.executable, str(REPO_ROOT / "scripts/pmctl.py"), "next", "--check-skill", "setup", "--root", str(empty), "--json"],
            capture_output=True, text=True,
        )
        self.assertEqual(r_setup.returncode, 0, r_setup.stdout)

        # 2. Projeto portfolio recusando --check-skill escopo com E_MODE_MISMATCH
        pf = self.tmp / "pf_proj"
        (pf / "pm/estado").mkdir(parents=True)
        (pf / "pm/estado/projeto.json").write_text(json.dumps({"modo": "portfolio"}), encoding="utf-8")
        r_mm = subprocess.run(
            [sys.executable, str(REPO_ROOT / "scripts/pmctl.py"), "next", "--check-skill", "escopo", "--root", str(pf), "--json"],
            capture_output=True, text=True,
        )
        self.assertEqual(r_mm.returncode, 1)
        self.assertEqual({e["code"] for e in json.loads(r_mm.stdout)["errors"]}, {E_MODE_MISMATCH})

        # 3. Roteador ciente de prompts instalados (P1-4): detecta que 'saude' ainda não está em pm/prompts na F2a
        proj = self.tmp / "pulsecare_inst"
        shutil.copytree(VALID_SCENARIO, proj)
        self.assertEqual(_run_install("--project", str(proj)).returncode, 0)
        r_nxt = subprocess.run(
            [sys.executable, str(proj / "pm/scripts/pmctl.py"), "next", "--root", str(proj), "--agora", "2026-10-16T00:00:00Z", "--json"],
            capture_output=True, text=True,
        )
        self.assertEqual(r_nxt.returncode, 0, r_nxt.stdout)
        ndata = json.loads(r_nxt.stdout)["data"]
        self.assertIn("skills_instaladas", ndata)
        if not (proj / "pm/prompts/32-saude.md").is_file():
            self.assertFalse(ndata["proximo_comando_instalado"])

    def test_dogfooding_git_immutability_precommit_hook_and_worktree_check(self) -> None:
        """P1-5 + P2-5 + P2-6: clona pm/ de dogfooding num repo Git real, testa check-events --worktree e bloqueio no pre-commit."""
        repo = self.tmp / "dogfood_git_test"
        repo.mkdir()
        shutil.copytree(REPO_ROOT / "pm", repo / "pm", ignore=shutil.ignore_patterns(".staging", "visoes", "__pycache__"))
        shutil.copytree(REPO_ROOT / "scripts", repo / "scripts", ignore=shutil.ignore_patterns("__pycache__"))

        subprocess.run(["git", "-C", str(repo), "init", "-b", "main"], check=True, capture_output=True)
        subprocess.run(["git", "-C", str(repo), "config", "user.email", "dogfood@example.com"], check=True)
        subprocess.run(["git", "-C", str(repo), "config", "user.name", "Dogfood Test"], check=True)
        subprocess.run(["git", "-C", str(repo), "add", "."], check=True)
        subprocess.run(["git", "-C", str(repo), "commit", "-m", "initial dogfooding"], check=True, capture_output=True)

        # Instala o hook exatamente usando git rev-parse --git-path hooks (P2-5)
        hooks_dir = subprocess.run(
            ["git", "-C", str(repo), "rev-parse", "--git-path", "hooks"],
            check=True, capture_output=True, text=True,
        ).stdout.strip()
        hook_path = (repo / hooks_dir / "pre-commit")
        hook_path.parent.mkdir(parents=True, exist_ok=True)
        hook_path.write_text(
            "#!/usr/bin/env bash\nset -euo pipefail\npython3 scripts/pmctl.py check-events --staged --json >/dev/null\n",
            encoding="utf-8",
        )
        hook_path.chmod(0o755)

        dec = repo / "pm/eventos/decisoes/DEC-0001-dogfooding-marco-v1.md"
        self.assertTrue(dec.is_file(), "Evento DEC-0001 do dogfooding deve existir")
        dec.write_text("# Adulterado sem novo evento\n", encoding="utf-8")

        # P2-6: --worktree detecta a adulteração MESMO ANTES de git add!
        r_wt = subprocess.run(
            [sys.executable, str(repo / "scripts/pmctl.py"), "check-events", "--worktree", "--root", str(repo), "--json"],
            capture_output=True, text=True,
        )
        self.assertEqual(r_wt.returncode, 1)
        self.assertEqual({e["code"] for e in json.loads(r_wt.stdout)["errors"]}, {E_IMMUTABLE})

        # P1-5: git commit DEVE ser bloqueado pelo pre-commit hook!
        subprocess.run(["git", "-C", str(repo), "add", str(dec)], check=True)
        r_commit = subprocess.run(
            ["git", "-C", str(repo), "commit", "-m", "tentativa de adulterar evento"],
            capture_output=True, text=True,
        )
        self.assertNotEqual(r_commit.returncode, 0, "Hook pre-commit deveria ter bloqueado o commit de evento adulterado!")

    def test_symlink_claude_md_and_agents_md_both_directions_p1_a(self) -> None:
        """P1-A: symlinks CLAUDE.md -> AGENTS.md e AGENTS.md -> CLAUDE.md nunca apagam regras PM."""
        # Sentido 1: CLAUDE.md -> AGENTS.md
        p1 = self.tmp / "sym_c_to_a"
        p1.mkdir()
        (p1 / "AGENTS.md").write_text("# Base\n", encoding="utf-8")
        (p1 / "CLAUDE.md").symlink_to("AGENTS.md")
        r1 = _run_install("--project", str(p1))
        self.assertEqual(r1.returncode, 0, r1.stdout + r1.stderr)
        txt1 = (p1 / "AGENTS.md").read_text(encoding="utf-8")
        self.assertIn("nunca edite JSONs diretamente", txt1)
        self.assertNotIn("@AGENTS.md", txt1)
        self.assertTrue((p1 / "CLAUDE.md").is_symlink())
        # Uninstall preserva arquivo base e symlink
        self.assertEqual(_run_install("--project", str(p1), "--uninstall").returncode, 0)
        self.assertIn("# Base", (p1 / "AGENTS.md").read_text(encoding="utf-8"))
        self.assertNotIn("pm-template:begin", (p1 / "AGENTS.md").read_text(encoding="utf-8"))

        # Sentido 2: AGENTS.md -> CLAUDE.md
        p2 = self.tmp / "sym_a_to_c"
        p2.mkdir()
        (p2 / "CLAUDE.md").write_text("# Base Claude\n", encoding="utf-8")
        (p2 / "AGENTS.md").symlink_to("CLAUDE.md")
        r2 = _run_install("--project", str(p2))
        self.assertEqual(r2.returncode, 0, r2.stdout + r2.stderr)
        txt2 = (p2 / "CLAUDE.md").read_text(encoding="utf-8")
        self.assertIn("nunca edite JSONs diretamente", txt2)
        self.assertNotIn("@AGENTS.md", txt2)

        # Caso 3: CLAUDE.md já importa @AGENTS.md fora dos marcadores -> não duplica
        p3 = self.tmp / "claude_has_import"
        p3.mkdir()
        (p3 / "CLAUDE.md").write_text("# Projeto\n@AGENTS.md\n", encoding="utf-8")
        self.assertEqual(_run_install("--project", str(p3)).returncode, 0)
        txt3 = (p3 / "CLAUDE.md").read_text(encoding="utf-8")
        self.assertEqual(txt3.count("@AGENTS.md"), 1)
        self.assertNotIn("pm-template-claude:begin", txt3)

    def test_install_hook_deterministic_and_unborn_head_warning_p1_b(self) -> None:
        """P1-B: W_SEM_HISTORICO_GIT sem HEAD; pmctl check-events --install-hook insere antes de exit 0 e recusa hook Python."""
        repo = self.tmp / "hook_det"
        repo.mkdir()
        shutil.copytree(REPO_ROOT / "pm", repo / "pm", ignore=shutil.ignore_patterns(".staging", "visoes", "__pycache__"))
        shutil.copytree(REPO_ROOT / "scripts", repo / "scripts", ignore=shutil.ignore_patterns("__pycache__"))
        subprocess.run(["git", "-C", str(repo), "init", "-b", "main"], check=True, capture_output=True)
        subprocess.run(["git", "-C", str(repo), "config", "user.email", "t@example.com"], check=True)
        subprocess.run(["git", "-C", str(repo), "config", "user.name", "Test"], check=True)

        # Sem commit inicial -> worktree emite W_SEM_HISTORICO_GIT
        r_nohead = subprocess.run(
            [sys.executable, str(repo / "scripts/pmctl.py"), "check-events", "--worktree", "--root", str(repo), "--json"],
            capture_output=True, text=True,
        )
        self.assertEqual(r_nohead.returncode, 0)
        self.assertEqual({w["code"] for w in json.loads(r_nohead.stdout)["warnings"]}, {W_SEM_HISTORICO_GIT})

        # Hook existente terminando com 'exit 0' -> --install-hook insere ANTES de exit 0
        hook_file = repo / ".git/hooks/pre-commit"
        hook_file.write_text("#!/usr/bin/env bash\necho 'custom hook'\nexit 0\n", encoding="utf-8")
        hook_file.chmod(0o755)
        r_inst = subprocess.run(
            [sys.executable, str(repo / "scripts/pmctl.py"), "check-events", "--install-hook", "--root", str(repo), "--json"],
            capture_output=True, text=True,
        )
        self.assertEqual(r_inst.returncode, 0, r_inst.stdout)
        hook_txt = hook_file.read_text(encoding="utf-8")
        self.assertLess(hook_txt.index("# pm-template:begin"), hook_txt.index("exit 0"))

        # Commit inicial passa, mas adulterar evento DEVE ser bloqueado mesmo com 'exit 0' no final do hook!
        subprocess.run(["git", "-C", str(repo), "add", "."], check=True)
        subprocess.run(["git", "-C", str(repo), "commit", "-m", "init"], check=True, capture_output=True)
        dec = repo / "pm/eventos/decisoes/DEC-0002-revisao-marco-v1.md"
        dec.write_text("# Adulterado\n", encoding="utf-8")
        subprocess.run(["git", "-C", str(repo), "add", str(dec)], check=True)
        r_blk = subprocess.run(["git", "-C", str(repo), "commit", "-m", "bad"], capture_output=True, text=True)
        self.assertNotEqual(r_blk.returncode, 0)

        # Uninstall remove bloco preservando hook original
        r_un = subprocess.run(
            [sys.executable, str(repo / "scripts/pmctl.py"), "check-events", "--uninstall-hook", "--root", str(repo), "--json"],
            capture_output=True, text=True,
        )
        self.assertEqual(r_un.returncode, 0, r_un.stdout)
        after_un = hook_file.read_text(encoding="utf-8")
        self.assertIn("custom hook", after_un)
        self.assertNotIn("# pm-template:begin", after_un)

        # Hook Python -> recusa segura com E_SCHEMA sem corromper
        hook_file.write_text("#!/usr/bin/env python3\nprint('py hook')\n", encoding="utf-8")
        r_py = subprocess.run(
            [sys.executable, str(repo / "scripts/pmctl.py"), "check-events", "--install-hook", "--root", str(repo), "--json"],
            capture_output=True, text=True,
        )
        self.assertEqual(r_py.returncode, 1)
        self.assertEqual({e["code"] for e in json.loads(r_py.stdout)["errors"]}, {E_SCHEMA})
        self.assertEqual(hook_file.read_text(encoding="utf-8"), "#!/usr/bin/env python3\nprint('py hook')\n")

    def test_render_report_refuses_overwrite_existing_event_p2_c_and_custom_prefix_p2_f(self) -> None:
        proj = self.tmp / "render_imm"
        shutil.copytree(VALID_SCENARIO, proj)
        tpl = proj / "tpl.md"
        tpl.write_text("Projeto {{meta.projeto_nome}}.\n", encoding="utf-8")
        existing = proj / "pm/eventos/decisoes/DEC-0001.md"
        existing.parent.mkdir(parents=True, exist_ok=True)
        existing.write_text("# Original\n", encoding="utf-8")

        r_ow = subprocess.run(
            [
                sys.executable, str(REPO_ROOT / "scripts/pmctl.py"), "calc", "render-report",
                "--template", str(tpl), "--out", str(existing), "--root", str(proj),
                "--agora", "2026-10-16T00:00:00Z", "--json",
            ],
            capture_output=True, text=True,
        )
        self.assertEqual(r_ow.returncode, 1)
        self.assertEqual({e["code"] for e in json.loads(r_ow.stdout)["errors"]}, {E_IMMUTABLE})
        self.assertEqual(existing.read_text(encoding="utf-8"), "# Original\n")

        # P2-F: PM_PREFIX customizado refletido em pmctl next
        env = os.environ.copy()
        env["PM_PREFIX"] = "meu-pm"
        r_pref = subprocess.run(
            [sys.executable, str(REPO_ROOT / "scripts/pmctl.py"), "next", "--root", str(proj), "--agora", "2026-10-16T00:00:00Z", "--json"],
            capture_output=True, text=True, env=env,
        )
        self.assertEqual(r_pref.returncode, 0)
        self.assertTrue(json.loads(r_pref.stdout)["data"]["proximo_comando"].startswith("/meu-pm-"))


if __name__ == "__main__":
    unittest.main()
