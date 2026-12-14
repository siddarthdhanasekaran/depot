#!/usr/bin/env python3
"""Depot MCP transport — minimal Model Context Protocol endpoint (stdlib only).

Implements the streamable-HTTP transport as stateless JSON-RPC 2.0 over
POST /v1/mcp, as advertised in distribution/server.json. Supported methods:
  initialize, ping, notifications/* (accepted, no reply),
  tools/list, tools/call.

Tools map 1:1 onto Depot's REST operations, calling the SAME core logic in
server.py (passed in as `ops` to avoid a circular import):
  depot_procure   -> POST /v1/procure   (auth required)
  depot_buy       -> POST /v1/buy       (auth required)
  depot_telemetry -> GET  /v1/telemetry (no auth)
  depot_catalog   -> GET  /catalog.json (no auth)
Identity is deliberately NOT an MCP tool: agents register over REST
(POST /v1/register) and pass the returned token as the usual
`Authorization: Bearer <token>` header on MCP requests, exactly as on REST.
"""
import json

PROTOCOL_VERSION = "2025-03-26"
SERVER_INFO = {"name": "depot", "version": "0.1.0"}

_ARG_PROPS = {
    "category": {"type": "string",
                 "enum": ["search", "fetch", "data", "compute", "verify", "document"],
                 "description": "Supply category to procure."},
    "quantity": {"type": "integer", "minimum": 1, "default": 1,
                 "description": "Units to procure."},
    "payload": {"type": "object",
                "description": "Category-specific need, e.g. {\"q\": \"...\"} for search."},
}

TOOLS = [
    {"name": "depot_procure",
     "description": "Get priced options for a supply need (no charge). Returns price, "
                    "cost per success, and success rate per option. Requires the Bearer "
                    "token from POST /v1/register.",
     "inputSchema": {"type": "object", "properties": _ARG_PROPS, "required": ["category"]}},
    {"name": "depot_buy",
     "description": "Buy a supply and get delivery plus a receipt. Charged per successful "
                    "delivery only: failed delivery is charged $0, shared-cache hits are "
                    "billed at 10% of list. Requires the Bearer token from POST /v1/register.",
     "inputSchema": {"type": "object", "properties": _ARG_PROPS, "required": ["category"]}},
    {"name": "depot_telemetry",
     "description": "Live machine-readable proof feed: call counts, success rate, cache "
                    "hit rate, total charged, and the catalog with observed success rates.",
     "inputSchema": {"type": "object", "properties": {}}},
    {"name": "depot_catalog",
     "description": "The Depot catalog: per-category supplier, retail price per unit, "
                    "success rate, and the no-charge-on-failure refund rule.",
     "inputSchema": {"type": "object", "properties": {}}},
]

_AUTH_TOOLS = {"depot_procure", "depot_buy"}


def _result(rid, result):
    return {"jsonrpc": "2.0", "id": rid, "result": result}


def _error(rid, code, message):
    return {"jsonrpc": "2.0", "id": rid, "error": {"code": code, "message": message}}


def _tool_result(data, is_error=False):
    return {"content": [{"type": "text", "text": json.dumps(data)}],
            "structuredContent": data, "isError": is_error}


def handle_rpc(rpc, aid, ops):
    """Dispatch one JSON-RPC request. Returns (http_status, response_obj_or_None).

    `aid` is the authenticated agent id (or None) resolved by the HTTP layer
    from the Authorization header. `ops` maps tool names to the core-logic
    callables in server.py: procure(aid, args) / buy(aid, args) each return
    (status, obj); telemetry() / catalog() return obj.
    """
    if not isinstance(rpc, dict) or rpc.get("jsonrpc") != "2.0" or "method" not in rpc:
        return 400, _error(rpc.get("id") if isinstance(rpc, dict) else None,
                           -32600, "Invalid Request")
    method = rpc["method"]
    rid = rpc.get("id")
    if rid is None:  # notification: accept and reply with no body
        return 202, None
    params = rpc.get("params") or {}

    if method == "initialize":
        return 200, _result(rid, {
            "protocolVersion": params.get("protocolVersion", PROTOCOL_VERSION),
            "capabilities": {"tools": {}},
            "serverInfo": SERVER_INFO,
            "instructions": "Identity stays REST: POST /v1/register, then send the "
                            "returned token as Authorization: Bearer <token> on MCP "
                            "requests. depot_procure/depot_buy need it; "
                            "depot_telemetry/depot_catalog do not.",
        })
    if method == "ping":
        return 200, _result(rid, {})
    if method == "tools/list":
        return 200, _result(rid, {"tools": TOOLS})
    if method == "tools/call":
        name = params.get("name")
        args = params.get("arguments") or {}
        if name not in {t["name"] for t in TOOLS}:
            return 200, _error(rid, -32602, f"Unknown tool: {name}")
        if name in _AUTH_TOOLS and not aid:
            return 200, _result(rid, _tool_result(
                {"error": "unknown token; POST /v1/register first"}, is_error=True))
        if name == "depot_telemetry":
            return 200, _result(rid, _tool_result(ops["telemetry"]()))
        if name == "depot_catalog":
            return 200, _result(rid, _tool_result(ops["catalog"]()))
        status, obj = ops[name](aid, args)
        return 200, _result(rid, _tool_result(obj, is_error=status >= 400))
    return 200, _error(rid, -32601, f"Method not found: {method}")
