"""Kontroll av DUBAR:s results.json mot D.U.B.A.R.-schemat (CONTRACT.md 12b.7) och sanering av strängarna.

`check(data, schema)` är en liten stdlib-validerare för den del av JSON Schema som D.U.B.A.R.-schemat använder:
type, required, properties, items, enum, const, oneOf, minItems/maxItems, minLength, minimum/maximum och
additionalProperties med schema. Schemat läses från DUBAR-katalogen (`docs/results.schema.json`), så att
validerarens regler följer den DUBAR-version som ligger på lådan. Fel -> ValidationError med en rad.
"""

from __future__ import annotations

import json
from pathlib import Path

from dagag import paths
from dagag.sanitize import clean, clean_long

SCHEMA_RELATIVE = "docs/results.schema.json"


class ValidationError(ValueError):
    """Ogiltig results.json. str(exc) är en rad som säger vad som är fel."""


class SchemaMissing(Exception):
    """Schemat finns inte (D.U.B.A.R. är inte installerad på lådan)."""


def load_schema(directory: Path | None = None) -> dict:
    path = (directory or paths.get("DUBAR_DIR")) / SCHEMA_RELATIVE
    try:
        schema = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise SchemaMissing(f"D.U.B.A.R.-schemat saknas eller är trasigt: {path}") from exc
    if not isinstance(schema, dict):
        raise SchemaMissing(f"D.U.B.A.R.-schemat är inte ett objekt: {path}")
    return schema


_TYPE_NAMES = {"object": "ett objekt", "array": "en lista", "string": "en sträng", "integer": "ett heltal",
               "number": "ett tal", "boolean": "sant eller falskt", "null": "null"}


def _is_type(value: object, name: str) -> bool:
    if name == "object":
        return isinstance(value, dict)
    if name == "array":
        return isinstance(value, list)
    if name == "string":
        return isinstance(value, str)
    if name == "boolean":
        return isinstance(value, bool)
    if name == "null":
        return value is None
    if name == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if name == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    return True  # okänd typ i schemat: släpp igenom


def _where(path: str) -> str:
    return path or "results"


def _validate(value: object, schema: dict, path: str) -> None:
    if "const" in schema and value != schema["const"]:
        raise ValidationError(f"{_where(path)} måste vara {schema['const']!r}")
    if "enum" in schema and value not in schema["enum"]:
        allowed = ", ".join(repr(v) for v in schema["enum"])
        raise ValidationError(f"{_where(path)} måste vara en av {allowed}")
    if "oneOf" in schema:
        errors = []
        for sub in schema["oneOf"]:
            try:
                _validate(value, sub, path)
                break
            except ValidationError as exc:
                errors.append(str(exc))
        else:
            raise ValidationError(errors[0] if errors else f"{_where(path)} har fel typ")
    if "type" in schema:
        types = schema["type"] if isinstance(schema["type"], list) else [schema["type"]]
        if not any(_is_type(value, t) for t in types):
            wanted = " eller ".join(_TYPE_NAMES.get(t, t) for t in types)
            raise ValidationError(f"{_where(path)} måste vara {wanted}")
    if isinstance(value, str):
        if len(value) < schema.get("minLength", 0):
            raise ValidationError(f"{_where(path)} får inte vara tom")
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if "minimum" in schema and value < schema["minimum"]:
            raise ValidationError(f"{_where(path)} måste vara minst {schema['minimum']}")
        if "maximum" in schema and value > schema["maximum"]:
            raise ValidationError(f"{_where(path)} får vara högst {schema['maximum']}")
    if isinstance(value, list):
        if len(value) < schema.get("minItems", 0):
            raise ValidationError(f"{_where(path)} måste ha minst {schema['minItems']} poster")
        if "maxItems" in schema and len(value) > schema["maxItems"]:
            raise ValidationError(f"{_where(path)} får ha högst {schema['maxItems']} poster")
        if isinstance(schema.get("items"), dict):
            for i, item in enumerate(value):
                _validate(item, schema["items"], f"{path}[{i}]")
    if isinstance(value, dict):
        for key in schema.get("required", []):
            if key not in value:
                raise ValidationError(f"{_where(path)} saknar nyckeln {key!r}")
        props = schema.get("properties", {})
        extra = schema.get("additionalProperties")
        for key, item in value.items():
            sub = props.get(key)
            if sub is None and isinstance(extra, dict):
                sub = extra
            if sub is not None:
                _validate(item, sub, f"{path}.{key}" if path else key)


def check(data: object, schema: dict) -> None:
    """Kastar ValidationError om `data` inte följer schemat."""
    _validate(data, schema, "")


# --- sanering ----------------------------------------------------------------------------------

# Fritextfält behåller radbrytningar och får vara upp till 8 KB (CONTRACT.md 12b.7). Övriga strängar
# saneras som nätdata (7.2, 128 tecken); `facts`-värden och orsaksraderna får vara längre.
LONG_KEYS = frozenset({"text", "fix", "details", "raw", "summary"})
FACT_MAX = 512


def sanitize(value: object, key: str = "", parent: str = "") -> object:
    """Returnerar en sanerad kopia av en results.json (eller en del av den)."""
    if isinstance(value, dict):
        return {clean(k, 128): sanitize(v, str(k), key) for k, v in value.items()}
    if isinstance(value, list):
        return [sanitize(v, key, parent) for v in value]
    if isinstance(value, str):
        if key in LONG_KEYS or key == "most_likely_cause":
            return clean_long(value)
        if parent == "facts":
            return clean(value, FACT_MAX)
        return clean(value)
    return value


def validate_and_sanitize(data: object, schema: dict) -> dict:
    check(data, schema)
    return sanitize(data)  # type: ignore[return-value]
