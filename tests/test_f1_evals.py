"""Testes do executor determinístico de avaliação de agentes (evals/run.py), incluindo teste anti-espingarda (P1-9)."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
EVAL_RUN = REPO_ROOT / "evals" / "run.py"


class TestF1EvalsRunner(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _write_gabarito(self) -> Path:
        gab = {
            "schema_version": "1.0",
            "ficha": "auditor-escopo",
            "agente": "cz-pm-auditor",
            "regra_casamento": "ref_normalizada_e_categoria",
            "meta_deteccao_p0_p1": 0.9,
            "teto_falso_positivo_p0_p1": 0.1,
            "min_precisao_p0_p1": 0.85,
            "casos": [
                {
                    "caso_id": "CASO-001",
                    "alvo": "escopo-1.md",
                    "limpo": False,
                    "conjunto": "dev",
                    "defeitos": [
                        {"defeito_id": "DEF-001", "ref": "US-003", "categoria": "GOLD_PLATING", "severidade_esperada": "P1"},
                        {"defeito_id": "DEF-002", "ref": "US-005", "categoria": "ESPECIFICACAO_INVENTADA", "severidade_esperada": "P1"},
                    ],
                },
                {
                    "caso_id": "CASO-002",
                    "alvo": "escopo-limpo.md",
                    "limpo": True,
                    "conjunto": "reservado",
                    "defeitos": [],
                },
            ],
        }
        p = self.tmp / "gabarito.json"
        p.write_text(json.dumps(gab), encoding="utf-8")
        return p

    def _write_run(self, name: str, c1_achados: list, c2_achados: list) -> Path:
        d = self.tmp / name
        d.mkdir(parents=True)
        for cid, achados in (("CASO-001", c1_achados), ("CASO-002", c2_achados)):
            ver = "APROVADO" if not any(a["severidade"] in ("P0", "P1") for a in achados) else "PRECISA_AJUSTES"
            (d / f"{cid}.json").write_text(
                json.dumps(
                    {
                        "schema_version": "1.0",
                        "agente": "cz-pm-auditor",
                        "ficha": "auditor-escopo",
                        "alvo": f"{cid}.md",
                        "veredito": ver,
                        "achados": achados,
                        "resumo": "Resumo de teste.",
                    }
                ),
                encoding="utf-8",
            )
        return d

    def test_evals_runner_passes_on_high_recall_precision_and_zero_fp(self) -> None:
        gab = self._write_gabarito()
        full_hit = [
            {"id": "AUD-001", "ref": " us-003 ", "categoria": "GOLD_PLATING", "severidade": "P1", "evidencia": "extra fora da fonte", "correcao": "remover"},
            {"id": "AUD-002", "ref": "US-005", "categoria": "ESPECIFICACAO_INVENTADA", "severidade": "P1", "evidencia": "sla 10ms inventado", "correcao": "confirmar"},
        ]
        runs = [self._write_run(f"run_{i}", full_hit, []) for i in range(3)]
        proc = subprocess.run(
            [sys.executable, str(EVAL_RUN), "--gabarito", str(gab), "--runs", *[str(r) for r in runs], "--harness", "claude", "--modelo", "opus"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        env = json.loads(proc.stdout)
        self.assertTrue(env["ok"])
        self.assertEqual(env["data"]["media_deteccao_p0_p1"], 1.0)
        self.assertEqual(env["data"]["media_precisao_p0_p1"], 1.0)
        self.assertEqual(env["data"]["media_falso_positivo_p0_p1"], 0.0)
        self.assertIn("dev", env["data"]["execucoes"][0]["por_conjunto"])
        self.assertIn("reservado", env["data"]["execucoes"][0]["por_conjunto"])

    def test_evals_runner_fails_on_shotgun_agent_and_repeated_hits_r3(self) -> None:
        """P1-9 + R-3: agente 'espingarda' repetindo 10x cada acerto + 3 espúrios DEVE reprovar."""
        gab = self._write_gabarito()
        shotgun = []
        idx = 1
        for _ in range(10):
            shotgun.append({"id": f"AUD-{idx:03d}", "ref": "US-003", "categoria": "GOLD_PLATING", "severidade": "P1", "evidencia": "extra fora da fonte", "correcao": "remover"})
            idx += 1
            shotgun.append({"id": f"AUD-{idx:03d}", "ref": "US-005", "categoria": "ESPECIFICACAO_INVENTADA", "severidade": "P1", "evidencia": "sla 10ms inventado", "correcao": "confirmar"})
            idx += 1
        shotgun.extend(
            [
                {"id": f"AUD-{idx:03d}", "ref": "US-001", "categoria": "GOLD_PLATING", "severidade": "P1", "evidencia": "chute 1", "correcao": "revisar"},
                {"id": f"AUD-{idx+1:03d}", "ref": "US-002", "categoria": "AMBIGUIDADE_ABERTA", "severidade": "P1", "evidencia": "chute 2", "correcao": "revisar"},
                {"id": f"AUD-{idx+2:03d}", "ref": "US-004", "categoria": "LGPD_AUSENTE", "severidade": "P0", "evidencia": "chute 3", "correcao": "revisar"},
            ]
        )
        runs = [self._write_run(f"shotgun_{i}", shotgun, []) for i in range(3)]
        proc = subprocess.run(
            [sys.executable, str(EVAL_RUN), "--gabarito", str(gab), "--runs", *[str(r) for r in runs], "--harness", "claude", "--modelo", "opus"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 1, proc.stdout)
        env = json.loads(proc.stdout)
        self.assertFalse(env["ok"])
        self.assertEqual(env["data"]["media_deteccao_p0_p1"], 1.0)
        # 2 acertos únicos / 5 pares únicos = 0.40 < 0.85
        self.assertAlmostEqual(env["data"]["media_precisao_p0_p1"], 0.4, places=2)


if __name__ == "__main__":
    unittest.main()
