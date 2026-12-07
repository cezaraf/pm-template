"""Códigos de erro e aviso estáveis, códigos de saída e envelope JSON do pmctl."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional

EXIT_OK = 0
EXIT_DOMAIN = 1
EXIT_USAGE = 2
EXIT_INTERNAL = 3

E_SCHEMA = "E_SCHEMA"
E_SCHEMA_UNSUPPORTED = "E_SCHEMA_UNSUPPORTED"
E_VERSION = "E_VERSION"
E_DUP = "E_DUP"
E_REF = "E_REF"
E_OMP_ORDER = "E_OMP_ORDER"
E_TRANSITION = "E_TRANSITION"
E_DATE_ORDER = "E_DATE_ORDER"
E_CYCLE = "E_CYCLE"
E_OVERLOAD = "E_OVERLOAD"
E_IMMUTABLE = "E_IMMUTABLE"
E_DRIFT = "E_DRIFT"
E_NUMBER_UNGROUNDED = "E_NUMBER_UNGROUNDED"
E_STALE_SNAPSHOT = "E_STALE_SNAPSHOT"
E_MODE_MISMATCH = "E_MODE_MISMATCH"
E_USAGE = "E_USAGE"
E_INTERNAL = "E_INTERNAL"

ALL_ERROR_CODES = (
    E_SCHEMA,
    E_SCHEMA_UNSUPPORTED,
    E_VERSION,
    E_DUP,
    E_REF,
    E_OMP_ORDER,
    E_TRANSITION,
    E_DATE_ORDER,
    E_CYCLE,
    E_OVERLOAD,
    E_IMMUTABLE,
    E_DRIFT,
    E_NUMBER_UNGROUNDED,
    E_STALE_SNAPSHOT,
    E_MODE_MISMATCH,
    E_USAGE,
    E_INTERNAL,
)

W_RESP_EXTERNO = "W_RESP_EXTERNO"
W_GATILHO_RAID = "W_GATILHO_RAID"
W_CSV_DUP_IDENTICA = "W_CSV_DUP_IDENTICA"
W_INPUT_PROPOSTO = "W_INPUT_PROPOSTO"
W_CALIBRACAO_WSJF = "W_CALIBRACAO_WSJF"
W_FALLBACK_PERT = "W_FALLBACK_PERT"
W_SEM_DADO_METRICA = "W_SEM_DADO_METRICA"
W_SDD_HISTORICO_DUPLO = "W_SDD_HISTORICO_DUPLO"
W_TZ_NAO_VERIFICADO = "W_TZ_NAO_VERIFICADO"
W_SDD_AUSENTE = "W_SDD_AUSENTE"
W_SDD_STATUS_DIVERGENTE = "W_SDD_STATUS_DIVERGENTE"
W_ITEM_SEM_ESTIMATIVA = "W_ITEM_SEM_ESTIMATIVA"
W_SEM_HISTORICO_GIT = "W_SEM_HISTORICO_GIT"

ALL_WARNING_CODES = (
    W_RESP_EXTERNO,
    W_GATILHO_RAID,
    W_CSV_DUP_IDENTICA,
    W_INPUT_PROPOSTO,
    W_CALIBRACAO_WSJF,
    W_FALLBACK_PERT,
    W_SEM_DADO_METRICA,
    W_SDD_HISTORICO_DUPLO,
    W_TZ_NAO_VERIFICADO,
    W_SDD_AUSENTE,
    W_SDD_STATUS_DIVERGENTE,
    W_ITEM_SEM_ESTIMATIVA,
    W_SEM_HISTORICO_GIT,
)


@dataclass
class Issue:
    code: str
    msg: str
    path: str = "/"

    def to_dict(self) -> Dict[str, str]:
        return {"code": self.code, "msg": self.msg, "path": self.path}


class PMDomainError(Exception):
    def __init__(self, code: str, msg: str, path: str = "/") -> None:
        super().__init__(msg)
        self.issue = Issue(code=code, msg=msg, path=path)


class PMUsageError(Exception):
    def __init__(self, msg: str, path: str = "/") -> None:
        super().__init__(msg)
        self.issue = Issue(code=E_USAGE, msg=msg, path=path)


def make_envelope(
    ok: bool,
    data: Optional[Dict[str, Any]] = None,
    errors: Optional[List[Issue]] = None,
    warnings: Optional[List[Issue]] = None,
) -> Dict[str, Any]:
    return {
        "ok": ok,
        "data": data if data is not None else {},
        "errors": [e.to_dict() for e in (errors or [])],
        "warnings": [w.to_dict() for w in (warnings or [])],
    }
