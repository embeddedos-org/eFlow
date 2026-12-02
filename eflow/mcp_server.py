# SPDX-License-Identifier: MIT
"""MCP stdio server for eFlow (JSON-RPC 2.0 framing, MCP spec rev 2026-07-28).

Wire protocol (newline-delimited JSON-RPC 2.0 over stdio), mirroring
the EoSim server idiom (`eosim/mcp/server.py`) so the org's servers
behave identically on the wire:

  client -> {"jsonrpc":"2.0","id":1,"method":"initialize","params":{...}}
  server -> {"jsonrpc":"2.0","id":1,"result":{"protocolVersion":...,
             "capabilities":{"tools":{}},"serverInfo":{...}}}
  client -> {"jsonrpc":"2.0","method":"notifications/initialized"}
  client -> {"jsonrpc":"2.0","id":2,"method":"tools/list"}
  client -> {"jsonrpc":"2.0","id":3,"method":"tools/call",
             "params":{"name":"eflow_validate","arguments":{"flow": {...}}}}

Entry point: ``python -m eflow.mcp_server``. The CLI
(``python -m eflow``) is unchanged.

The one tool is `eflow_validate` (see `eflow/mcp_tools.py`): the
caller passes the flow **document**, never a host path, and the
handler validates only — nothing is executed, ever. Unknown
methods and unknown tools return JSON-RPC -32601; bad params
-32602; tool verdicts (including {ok: false}) are returned as a
result payload, because the call itself succeeded.
"""

from __future__ import annotations

import json
import sys
from typing import Any, Dict, Optional

from .mcp_tools import TOOL_DEFINITION, eflow_validate

PROTOCOL_VERSION = "2026-07-28"
SERVER_NAME = "eflow-mcp"
SERVER_VERSION = "0.1.0"


def _response(msg_id: Any, result: Any) -> Dict[str, Any]:
    return {"jsonrpc": "2.0", "id": msg_id, "result": result}


def _error(msg_id: Any, code: int, message: str) -> Dict[str, Any]:
    return {
        "jsonrpc": "2.0",
        "id": msg_id,
        "error": {"code": code, "message": message},
    }


def _handle_initialize(msg_id: Any, params: Dict[str, Any]) -> Dict[str, Any]:
    return _response(
        msg_id,
        {
            "protocolVersion": PROTOCOL_VERSION,
            "capabilities": {"tools": {}},
            "serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION},
        },
    )


def _handle_tools_list(msg_id: Any) -> Dict[str, Any]:
    return _response(msg_id, {"tools": [TOOL_DEFINITION]})


def _handle_tools_call(msg_id: Any, params: Any) -> Dict[str, Any]:
    if not isinstance(params, dict) or "name" not in params:
        return _error(msg_id, -32602, "tools/call requires params.name")
    arguments = params.get("arguments") or {}
    if not isinstance(arguments, dict):
        return _error(msg_id, -32602, "tools/call params.arguments must be an object")
    if params["name"] != TOOL_DEFINITION["name"]:
        return _error(msg_id, -32601, f"tool not found: {params['name']}")
    result = eflow_validate(arguments)
    return _response(
        msg_id,
        {"content": [{"type": "text", "text": json.dumps(result, indent=2)}]},
    )


def handle_message(msg: Any) -> Optional[Dict[str, Any]]:
    """Handle one JSON-RPC message; returns the reply, or None for notifications."""
    if not isinstance(msg, dict) or msg.get("jsonrpc") != "2.0":
        return _error(
            msg.get("id") if isinstance(msg, dict) else None,
            -32600,
            "invalid JSON-RPC 2.0 message",
        )
    method = msg.get("method")
    params = msg.get("params") or {}

    # JSON-RPC 2.0: a Notification is a Request without an "id" member.
    # "id": null is a valid (if discouraged) request id, not a notification.
    if "id" not in msg:
        return None
    msg_id = msg["id"]

    if method == "initialize":
        return _handle_initialize(msg_id, params if isinstance(params, dict) else {})
    if method == "tools/list":
        return _handle_tools_list(msg_id)
    if method == "tools/call":
        return _handle_tools_call(msg_id, params)
    if method == "ping":
        return _response(msg_id, {})
    return _error(msg_id, -32601, f"method not found: {method}")


class McpServer:
    """Line-delimited JSON-RPC 2.0 MCP server on stdin/stdout."""

    def __init__(self, stdin=None, stdout=None):
        self.stdin = stdin or sys.stdin
        self.stdout = stdout or sys.stdout

    def serve_forever(self) -> None:
        for line in self.stdin:
            line = line.strip()
            if not line:
                continue
            try:
                msg = json.loads(line)
            except json.JSONDecodeError:
                self._write(_error(None, -32700, "parse error"))
                continue
            if isinstance(msg, list):
                self._write(_error(None, -32600, "batch requests not supported"))
                continue
            reply = handle_message(msg)
            if reply is not None:
                self._write(reply)

    def _write(self, obj: Dict[str, Any]) -> None:
        self.stdout.write(json.dumps(obj) + "\n")
        self.stdout.flush()


def main() -> None:
    """Entry point: `python -m eflow.mcp_server`."""
    McpServer().serve_forever()


if __name__ == "__main__":
    main()
