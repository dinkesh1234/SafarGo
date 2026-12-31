"""Zero-dependency JSON Schema validator for SafarGo travel dataset records."""

from __future__ import annotations

import json
import math
import re
from pathlib import Path
from typing import Any


def load_schema(schema_path: Path) -> dict[str, Any]:
    with schema_path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def _matches_type(value: Any, expected: str | list[str]) -> bool:
    types = expected if isinstance(expected, list) else [expected]
    for item in types:
        if item == "null" and value is None:
            return True
        if item == "string" and isinstance(value, str):
            return True
        if item == "integer" and isinstance(value, int) and not isinstance(value, bool):
            return True
        if item == "number" and isinstance(value, (int, float)) and not isinstance(value, bool):
            return True
        if item == "boolean" and isinstance(value, bool):
            return True
        if item == "object" and isinstance(value, dict):
            return True
        if item == "array" and isinstance(value, list):
            return True
    return False


def _validate_node(value: Any, spec: dict[str, Any], path: str, errors: list[str]) -> None:
    if "type" in spec and not _matches_type(value, spec["type"]):
        errors.append(f"{path}: expected type {spec['type']}, got {type(value).__name__}")
        return

    if value is None:
        return

    if "const" in spec and value != spec["const"]:
        errors.append(f"{path}: expected constant {spec['const']!r}, got {value!r}")

    if "enum" in spec and value not in spec["enum"]:
        errors.append(f"{path}: value {value!r} not in allowed enum {spec['enum']}")

    if isinstance(value, str):
        if "minLength" in spec and len(value) < spec["minLength"]:
            errors.append(f"{path}: string length {len(value)} < minLength {spec['minLength']}")
        if "maxLength" in spec and len(value) > spec["maxLength"]:
            errors.append(f"{path}: string length {len(value)} > maxLength {spec['maxLength']}")
        if "pattern" in spec and not re.search(spec["pattern"], value):
            errors.append(f"{path}: value {value!r} does not match pattern {spec['pattern']!r}")

    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if not math.isfinite(value):
            errors.append(f"{path}: non-finite numeric value {value!r}")
            return
        if "minimum" in spec and value < spec["minimum"]:
            errors.append(f"{path}: value {value} < minimum {spec['minimum']}")
        if "maximum" in spec and value > spec["maximum"]:
            errors.append(f"{path}: value {value} > maximum {spec['maximum']}")

    if isinstance(value, dict):
        for req in spec.get("required", []):
            if req not in value:
                errors.append(f"{path}.{req}: missing required field")
        props = spec.get("properties", {})
        for key, prop_spec in props.items():
            if key in value:
                _validate_node(value[key], prop_spec, f"{path}.{key}", errors)
        addl = spec.get("additionalProperties")
        if addl is False:
            for key in value:
                if key not in props:
                    errors.append(f"{path}.{key}: unexpected additional property")
        elif isinstance(addl, dict):
            for key, val in value.items():
                if key not in props:
                    _validate_node(val, addl, f"{path}.{key}", errors)

    if isinstance(value, list):
        if "minItems" in spec and len(value) < spec["minItems"]:
            errors.append(f"{path}: array length {len(value)} < minItems {spec['minItems']}")
        item_spec = spec.get("items")
        if isinstance(item_spec, dict):
            for idx, item in enumerate(value):
                _validate_node(item, item_spec, f"{path}[{idx}]", errors)


def validate_record(record: dict[str, Any], schema: dict[str, Any]) -> list[str]:
    """Validate a single record against a SafarGo JSON Schema. Returns list of errors."""
    if not isinstance(record, dict):
        return ["$: record must be a JSON object"]
    errors: list[str] = []
    _validate_node(record, schema, "$", errors)
    return errors
