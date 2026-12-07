"""Validador stdlib de um subconjunto declarado de JSON Schema 2020-12.

Recusa explicitamente (E_SCHEMA_UNSUPPORTED) qualquer palavra-chave fora do subconjunto
declarado, eliminando falsos positivos silenciosos.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Dict, List, Optional

from .errors import E_SCHEMA, E_SCHEMA_UNSUPPORTED, Issue, PMDomainError
from .io_utils import is_valid_uuid, join_pointer, load_json_strict, parse_iso_date, parse_iso_datetime

SCHEMAS_DIR = Path(__file__).resolve().parent / "schemas"

ANNOTATION_KEYWORDS = frozenset({
    "$schema",
    "$id",
    "$comment",
    "$defs",
    "title",
    "description",
    "default",
    "examples",
})

ENFORCED_KEYWORDS = frozenset({
    "type",
    "required",
    "properties",
    "additionalProperties",
    "enum",
    "const",
    "pattern",
    "minLength",
    "maxLength",
    "items",
    "minItems",
    "maxItems",
    "uniqueItems",
    "minimum",
    "maximum",
    "exclusiveMinimum",
    "exclusiveMaximum",
    "$ref",
    "format",
})

SUPPORTED_KEYWORDS = ANNOTATION_KEYWORDS | ENFORCED_KEYWORDS

ENTITY_SCHEMA_MAP: Dict[str, str] = {
    "projeto": "projeto.schema.json",
    "backlog": "backlog-item.schema.json",
    "raid": "raid-item.schema.json",
    "okrs": "okrs.schema.json",
    "okrs-externos": "okrs-externos.schema.json",
    "regras": "regras.schema.json",
    "snapshot": "snapshot.schema.json",
    "achados": "achados.schema.json",
    "patch": "patch.schema.json",
    "gabarito": "gabarito.schema.json",
    "itens-csv": "itens-csv.schema.json",
    "ciclos-csv": "ciclos-csv.schema.json",
}

SEMANTIC_RULES: Dict[str, List[Dict[str, str]]] = {
    "projeto": [
        {"code": "E_VERSION", "descricao": "schema_version deve ser exatamente '1.0'."},
        {"code": "E_SCHEMA", "descricao": "No modo portfolio, projetos deve ser informado; fuso_horario deve ser IANA válido."},
    ],
    "backlog": [
        {"code": "E_VERSION", "descricao": "schema_version deve ser exatamente '1.0'."},
        {"code": "E_DUP", "descricao": "Nome do arquivo deve coincidir com id (<ID>.json) sem IDs duplicados."},
        {"code": "E_OMP_ORDER", "descricao": "Quando estimativa existir, 0 < o <= m <= p."},
        {"code": "E_REF", "descricao": "pai_id, dependencias, okr_ids e sdd_slug devem ser válidos (sem autodependência nem duplicidade SDD)."},
        {"code": "E_CYCLE", "descricao": "Os grafos de dependencias e pai_id não podem conter ciclos."},
        {"code": "E_DRIFT", "descricao": "Status atual deve coincidir com a última transição em pm/metricas/itens.csv."},
    ],
    "raid": [
        {"code": "E_VERSION", "descricao": "schema_version deve ser exatamente '1.0'."},
        {"code": "E_DUP", "descricao": "Nome do arquivo deve coincidir com id (<ID>.json) e prefixo (R/A/I/D) com tipo."},
        {"code": "E_REF", "descricao": "Todos os itens_afetados devem existir em pm/estado/backlog/."},
    ],
    "okrs": [
        {"code": "E_VERSION", "descricao": "schema_version deve ser exatamente '1.0'."},
        {"code": "E_DATE_ORDER", "descricao": "inicio deve ser anterior ou igual a fim."},
        {"code": "E_DUP", "descricao": "IDs de objetivos e KRs devem ser únicos; okrs.json e okrs.externos.json não podem coexistir."},
    ],
    "okrs-externos": [
        {"code": "E_VERSION", "descricao": "schema_version deve seguir o padrão compatível 1.x; campos extras são ignorados."},
        {"code": "E_DATE_ORDER", "descricao": "inicio deve ser anterior ou igual a fim."},
    ],
    "regras": [
        {"code": "E_VERSION", "descricao": "schema_version deve ser exatamente '1.0'."},
        {"code": "E_SCHEMA", "descricao": "min <= max em status_reports, soma de compliance <= max_total, coerência de limiares das 5 dimensões."},
    ],
    "snapshot": [
        {"code": "E_VERSION", "descricao": "schema_version deve seguir o padrão compatível 1.x; campos extras são ignorados."},
        {"code": "E_STALE_SNAPSHOT", "descricao": "gerado_em não pode ultrapassar max_idade_snapshot_dias ou cadencia_dias."},
    ],
    "achados": [
        {"code": "E_VERSION", "descricao": "schema_version deve ser exatamente '1.0'."},
        {"code": "E_SCHEMA", "descricao": "veredito deve refletir P0 (BLOQUEADO) e P1 (PRECISA_AJUSTES)."},
    ],
    "patch": [
        {"code": "E_VERSION", "descricao": "schema_version deve ser exatamente '1.0'."},
        {"code": "E_SCHEMA", "descricao": "Operação 'delete' é proibida para entidades 'backlog' e 'raid' (use status 'descartado'/'fechado')."},
        {"code": "E_DATE_ORDER", "descricao": "efetivo_em (da operação ou padrão do patch) não pode estar no futuro nem anterior à última transição."},
        {"code": "E_TRANSITION", "descricao": "Mudança de status deve respeitar regras.fluxo.transicoes_permitidas e fonte_por_campo.status=='git'."},
    ],
    "gabarito": [
        {"code": "E_VERSION", "descricao": "schema_version deve ser exatamente '1.0'."},
        {"code": "E_SCHEMA", "descricao": "Casos marcados limpo=true devem ter defeitos=[]; regra de casamento: ref normalizada + categoria."},
    ],
    "itens-csv": [
        {"code": "E_DATE_ORDER", "descricao": "efetivo_em <= registrado_em e efetivo_em <= --agora; cadeia ordenada por (efetivo_em, registrado_em, id)."},
        {"code": "E_TRANSITION", "descricao": "Primeira linha do item tem de='' ; linhas seguintes exigem de == para_anterior e transição permitida."},
        {"code": "E_DUP", "descricao": "Mesmo id UUID com conteúdo distinto falha com E_DUP; linha idêntica gera W_CSV_DUP_IDENTICA."},
    ],
    "ciclos-csv": [
        {"code": "E_DATE_ORDER", "descricao": "inicio <= fim para cada ciclo registrado."},
        {"code": "E_DUP", "descricao": "IDs de linha e identificadores de ciclo devem ser únicos."},
    ],
}


def assert_supported_schema(schema: Any, path: str = "/") -> None:
    if not isinstance(schema, dict):
        raise PMDomainError(E_SCHEMA_UNSUPPORTED, "Schema deve ser um objeto JSON", path)

    for key, val in schema.items():
        if key not in SUPPORTED_KEYWORDS:
            raise PMDomainError(
                E_SCHEMA_UNSUPPORTED,
                f"Palavra-chave JSON Schema não suportada pelo validador stdlib: '{key}'",
                join_pointer(path, key),
            )
        if key == "properties" and isinstance(val, dict):
            for prop_name, prop_schema in val.items():
                assert_supported_schema(prop_schema, join_pointer(join_pointer(path, "properties"), prop_name))
        elif key == "$defs" and isinstance(val, dict):
            for def_name, def_schema in val.items():
                assert_supported_schema(def_schema, join_pointer(join_pointer(path, "$defs"), def_name))
        elif key == "items":
            assert_supported_schema(val, join_pointer(path, "items"))
        elif key == "additionalProperties" and isinstance(val, dict):
            assert_supported_schema(val, join_pointer(path, "additionalProperties"))
        elif key == "$ref":
            if not isinstance(val, str) or not val.startswith("#/$defs/"):
                raise PMDomainError(
                    E_SCHEMA_UNSUPPORTED,
                    f"Apenas $ref local '#/$defs/...' é suportado: '{val}'",
                    join_pointer(path, "$ref"),
                )
        elif key == "format":
            if val not in ("date", "date-time", "uuid"):
                raise PMDomainError(
                    E_SCHEMA_UNSUPPORTED,
                    f"Format '{val}' não suportado pelo validador stdlib",
                    join_pointer(path, "format"),
                )


def load_schema(entidade: str) -> Dict[str, Any]:
    if entidade not in ENTITY_SCHEMA_MAP:
        raise PMDomainError(
            E_SCHEMA,
            f"Entidade de schema desconhecida: '{entidade}'. Válidas: {', '.join(sorted(ENTITY_SCHEMA_MAP))}",
            "/",
        )
    schema_path = SCHEMAS_DIR / ENTITY_SCHEMA_MAP[entidade]
    schema = load_json_strict(schema_path)
    assert_supported_schema(schema)
    return schema


def get_schema_bundle(entidade: str) -> Dict[str, Any]:
    return {
        "entidade": entidade,
        "palavras_chave_suportadas": sorted(ENFORCED_KEYWORDS),
        "json_schema": load_schema(entidade),
        "regras_semanticas": SEMANTIC_RULES.get(entidade, []),
    }


def _matches_type(instance: Any, expected: str) -> bool:
    if expected == "null":
        return instance is None
    if expected == "boolean":
        return isinstance(instance, bool)
    if expected == "integer":
        if isinstance(instance, bool):
            return False
        if isinstance(instance, int):
            return True
        if isinstance(instance, float):
            return instance.is_integer()
        return False
    if expected == "number":
        return isinstance(instance, (int, float)) and not isinstance(instance, bool)
    if expected == "string":
        return isinstance(instance, str)
    if expected == "array":
        return isinstance(instance, list)
    if expected == "object":
        return isinstance(instance, dict)
    return False


def _json_equal(a: Any, b: Any) -> bool:
    if type(a) is bool or type(b) is bool:
        return type(a) is type(b) and a == b
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return a == b
    if type(a) is not type(b):
        return False
    if isinstance(a, list):
        return len(a) == len(b) and all(_json_equal(x, y) for x, y in zip(a, b))
    if isinstance(a, dict):
        return a.keys() == b.keys() and all(_json_equal(a[k], b[k]) for k in a)
    return a == b


def _resolve_ref(ref: str, root_schema: Dict[str, Any], path: str) -> Dict[str, Any]:
    parts = ref[2:].split("/")
    target: Any = root_schema
    for part in parts:
        if isinstance(target, dict) and part in target:
            target = target[part]
        else:
            raise PMDomainError(E_SCHEMA_UNSUPPORTED, f"$ref não encontrado: '{ref}'", path)
    if not isinstance(target, dict):
        raise PMDomainError(E_SCHEMA_UNSUPPORTED, f"$ref inválido: '{ref}'", path)
    return target


def validate_instance(
    instance: Any,
    schema: Dict[str, Any],
    root_schema: Optional[Dict[str, Any]] = None,
    path: str = "/",
) -> List[Issue]:
    if root_schema is None:
        assert_supported_schema(schema)
        root_schema = schema

    errors: List[Issue] = []

    if "$ref" in schema:
        ref_schema = _resolve_ref(schema["$ref"], root_schema, path)
        errors.extend(validate_instance(instance, ref_schema, root_schema, path))

    if "const" in schema:
        if not _json_equal(instance, schema["const"]):
            errors.append(
                Issue(E_SCHEMA, f"Valor deve ser exatamente {schema['const']!r}, recebido {instance!r}", path)
            )

    if "enum" in schema:
        if not any(_json_equal(instance, allowed) for allowed in schema["enum"]):
            errors.append(
                Issue(E_SCHEMA, f"Valor {instance!r} não pertence aos permitidos: {schema['enum']!r}", path)
            )

    if "type" in schema:
        expected_types = schema["type"] if isinstance(schema["type"], list) else [schema["type"]]
        if not any(_matches_type(instance, t) for t in expected_types):
            errors.append(
                Issue(E_SCHEMA, f"Tipo inválido: esperado {expected_types}, recebido {type(instance).__name__}", path)
            )
            return errors

    if isinstance(instance, str):
        if "minLength" in schema and len(instance) < schema["minLength"]:
            errors.append(Issue(E_SCHEMA, f"Tamanho mínimo {schema['minLength']}, recebido {len(instance)}", path))
        if "maxLength" in schema and len(instance) > schema["maxLength"]:
            errors.append(Issue(E_SCHEMA, f"Tamanho máximo {schema['maxLength']}, recebido {len(instance)}", path))
        if "pattern" in schema and re.search(schema["pattern"], instance) is None:
            errors.append(Issue(E_SCHEMA, f"Texto {instance!r} não satisfaz padrão '{schema['pattern']}'", path))
        if "format" in schema:
            fmt = schema["format"]
            if fmt == "date":
                try:
                    parse_iso_date(instance)
                except ValueError as exc:
                    errors.append(Issue(E_SCHEMA, str(exc), path))
            elif fmt == "date-time":
                try:
                    parse_iso_datetime(instance)
                except ValueError as exc:
                    errors.append(Issue(E_SCHEMA, str(exc), path))
            elif fmt == "uuid":
                if not is_valid_uuid(instance):
                    errors.append(Issue(E_SCHEMA, f"UUID inválido: {instance!r}", path))

    elif isinstance(instance, (int, float)) and not isinstance(instance, bool):
        if "minimum" in schema and instance < schema["minimum"]:
            errors.append(Issue(E_SCHEMA, f"Valor {instance} abaixo do mínimo {schema['minimum']}", path))
        if "maximum" in schema and instance > schema["maximum"]:
            errors.append(Issue(E_SCHEMA, f"Valor {instance} acima do máximo {schema['maximum']}", path))
        if "exclusiveMinimum" in schema and instance <= schema["exclusiveMinimum"]:
            errors.append(
                Issue(E_SCHEMA, f"Valor {instance} deve ser estritamente maior que {schema['exclusiveMinimum']}", path)
            )
        if "exclusiveMaximum" in schema and instance >= schema["exclusiveMaximum"]:
            errors.append(
                Issue(E_SCHEMA, f"Valor {instance} deve ser estritamente menor que {schema['exclusiveMaximum']}", path)
            )

    elif isinstance(instance, list):
        if "minItems" in schema and len(instance) < schema["minItems"]:
            errors.append(Issue(E_SCHEMA, f"Mínimo de {schema['minItems']} itens, recebido {len(instance)}", path))
        if "maxItems" in schema and len(instance) > schema["maxItems"]:
            errors.append(Issue(E_SCHEMA, f"Máximo de {schema['maxItems']} itens, recebido {len(instance)}", path))
        if schema.get("uniqueItems"):
            seen: List[Any] = []
            for idx, item in enumerate(instance):
                if any(_json_equal(item, prev) for prev in seen):
                    errors.append(Issue(E_SCHEMA, f"Item duplicado na lista: {item!r}", join_pointer(path, str(idx))))
                else:
                    seen.append(item)
        if "items" in schema:
            item_schema = schema["items"]
            for idx, item in enumerate(instance):
                errors.extend(validate_instance(item, item_schema, root_schema, join_pointer(path, str(idx))))

    elif isinstance(instance, dict):
        props = schema.get("properties", {})
        for req in schema.get("required", []):
            if req not in instance:
                errors.append(Issue(E_SCHEMA, f"Campo obrigatório ausente: '{req}'", join_pointer(path, req)))
        add_props = schema.get("additionalProperties", True)
        for key, val in instance.items():
            child_path = join_pointer(path, key)
            if key in props:
                errors.extend(validate_instance(val, props[key], root_schema, child_path))
            elif add_props is False:
                errors.append(Issue(E_SCHEMA, f"Campo adicional não permitido: '{key}'", child_path))
            elif isinstance(add_props, dict):
                errors.extend(validate_instance(val, add_props, root_schema, child_path))

    return errors
