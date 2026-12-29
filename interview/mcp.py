"""Serve interview operations over MCP stdio (newline-delimited JSON-RPC)."""

from __future__ import annotations

import contextlib
import json
import sys
from typing import Any, BinaryIO, Callable

PROTOCOL_VERSIONS = ("2025-06-18", "2025-03-26", "2024-11-05")
MAX_LINE_BYTES = 1024 * 1024
OPERATION_ERRORS = (ValueError, OSError, TypeError, KeyError, RuntimeError, ImportError, SyntaxError)
PARSE_ERROR = -32700
INVALID_REQUEST = -32600
METHOD_NOT_FOUND = -32601
INVALID_PARAMS = -32602
INTERNAL_ERROR = -32603

SERVER_TOOLS: list[dict[str, Any]] = [
    {
        "name": "search",
        "description": (
            "Discover interview operations before using call. Pass name for one operation's exact input "
            "schema, query to match names and descriptions, or nothing to list them all."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Exact operation name, for example case_open."},
                "query": {"type": "string", "description": "Words matched against names and descriptions."},
            },
            "additionalProperties": False,
        },
        "annotations": {"readOnlyHint": True},
    },
    {
        "name": "call",
        "description": "Run one interview operation found with search. Each call commits on its own.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Exact operation name."},
                "arguments": {"type": "object", "description": "Arguments matching the operation's input schema."},
            },
            "required": ["name"],
            "additionalProperties": False,
        },
    },
]

Operations = Callable[[], dict[str, Any]]
Dispatch = Callable[[str, dict[str, Any]], Any]


class ProtocolError(ValueError):
    """A JSON-RPC error with its code."""

    def __init__(self, code: int, message: str) -> None:
        super().__init__(message)
        self.code = code


def _search(operations: dict[str, Any], args: dict[str, Any]) -> Any:
    name, query = args.get("name"), args.get("query")
    if any(value is not None and not isinstance(value, str) for value in (name, query)):
        raise ValueError("name and query must be strings")
    if name is not None:
        if name not in operations:
            raise ValueError(f"unknown operation: {name}")
        return {"name": name, **operations[name]}
    terms = (query or "").casefold().split()
    found = [
        {"name": key, "description": value["description"]}
        for key, value in sorted(operations.items())
        if all(term in f"{key} {value['description']}".casefold() for term in terms)
    ]
    return {"operations": found}


def _call(operations: dict[str, Any], dispatch: Dispatch, args: dict[str, Any]) -> Any:
    name, arguments = args.get("name"), args.get("arguments", {})
    if not isinstance(name, str) or name not in operations:
        raise ValueError(f"unknown operation: {name}; use search to list operations")
    if not isinstance(arguments, dict):
        raise ValueError("arguments must be a JSON object")
    return dispatch(name, arguments)


def _run_tool(params: Any, operations: Operations, dispatch: Dispatch) -> dict[str, Any]:
    if not isinstance(params, dict) or params.get("name") not in ("search", "call"):
        raise ProtocolError(INVALID_PARAMS, "unknown tool; expected search or call")
    args = params.get("arguments", {})
    if not isinstance(args, dict):
        raise ProtocolError(INVALID_PARAMS, "tool arguments must be a JSON object")
    try:
        with contextlib.redirect_stdout(sys.stderr):
            available = operations()
            result = _search(available, args) if params["name"] == "search" else _call(available, dispatch, args)
        text = json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False)
    except OPERATION_ERRORS as error:
        return {"content": [{"type": "text", "text": f"error: {error}"}], "isError": True}
    return {"content": [{"type": "text", "text": text}]}


def _result(method: str, params: Any, operations: Operations, dispatch: Dispatch) -> dict[str, Any]:
    if method == "initialize":
        requested = params.get("protocolVersion") if isinstance(params, dict) else None
        return {
            "protocolVersion": requested if requested in PROTOCOL_VERSIONS else PROTOCOL_VERSIONS[0],
            "capabilities": {"tools": {}},
            "serverInfo": {"name": "interview", "version": "1.0.0"},
        }
    if method == "ping":
        return {}
    if method == "tools/list":
        return {"tools": SERVER_TOOLS}
    if method == "tools/call":
        return _run_tool(params, operations, dispatch)
    raise ProtocolError(METHOD_NOT_FOUND, f"unknown method: {method}")


def _error(identifier: Any, code: int, message: str) -> dict[str, Any]:
    return {"jsonrpc": "2.0", "id": identifier, "error": {"code": code, "message": message}}


def _reject_constant(value: str) -> Any:
    raise ValueError(f"invalid JSON constant: {value}")


def respond(line: bytes, operations: Operations, dispatch: Dispatch) -> dict[str, Any] | None:
    """The response to one JSON-RPC line, or None for a notification."""
    try:
        message = json.loads(line, parse_constant=_reject_constant)
    except (ValueError, RecursionError) as error:
        return _error(None, PARSE_ERROR, f"invalid JSON: {error}")
    if not isinstance(message, dict) or not isinstance(message.get("method"), str):
        return _error(None, INVALID_REQUEST, "expected a JSON-RPC request object")
    if "id" not in message:
        return None
    try:
        result = _result(message["method"], message.get("params"), operations, dispatch)
    except ProtocolError as error:
        return _error(message["id"], error.code, str(error))
    return {"jsonrpc": "2.0", "id": message["id"], "result": result}


def _send(sink: BinaryIO, response: dict[str, Any]) -> None:
    try:
        payload = json.dumps(response, ensure_ascii=False, allow_nan=False).encode("utf-8")
    except (TypeError, ValueError):
        payload = json.dumps(
            _error(None, INTERNAL_ERROR, "internal error: unserializable response"),
            ensure_ascii=False,
            allow_nan=False,
        ).encode("utf-8")
    sink.write(payload + b"\n")
    sink.flush()


def serve(source: BinaryIO, sink: BinaryIO, operations: Operations, dispatch: Dispatch) -> int:
    """Answer requests in order until the client closes the stream."""
    while True:
        line = source.readline(MAX_LINE_BYTES + 2)
        if not line:
            return 0
        oversized = len(line) > MAX_LINE_BYTES + 1 or (len(line) == MAX_LINE_BYTES + 1 and not line.endswith(b"\n"))
        if oversized:
            if not line.endswith(b"\n"):
                while chunk := source.readline(64 * 1024):
                    if chunk.endswith(b"\n"):
                        break
            print(f"error: request exceeds {MAX_LINE_BYTES} bytes", file=sys.stderr)
            _send(sink, _error(None, PARSE_ERROR, f"request exceeds {MAX_LINE_BYTES} bytes"))
            continue
        if not line.strip():
            continue
        response = respond(line, operations, dispatch)
        if response is not None:
            _send(sink, response)
