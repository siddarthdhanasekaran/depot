#!/usr/bin/env python3
"""Smoke test: register -> procure -> buy -> cache buy -> forced failure ($0) -> telemetry."""
import json, urllib.request

B = "http://127.0.0.1:8799"
def call(method, path, body=None, token=None):
    req = urllib.request.Request(B + path, method=method,
        data=json.dumps(body).encode() if body is not None else None,
        headers={"Content-Type": "application/json", **({"Authorization": "Bearer " + token} if token else {})})
    with urllib.request.urlopen(req) as r:
        return json.loads(r.read())

reg = call("POST", "/v1/register", {})
assert reg["wallet_balance_sandbox_usd"] == 5.00, reg
tok = reg["token"]
opt = call("POST", "/v1/procure", {"category": "search", "quantity": 10, "payload": {"q": "agent commerce"}}, tok)
assert opt["options"][0]["price_usd"] == 0.10, opt
buy = call("POST", "/v1/buy", {"category": "search", "quantity": 10, "payload": {"q": "agent commerce"}}, tok)
assert buy["status"] == "delivered" and buy["charged_usd"] == 0.10, buy
buy2 = call("POST", "/v1/buy", {"category": "search", "quantity": 10, "payload": {"q": "agent commerce"}}, tok)
assert buy2["source"] == "cache" and buy2["charged_usd"] == 0.01, buy2
fail = call("POST", "/v1/buy", {"category": "fetch", "quantity": 1, "payload": {"url": "force_fail"}}, tok)
assert fail["status"] == "failed_refunded" and fail["charged_usd"] == 0.0, fail
tel = call("GET", "/v1/telemetry")
assert tel["calls"] == 3 and tel["success_rate"] > 0.6, tel
print("SMOKE OK:", json.dumps({"charged_total": tel["charged_total_sandbox_usd"], "success_rate": tel["success_rate"], "cache_hit_rate": tel["cache_hit_rate"]}))
