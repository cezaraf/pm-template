#!/usr/bin/env python3
"""Executor isolado de avaliação real de agentes via CLI (Claude Code) + scoring via evals/run.py."""
from __future__ import annotations

import argparse
import concurrent.futures
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Tuple

ROOT = Path(__file__).resolve().parent.parent
AGENT_FILE_MAP = {
    "cz-pm-auditor": "auditor.md",
    "cz-pm-curador": "curador.md",
    "cz-pm-critico": "critico.md",
}


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:16]


def _extract_json(raw: str) -> str:
    text = raw.strip()
    m = re.search(r"```(?:json)?\s*(\{.*\})\s*```", text, flags=re.DOTALL)
    if m:
        return m.group(1).strip()
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end != -1 and end > start:
        return text[start : end + 1]
    return text


def _run_one(
    ficha: str,
    agente: str,
    comum_prompt: str,
    agent_prompt: str,
    ficha_prompt: str,
    caso: Dict[str, Any],
    case_text: str,
    out_file: Path,
    model: str,
    effort: str = "medium",
    harness: str = "claude-code",
) -> Tuple[str, bool, str]:
    prompt = (
        f"{comum_prompt}\n\n---\n\n{agent_prompt}\n\n---\n\n{ficha_prompt}\n\n---\n\n"
        f"# Artefato para Verificação\n"
        f"- **caso_id:** `{caso['caso_id']}`\n"
        f"- **alvo:** `{caso['alvo']}`\n"
        f"- **agente obrigatório no JSON:** `{agente}`\n"
        f"- **ficha obrigatória no JSON:** `{ficha}`\n\n"
        f"{case_text}\n\n"
        "IMPORTANTE: NÃO execute ferramentas nem leia arquivos do disco. Responda EXCLUSIVAMENTE com um único objeto JSON válido "
        "conforme `achados.schema.json` (schema_version=\"1.0\", agente, ficha, alvo, veredito, achados, resumo). Nenhum texto fora do JSON."
    )
    # P1-3: isolamento real em diretório vazio, sem MCPs e sem fontes de configuração do usuário/projeto
    with tempfile.TemporaryDirectory(prefix="pm-eval-iso-") as iso_dir:
        try:
            if harness == "claude-code":
                cmd = [
                    "claude",
                    "-p",
                    "--model",
                    model,
                    "--effort",
                    effort,
                    "--tools",
                    "",
                    "--strict-mcp-config",
                    "--setting-sources",
                    "",
                ]
            elif harness == "codex-cli":
                cmd = [
                    "codex",
                    "exec",
                    "--cd",
                    iso_dir,
                    "--skip-git-repo-check",
                    "--ephemeral",
                    "--ignore-user-config",
                    "--ignore-rules",
                    "--sandbox",
                    "read-only",
                    "-m",
                    model,
                    "-c",
                    f'model_reasoning_effort="{effort}"',
                    "--json",
                    "-",
                ]
            else:
                return caso["caso_id"], False, f"harness não suportado: {harness}"

            proc = subprocess.run(
                cmd,
                input=prompt,
                cwd=iso_dir,
                capture_output=True,
                text=True,
                timeout=120,
            )
        except subprocess.TimeoutExpired:
            out_file.parent.mkdir(parents=True, exist_ok=True)
            out_file.with_suffix(".raw.txt").write_text("TIMEOUT_EXPIRED (120s)\n", encoding="utf-8")
            return caso["caso_id"], False, "timeout (120s)"

    if proc.returncode != 0:
        out_file.parent.mkdir(parents=True, exist_ok=True)
        out_file.with_suffix(".raw.txt").write_text(proc.stdout + "\nSTDERR:\n" + proc.stderr, encoding="utf-8")
        return caso["caso_id"], False, f"{harness} exit {proc.returncode}: {(proc.stderr or proc.stdout)[:200]}"

    raw_response = proc.stdout
    if harness == "codex-cli":
        # Asserção mecânica de isolamento no JSONL: zero tool calls / zero command_execution
        agent_messages: List[str] = []
        forbidden_items: List[str] = []
        for line in proc.stdout.splitlines():
            line = line.strip()
            if not line.startswith("{"):
                continue
            try:
                ev = json.loads(line)
            except json.JSONDecodeError:
                continue
            item = ev.get("item")
            if isinstance(item, dict):
                itype = str(item.get("type", ""))
                if itype == "agent_message" and isinstance(item.get("text"), str):
                    agent_messages.append(item["text"])
                elif itype not in ("reasoning", ""):
                    forbidden_items.append(itype)
        if forbidden_items:
            out_file.parent.mkdir(parents=True, exist_ok=True)
            out_file.with_suffix(".raw.txt").write_text(
                f"VIOLACAO_ISOLAMENTO: {forbidden_items}\n" + proc.stdout, encoding="utf-8"
            )
            return caso["caso_id"], False, f"violação de isolamento (tool calls: {forbidden_items})"
        raw_response = agent_messages[-1] if agent_messages else ""

    extracted = _extract_json(raw_response)
    try:
        parsed = json.loads(extracted)
    except json.JSONDecodeError as exc:
        # P1-4: grava saída inválida como .raw.txt (nunca .json) para não contaminar pontuação
        out_file.parent.mkdir(parents=True, exist_ok=True)
        out_file.with_suffix(".raw.txt").write_text(raw_response or proc.stdout, encoding="utf-8")
        return caso["caso_id"], False, f"JSON inválido: {exc}"

    out_file.parent.mkdir(parents=True, exist_ok=True)
    out_file.write_text(json.dumps(parsed, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return caso["caso_id"], True, "ok"


def main() -> int:
    ap = argparse.ArgumentParser(description="Executa N rodadas isoladas de LLM sobre fichas de avaliação e pontua via evals/run.py.")
    ap.add_argument("--fichas", nargs="+", required=True)
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--harness", default="claude-code", choices=("claude-code", "codex-cli"))
    ap.add_argument("--model", default="claude-sonnet-4-6")
    ap.add_argument("--effort", default="medium", choices=("low", "medium", "high"))
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--out-base", default=str(ROOT / "evals" / "resultados"))
    args = ap.parse_args()

    out_base = Path(args.out_base)
    comum_path = ROOT / "prompts" / "_comum.md"
    comum_prompt = comum_path.read_text(encoding="utf-8")

    cli_bin = "claude" if args.harness == "claude-code" else "codex"
    ver_proc = subprocess.run([cli_bin, "--version"], capture_output=True, text=True, check=False)
    cli_version = ver_proc.stdout.strip() or "desconhecida"

    prompt_hashes: Dict[str, Any] = {"_comum.md": _sha256_file(comum_path), "fichas": {}}
    jobs: List[Tuple[str, str, str, str, str, Dict[str, Any], str, Path]] = []

    for ficha in args.fichas:
        gab_path = ROOT / "evals" / "defeitos-plantados" / ficha / "gabarito.json"
        gab = json.loads(gab_path.read_text(encoding="utf-8"))
        agente = gab["agente"]
        ag_path = ROOT / "prompts" / "agentes" / AGENT_FILE_MAP[agente]
        fi_path = ROOT / "prompts" / "fichas" / f"{ficha}.md"
        agent_prompt = ag_path.read_text(encoding="utf-8")
        ficha_prompt = fi_path.read_text(encoding="utf-8")
        prompt_hashes["fichas"][ficha] = {
            "agente": _sha256_file(ag_path),
            "ficha": _sha256_file(fi_path),
            "gabarito": _sha256_file(gab_path),
        }
        for run_idx in range(1, args.runs + 1):
            # P1-4: limpa diretório da execução antes de rodar (impede reutilização de JSON antigo)
            run_dir = out_base / ficha / f"run-{run_idx}"
            if run_dir.exists():
                shutil.rmtree(run_dir)
            run_dir.mkdir(parents=True, exist_ok=True)
            for caso in gab["casos"]:
                case_path = gab_path.parent / caso["alvo"]
                case_text = case_path.read_text(encoding="utf-8")
                out_file = run_dir / f"{caso['caso_id']}.json"
                jobs.append((ficha, agente, comum_prompt, agent_prompt, ficha_prompt, caso, case_text, out_file))

    print(
        f"Executando {len(jobs)} inferências isoladas ({len(args.fichas)} fichas x {args.runs} runs, harness={args.harness}, model={args.model}, effort={args.effort}, cli={cli_version})...",
        flush=True,
    )
    failures = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
        futs = [pool.submit(_run_one, *j, args.model, args.effort, args.harness) for j in jobs]
        for fut in concurrent.futures.as_completed(futs):
            try:
                cid, ok, msg = fut.result()
            except Exception as exc:
                failures += 1
                print(f"  EXCEPTION: {exc}", flush=True)
                continue
            if not ok:
                failures += 1
                print(f"  FAIL {cid}: {msg}", flush=True)

    print(f"Inferências concluídas (falhas de transporte/JSON/isolamento: {failures}). Pontuando via evals/run.py...", flush=True)
    iso_desc = (
        "cwd_vazio + --tools '' + --strict-mcp-config + --setting-sources '' + _comum.md incluido"
        if args.harness == "claude-code"
        else "cwd_vazio + --ephemeral + --ignore-user-config + --ignore-rules + --sandbox read-only + assert_zero_tool_calls_jsonl + _comum.md incluido"
    )
    summary: Dict[str, Any] = {
        "harness": args.harness,
        "cli_version": cli_version,
        "modelo": args.model,
        "effort": args.effort,
        "isolamento": iso_desc,
        "hashes_sha256": prompt_hashes,
        "runs": args.runs,
        "falhas_transporte_ou_isolamento": failures,
        "fichas": {},
    }
    all_ok = True
    for ficha in args.fichas:
        gab_path = ROOT / "evals" / "defeitos-plantados" / ficha / "gabarito.json"
        run_dirs = [str(out_base / ficha / f"run-{i}") for i in range(1, args.runs + 1)]
        p = subprocess.run(
            [
                sys.executable,
                str(ROOT / "evals" / "run.py"),
                "--gabarito",
                str(gab_path),
                "--runs",
                *run_dirs,
                "--harness",
                args.harness,
                "--modelo",
                args.model,
            ],
            capture_output=True,
            text=True,
        )
        env = json.loads(p.stdout)
        summary["fichas"][ficha] = env
        d = env.get("data", {})
        status = "PASS" if env.get("ok") else "FAIL"
        if not env.get("ok"):
            all_ok = False
        print(
            f"  [{status}] {ficha:18s} total={d.get('media_deteccao_p0_p1')} "
            f"dev={d.get('media_deteccao_dev')} res={d.get('media_deteccao_reservado')} "
            f"prec={d.get('media_precisao_p0_p1')} fp={d.get('media_falso_positivo_p0_p1')} "
            f"errs={len(env.get('errors', []))}",
            flush=True,
        )

    out_summary = out_base / "resumo.json"
    out_summary.parent.mkdir(parents=True, exist_ok=True)
    out_summary.write_text(json.dumps(summary, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return 0 if (all_ok and failures == 0) else 1


if __name__ == "__main__":
    raise SystemExit(main())
