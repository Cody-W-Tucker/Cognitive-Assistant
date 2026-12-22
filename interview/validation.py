"""Minimal JSON Schema validation for tool definitions and tool arguments."""

from __future__ import annotations

import re
from typing import Any

_JSON_TYPES = ("object", "array", "string", "integer", "number", "boolean", "null")
_NAME_PATTERN = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_.-]*")


class SchemaError(ValueError):
    """Raised when a tool definition or call arguments violate their schema."""


def tool_definition(
    description: str, properties: dict[str, Any], required: list[str]
) -> dict[str, Any]:
    """Build one tool entry in the schema contract's shape."""
    return {
        "description": description,
        "inputSchema": {
            "type": "object",
            "properties": properties,
            "required": required,
            "additionalProperties": False,
        },
    }


def _type_matches(value: Any, expected: str) -> bool:
    if expected == "object":
        return isinstance(value, dict)
    if expected == "array":
        return isinstance(value, list)
    if expected == "string":
        return isinstance(value, str)
    if expected == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if expected == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if expected == "boolean":
        return isinstance(value, bool)
    if expected == "null":
        return value is None
    return False


def _is_schema(value: Any) -> bool:
    return isinstance(value, (dict, bool))


def _validate_schema_types(schema: dict[str, Any], path: str) -> None:
    if "type" in schema:
        expected = schema["type"]
        values = expected if isinstance(expected, list) else [expected]
        if not values or any(not isinstance(item, str) or item not in _JSON_TYPES for item in values):
            raise SchemaError(f"{path}.type must name valid JSON types")
    if "enum" in schema and (not isinstance(schema["enum"], list) or not schema["enum"]):
        raise SchemaError(f"{path}.enum must be a non-empty array")
    if "required" in schema:
        required = schema["required"]
        if not isinstance(required, list) or any(not isinstance(item, str) for item in required):
            raise SchemaError(f"{path}.required must be an array of strings")
    if "pattern" in schema:
        if not isinstance(schema["pattern"], str):
            raise SchemaError(f"{path}.pattern must be a string")
        try:
            re.compile(schema["pattern"])
        except re.error as error:
            raise SchemaError(f"{path}.pattern is not a valid regular expression: {error}") from error


def _validate_schema_numbers(schema: dict[str, Any], path: str) -> None:
    for key in ("minLength", "maxLength", "minItems", "maxItems", "minProperties", "maxProperties"):
        if key in schema:
            value = schema[key]
            if not isinstance(value, int) or isinstance(value, bool) or value < 0:
                raise SchemaError(f"{path}.{key} must be a non-negative integer")
    for key in ("minimum", "maximum", "exclusiveMinimum", "exclusiveMaximum"):
        if key in schema:
            value = schema[key]
            if not isinstance(value, (int, float)) or isinstance(value, bool):
                raise SchemaError(f"{path}.{key} must be a number")


def _validate_schema_children(schema: dict[str, Any], path: str) -> None:
    if "properties" in schema:
        properties = schema["properties"]
        if not isinstance(properties, dict) or any(not isinstance(key, str) for key in properties):
            raise SchemaError(f"{path}.properties must be an object")
        for key, child in properties.items():
            validate_schema_definition(child, f"{path}.properties.{key}")
    if "additionalProperties" in schema:
        extra = schema["additionalProperties"]
        if not isinstance(extra, bool):
            validate_schema_definition(extra, f"{path}.additionalProperties")
    if "items" in schema:
        validate_schema_definition(schema["items"], f"{path}.items")
    for key in ("allOf", "anyOf", "oneOf"):
        if key in schema:
            options = schema[key]
            if not isinstance(options, list) or not options:
                raise SchemaError(f"{path}.{key} must be a non-empty array")
            for index, child in enumerate(options):
                validate_schema_definition(child, f"{path}.{key}[{index}]")
    if "not" in schema:
        validate_schema_definition(schema["not"], f"{path}.not")


def validate_schema_definition(schema: Any, path: str = "$") -> None:
    """Check the JSON Schema subset we execute, rejecting malformed definitions."""
    if not _is_schema(schema):
        raise SchemaError(f"{path} must be a JSON Schema object or boolean")
    if isinstance(schema, bool):
        return
    _validate_schema_types(schema, path)
    _validate_schema_numbers(schema, path)
    _validate_schema_children(schema, path)


def validate_tool_definitions(tools: Any, source: str) -> dict[str, Any]:
    """Validate one TOOLS mapping and return it."""
    if not isinstance(tools, dict):
        raise SchemaError(f"{source}: TOOLS must be an object")
    for name, definition in tools.items():
        if not isinstance(name, str) or not _NAME_PATTERN.fullmatch(name):
            raise SchemaError(f"{source}: invalid tool name: {name!r}")
        if not isinstance(definition, dict) or set(definition) != {"description", "inputSchema"}:
            raise SchemaError(f"{source}: tool {name} must contain only description and inputSchema")
        description = definition["description"]
        if not isinstance(description, str) or not description.strip():
            raise SchemaError(f"{source}: tool {name} needs a non-empty description")
        input_schema = definition["inputSchema"]
        if not isinstance(input_schema, dict) or input_schema.get("type") != "object":
            raise SchemaError(f"{source}: tool {name} inputSchema must be an object schema")
        validate_schema_definition(input_schema, f"{source}:{name}.inputSchema")
    return tools


def _schema_passes(schema: Any, value: Any, path: str) -> bool:
    try:
        validate_args(schema, value, path)
    except SchemaError:
        return False
    return True


def _validate_combinators(schema: dict[str, Any], value: Any, path: str) -> None:
    if "allOf" in schema:
        for option in schema["allOf"]:
            validate_args(option, value, path)
    if "anyOf" in schema and not any(_schema_passes(option, value, path) for option in schema["anyOf"]):
        raise SchemaError(f"{path}: value does not match any allowed schema")
    if "oneOf" in schema:
        matches = sum(1 for option in schema["oneOf"] if _schema_passes(option, value, path))
        if matches == 0 and isinstance(value, dict) and "action" in value:
            for option in schema["oneOf"]:
                action = option.get("properties", {}).get("action", {}) if isinstance(option, dict) else {}
                if value["action"] == action.get("const") or value["action"] in action.get("enum", []):
                    validate_args(option, value, path)
        if matches != 1:
            raise SchemaError(f"{path}: value must match exactly one allowed schema")
    if "not" in schema and _schema_passes(schema["not"], value, path):
        raise SchemaError(f"{path}: value matches a forbidden schema")


def _validate_object(schema: dict[str, Any], value: Any, path: str) -> None:
    if not isinstance(value, dict):
        return
    required = schema.get("required", [])
    for key in required:
        if key not in value:
            raise SchemaError(f"{path}: missing required property {key}")
    properties = schema.get("properties", {})
    for key, child_schema in properties.items():
        if key in value:
            validate_args(child_schema, value[key], f"{path}.{key}")
    extra = schema.get("additionalProperties", True)
    for key, item in value.items():
        if key in properties:
            continue
        if extra is False:
            raise SchemaError(f"{path}: unexpected property {key}")
        if isinstance(extra, dict):
            validate_args(extra, item, f"{path}.{key}")
    if "minProperties" in schema and len(value) < schema["minProperties"]:
        raise SchemaError(f"{path}: too few properties")
    if "maxProperties" in schema and len(value) > schema["maxProperties"]:
        raise SchemaError(f"{path}: too many properties")


def _validate_array(schema: dict[str, Any], value: Any, path: str) -> None:
    if not isinstance(value, list):
        return
    if "items" in schema:
        for index, item in enumerate(value):
            validate_args(schema["items"], item, f"{path}[{index}]")
    if "minItems" in schema and len(value) < schema["minItems"]:
        raise SchemaError(f"{path}: too few items")
    if "maxItems" in schema and len(value) > schema["maxItems"]:
        raise SchemaError(f"{path}: too many items")


def _validate_scalar(schema: dict[str, Any], value: Any, path: str) -> None:
    if isinstance(value, str):
        if "minLength" in schema and len(value) < schema["minLength"]:
            raise SchemaError(f"{path}: string is too short")
        if "maxLength" in schema and len(value) > schema["maxLength"]:
            raise SchemaError(f"{path}: string is too long")
        if "pattern" in schema and not re.search(schema["pattern"], value):
            raise SchemaError(f"{path}: string does not match pattern")
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if "minimum" in schema and value < schema["minimum"]:
            raise SchemaError(f"{path}: number is below minimum")
        if "maximum" in schema and value > schema["maximum"]:
            raise SchemaError(f"{path}: number is above maximum")
        if "exclusiveMinimum" in schema and value <= schema["exclusiveMinimum"]:
            raise SchemaError(f"{path}: number is not above exclusiveMinimum")
        if "exclusiveMaximum" in schema and value >= schema["exclusiveMaximum"]:
            raise SchemaError(f"{path}: number is not below exclusiveMaximum")


def validate_args(schema: Any, value: Any, path: str = "$") -> None:
    """Validate one JSON value against the supported JSON Schema subset."""
    if schema is True:
        return
    if schema is False:
        raise SchemaError(f"{path}: no value is allowed")
    if not isinstance(schema, dict):
        raise SchemaError(f"{path}: invalid schema")
    if "type" in schema:
        expected = schema["type"] if isinstance(schema["type"], list) else [schema["type"]]
        if not any(_type_matches(value, item) for item in expected):
            raise SchemaError(f"{path}: expected {' or '.join(expected)}")
    if "enum" in schema and value not in schema["enum"]:
        raise SchemaError(f"{path}: value is not one of the allowed values")
    if "const" in schema and value != schema["const"]:
        raise SchemaError(f"{path}: value does not match const")
    _validate_combinators(schema, value, path)
    _validate_object(schema, value, path)
    _validate_array(schema, value, path)
    _validate_scalar(schema, value, path)


def validate_tool_call(tools: dict[str, Any], name: str, args: Any) -> None:
    """Validate a call's name and JSON arguments before dispatch."""
    if name not in tools:
        raise SchemaError(f"unknown tool: {name}")
    if not isinstance(args, dict):
        raise SchemaError("tool arguments must be a JSON object")
    validate_args(tools[name]["inputSchema"], args, path=name)
