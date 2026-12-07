"""Utilitários de I/O estrito (JSON canônico, escrita atômica, datas UTC compatíveis Python 3.9+)."""
from __future__ import annotations

import csv
import json
import os
import re
import tempfile
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from .errors import E_DUP, E_SCHEMA, PMDomainError

DATE_RE = re.compile(r"^([0-9]{4})-([0-9]{2})-([0-9]{2})$")
DATETIME_RE = re.compile(
    r"^([0-9]{4})-([0-9]{2})-([0-9]{2})T([0-9]{2}):([0-9]{2}):([0-9]{2})"
    r"(?:\.([0-9]{1,6}))?(Z|([+-])([0-9]{2}):([0-9]{2}))$"
)


def _reject_duplicate_keys(pairs: List[Tuple[str, Any]]) -> dict:
    result: dict = {}
    for key, value in pairs:
        if key in result:
            raise PMDomainError(
                E_DUP,
                f"Chave JSON duplicada detectada: '{key}'",
                f"/{escape_pointer(key)}",
            )
        result[key] = value
    return result


def escape_pointer(segment: str) -> str:
    return segment.replace("~", "~0").replace("/", "~1")


def join_pointer(base: str, segment: str) -> str:
    escaped = escape_pointer(str(segment))
    if not base or base == "/":
        return f"/{escaped}"
    return f"{base}/{escaped}"


def load_json_strict(path: Path) -> Any:
    try:
        raw = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise PMDomainError(E_SCHEMA, f"Não foi possível ler arquivo '{path}': {exc}", str(path))
    try:
        return json.loads(raw, object_pairs_hook=_reject_duplicate_keys)
    except PMDomainError:
        raise
    except json.JSONDecodeError as exc:
        raise PMDomainError(
            E_SCHEMA,
            f"JSON inválido em '{path}' (linha {exc.lineno}, coluna {exc.colno}): {exc.msg}",
            str(path),
        )


def dump_json_canonical(data: Any) -> str:
    return json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def write_json_atomic(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    content = dump_json_canonical(data)
    fd, tmp_name = tempfile.mkstemp(prefix=".pmctl-tmp-", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_name, path)
    except Exception:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)
        raise


def append_csv_rows_lf(csv_path: Path, header: List[str], rows: List[Dict[str, str]]) -> None:
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    exists = csv_path.is_file() and csv_path.stat().st_size > 0
    if exists:
        raw = csv_path.read_bytes()
        if raw and not raw.endswith(b"\n"):
            with csv_path.open("ab") as h_nl:
                h_nl.write(b"\n")
    with csv_path.open("a", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=header, lineterminator="\n")
        if not exists:
            writer.writeheader()
        for row in rows:
            writer.writerow(row)


def parse_iso_date(value: str) -> datetime:
    if not isinstance(value, str):
        raise ValueError("Formato de data inválido (esperado YYYY-MM-DD)")
    match = DATE_RE.match(value)
    if not match:
        raise ValueError("Formato de data inválido (esperado YYYY-MM-DD)")
    year, month, day = int(match.group(1)), int(match.group(2)), int(match.group(3))
    return datetime(year, month, day, tzinfo=timezone.utc)


def parse_iso_datetime(value: str) -> datetime:
    """Parsing manual RFC-3339/ISO-8601 com fuso obrigatório, idêntico em Python 3.9–3.13."""
    if not isinstance(value, str):
        raise ValueError("Formato date-time inválido (esperado ISO-8601 com fuso ou Z)")
    match = DATETIME_RE.match(value)
    if not match:
        raise ValueError("Formato date-time inválido (esperado ISO-8601 com fuso ou Z)")
    year = int(match.group(1))
    month = int(match.group(2))
    day = int(match.group(3))
    hour = int(match.group(4))
    minute = int(match.group(5))
    second = int(match.group(6))
    frac = match.group(7)
    micro = int(frac.ljust(6, "0")) if frac else 0

    tz_raw = match.group(8)
    if tz_raw == "Z":
        tz = timezone.utc
    else:
        sign = 1 if match.group(9) == "+" else -1
        tz_h = int(match.group(10))
        tz_m = int(match.group(11))
        if tz_h > 23 or tz_m > 59:
            raise ValueError(f"Deslocamento de fuso horário inválido: '{tz_raw}'")
        tz = timezone(timedelta(hours=sign * tz_h, minutes=sign * tz_m))

    dt = datetime(year, month, day, hour, minute, second, micro, tzinfo=tz)
    return dt.astimezone(timezone.utc)


def validate_timezone_name(tz_name: str) -> str:
    """Retorna 'ok', 'invalid' ou 'unverified' (quando base tzdata não está disponível, ex.: Windows)."""
    if tz_name == "UTC":
        return "ok"
    try:
        from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
    except ImportError:  # pragma: no cover
        return "unverified"
    # Detecta se o ambiente possui base tzdata funcional consultando UTC/Etc
    try:
        ZoneInfo("Etc/UTC")
    except Exception:
        return "unverified"
    try:
        ZoneInfo(tz_name)
        return "ok"
    except ZoneInfoNotFoundError:
        return "invalid"
    except Exception:
        return "unverified"


def is_valid_uuid(value: str) -> bool:
    if not isinstance(value, str):
        return False
    try:
        parsed = uuid.UUID(value)
        return str(parsed) == value.lower()
    except ValueError:
        return False


def resolve_now(agora: Optional[str]) -> datetime:
    if agora is None:
        return datetime.now(timezone.utc)
    return parse_iso_datetime(agora)


def find_pm_root(explicit_root: Optional[str] = None) -> Path:
    if explicit_root:
        candidate = Path(explicit_root).resolve()
        if (candidate / "pm" / "estado" / "projeto.json").is_file():
            return candidate
        if (candidate / "estado" / "projeto.json").is_file() and candidate.name == "pm":
            return candidate.parent
        return candidate

    current = Path.cwd().resolve()
    for directory in (current, *current.parents):
        if (directory / "pm" / "estado" / "projeto.json").is_file():
            return directory
    return current
