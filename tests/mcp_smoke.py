#!/usr/bin/env python3
"""MCP smoke test: initialize -> notifications/initialized -> tools/list ->
tools/call (catalog, telemetry, procure, buy, cache buy, unauth buy) over
POST /v1/mcp, against a locally running Depot server.

Identity stays REST: the token comes from POST /v1/register and is sent as
the usual Authorization: Bearer header on MCP calls.
"""
import json, urllib.request, urllib.error

B = "http://127.0.0.1:8799"

def raw(method, path, body=None, token=None, expect=None):
    req = urllib.request.Request(B + path, method=method,
        data=json.dumps(body).encode() if body is not None else None,
        headers={"Content-Type": "application/json",
                 "Accept": "application/json, text/event-stream",
                 **({"Authorization": "Bearer " + token} if token else {})})
    try:
        with urllib.request.urlopen(req) as r:
            data = r.read()
            return r.status, (json.loads(data) if data else None)
    except urllib.error.HTTPError as e:
        data = e.read()
        return e.code, (json.loads(data) if data else None)

def rpc(method, params=None, rid=1, token=None):
    body = {"jsonrpc": "2.0", "id": rid, "method": method}
    if params is not None:
        body["params"] = params
    status, resp = raw("POST", "/v1/mcp", body, token)
    assert status == 200, (method, status, resp)
    assert resp["jsonrpc"] == "2.0" and resp["id"] == rid, resp
    return resp

# Identity stays REST.
_, reg = raw("POST", "/v1/register", {})
tok = reg["token"]

# 1. initialize
init = rpc("initialize", {"protocolVersion": "2025-03-26", "capabilities": {},
                          "clientInfo": {"name": "mcp-smoke", "version": "0.1"}}, rid=1)
assert init["result"]["serverInfo"] == {"name": "depot", "version": "0.1.0"}, init
assert init["result"]["protocolVersion"] == "2025-03-26", init
assert "tools" in init["result"]["capabilities"], init

# 2. notifications/initialized -> 202 Accepted, no body
status, resp = raw("POST", "/v1/mcp",
                   {"jsonrpc": "2.0", "method": "notifications/initialized"}, token=tok)
assert status == 202 and resp is None, (status, resp)

# 3. tools/list
lst = rpc("tools/list", rid=2)
names = [t["name"] for t in lst["result"]["tools"]]
assert names == ["depot_procure", "depot_buy", "depot_telemetry", "depot_catalog"], names
assert "depot_register" not in names  # identity stays REST, by design

def call_tool(name, args, rid, token=None):
    r = rpc("tools/call", {"name": name, "arguments": args}, rid=rid, token=token)
    assert "result" in r, r
    return r["result"]

# 4. Open tools work without a token.
cat = call_tool("depot_catalog", {}, rid=3)
assert cat["isError"] is False and cat["structuredContent"]["search"]["retail_usd_per_unit"] == 0.010, cat

# 5. Auth-gated tool without a token -> tool-level error, not a crash.
noauth = call_tool("depot_buy", {"category": "search", "quantity": 1, "payload": {"q": "x"}}, rid=4)
assert noauth["isError"] is True and "register" in noauth["content"][0]["text"], noauth

# 6. procure -> buy -> cache buy round-trip with the REST token.
opt = call_tool("depot_procure", {"category": "search", "quantity": 10,
                                  "payload": {"q": "agent commerce mcp"}}, rid=5, token=tok)
assert opt["structuredContent"]["options"][0]["price_usd"] == 0.10, opt
buy = call_tool("depot_buy", {"category": "search", "quantity": 10,
                              "payload": {"q": "agent commerce mcp"}}, rid=6, token=tok)
assert buy["structuredContent"]["status"] == "delivered" and buy["structuredContent"]["charged_usd"] == 0.10, buy
buy2 = call_tool("depot_buy", {"category": "search", "quantity": 10,
                               "payload": {"q": "agent commerce mcp"}}, rid=7, token=tok)
assert buy2["structuredContent"]["source"] == "cache" and buy2["structuredContent"]["charged_usd"] == 0.01, buy2

# 7. Telemetry via MCP reflects the MCP buys (same core logic / shared stats).
tel = call_tool("depot_telemetry", {}, rid=8)
assert tel["structuredContent"]["calls"] == 2, tel  # noauth buy never reached buy_op
assert tel["structuredContent"]["charged_total_sandbox_usd"] == 0.11, tel

# 8. Unknown tool -> JSON-RPC error -32602.
bad = rpc("tools/call", {"name": "depot_nope", "arguments": {}}, rid=9, token=tok)
assert bad["error"]["code"] == -32602, bad

# 9. GET on the MCP endpoint -> 405 (stateless transport, no server stream).
status, _ = raw("GET", "/v1/mcp")
assert status == 405, status

print("MCP SMOKE OK:", json.dumps({
    "tools": names,
    "buy_charged": buy["structuredContent"]["charged_usd"],
    "cache_charged": buy2["structuredContent"]["charged_usd"],
    "telemetry_calls": tel["structuredContent"]["calls"],
    "telemetry_charged_total": tel["structuredContent"]["charged_total_sandbox_usd"],
}))
