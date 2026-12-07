/**
 * Apresentador fino Danger.js sobre `python3 pm/scripts/pmctl.py pr-check --json`.
 *
 * Regras de negócio vivem EXCLUSIVAMENTE em `pm/scripts/pmctl.py` (motor único).
 * Este arquivo apenas coleta metadados do PR via Danger, grava JSON em tmpdir,
 * chama `pmctl pr-check` via `execFileSync` (sem shell — imune a command injection)
 * e traduz `falhas`/`avisos`/`infos` para `fail()`/`warn()`/`message()`.
 */
"use strict";

const { execFileSync } = require("child_process");
const fs = require("fs");
const os = require("os");
const path = require("path");

function parseCoverageEnv(raw) {
  if (raw === undefined || raw === null) return undefined;
  const trimmed = String(raw).trim();
  if (!trimmed) return undefined;
  if (trimmed.startsWith("{")) {
    try {
      const parsed = JSON.parse(trimmed);
      if (parsed && typeof parsed === "object") return parsed;
    } catch (_) {
      return undefined;
    }
  }
  const num = Number(trimmed);
  if (Number.isFinite(num)) {
    return { total: { lines: { pct: num } } };
  }
  return undefined;
}

function buildPrPayloadFromDanger(dangerObj) {
  const gh = (dangerObj && dangerObj.github) || {};
  const pr = gh.pr || {};
  const git = (dangerObj && dangerObj.git) || {};
  const changed = []
    .concat(git.created_files || [])
    .concat(git.modified_files || [])
    .concat(git.deleted_files || []);
  const reviews = Array.isArray(gh.reviews)
    ? gh.reviews.map((r) => ({
        author: (r && r.user && r.user.login) || (r && r.author) || "",
        state: (r && r.state) || "",
      }))
    : [];

  const payload = {
    pr: {
      title: String(pr.title || ""),
      body: String(pr.body || ""),
      additions: Number(pr.additions || 0),
      deletions: Number(pr.deletions || 0),
    },
    changed_files: Array.from(new Set(changed.map(String))).sort(),
    reviews,
  };

  const cov = parseCoverageEnv(process.env.PM_COVERAGE);
  if (cov !== undefined) payload.coverage = cov;
  const baseCov = parseCoverageEnv(process.env.PM_BASE_COVERAGE);
  if (baseCov !== undefined) payload.base_coverage = baseCov;
  return payload;
}

function runPmPrCheck(opts) {
  const rootDir = (opts && opts.rootDir) || process.env.PM_ROOT || process.cwd();
  const pmctlPath =
    (opts && opts.pmctlPath) ||
    process.env.PMCTL_PATH ||
    path.join(rootDir, "pm", "scripts", "pmctl.py");
  const failFn = (opts && opts.fail) || (typeof fail === "function" ? fail : () => {});
  const warnFn = (opts && opts.warn) || (typeof warn === "function" ? warn : () => {});
  const msgFn = (opts && opts.message) || (typeof message === "function" ? message : () => {});

  let inputPath = (opts && opts.inputPath) || process.env.PM_PR_INPUT_PATH || "";
  let tmpDir = null;

  try {
    if (!inputPath) {
      tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), "pm-danger-"));
      inputPath = path.join(tmpDir, "pr-input.json");
      const payload = buildPrPayloadFromDanger(
        (opts && opts.danger) || (typeof danger !== "undefined" ? danger : {})
      );
      fs.writeFileSync(inputPath, JSON.stringify(payload, null, 2) + "\n", "utf8");
    }

    const args = [pmctlPath, "pr-check", "--root", rootDir, "--input", inputPath, "--json"];
    if (process.env.PM_AGORA) {
      args.push("--agora", process.env.PM_AGORA);
    }

    let stdout = "";
    try {
      stdout = execFileSync("python3", args, {
        encoding: "utf8",
        stdio: ["ignore", "pipe", "pipe"],
      });
    } catch (err) {
      // pmctl retorna exit code 1 em falhas de domínio com envelope JSON válido em stdout
      if (err && typeof err.stdout === "string" && err.stdout.trim().startsWith("{")) {
        stdout = err.stdout;
      } else {
        const stderr = (err && err.stderr) ? String(err.stderr).trim() : String(err);
        failFn(`Erro ao executar pmctl pr-check: ${stderr}`);
        return { ok: false, error: stderr };
      }
    }

    let envelope;
    try {
      envelope = JSON.parse(stdout);
    } catch (parseErr) {
      failFn(`Saída JSON inválida do pmctl pr-check: ${parseErr.message}`);
      return { ok: false, error: parseErr.message };
    }

    const data = envelope.data || {};
    const falhas = Array.isArray(data.falhas) ? data.falhas : [];
    const avisos = Array.isArray(data.avisos) ? data.avisos : [];
    const infos = Array.isArray(data.informacoes)
      ? data.informacoes
      : Array.isArray(data.infos)
      ? data.infos
      : [];

    for (const f of falhas) {
      failFn(`[${f.regra || "pr-check"}] ${f.mensagem || JSON.stringify(f)}`);
    }
    if (falhas.length === 0 && envelope.ok === false && Array.isArray(envelope.errors)) {
      for (const e of envelope.errors) {
        failFn(`[${e.code || "E_PR_CHECK"}] ${e.msg || JSON.stringify(e)}`);
      }
    }
    for (const a of avisos) {
      warnFn(`[${a.regra || "aviso"}] ${a.mensagem || JSON.stringify(a)}`);
    }
    for (const info of infos) {
      msgFn(String(info));
    }

    return envelope;
  } finally {
    if (tmpDir) {
      fs.rmSync(tmpDir, { recursive: true, force: true });
    }
  }
}

// Execução automática quando carregado pelo runtime do Danger.js (fail/warn/message globais)
if (typeof danger !== "undefined" && typeof fail === "function") {
  runPmPrCheck({});
}

module.exports = { buildPrPayloadFromDanger, runPmPrCheck };
