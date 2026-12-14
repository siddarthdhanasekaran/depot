#!/usr/bin/env python3
"""Serper adapter tests — HTTP layer stubbed, NO real Serper call, NO real key.

Proves:
  A. SERPER_API_KEY set + stubbed Serper-shaped 200 -> delivery parsed into
     Depot's shape, charged full price; repeat buy serves from cache at 10%
     with no second upstream call.
  B. Key set + upstream HTTP 500, and key set + transport exception ->
     failed_refunded, charged $0, nothing added to the charged total.
  C. Key unset -> mock path unchanged, stub never called.
Run from the depot/ directory:  python3 tests/serper_adapter_test.py
"""
import json, os, sys, threading, urllib.request
from http.server import ThreadingHTTPServer

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.chdir(os.path.join(os.path.dirname(__file__), ".."))  # server reads static/ relatively
import server

# --- Stubbed HTTP layer -------------------------------------------------------
stub_calls = []
stub_mode = {"kind": "ok"}

SERPER_FIXTURE = {
    "searchParameters": {"q": "depot adapter test", "type": "search"},
    "organic": [
        {"position": 1, "title": "Stub Result One", "link": "https://example.com/one",
         "snippet": "First stubbed snippet."},
        {"position": 2, "title": "Stub Result Two", "link": "https://example.com/two",
         "snippet": "Second stubbed snippet."},
    ],
    "answerBox": {"title": "Stub Answer", "answer": "42"},
}

def fake_http_post_json(url, payload, headers, timeout=15):
    stub_calls.append({"url": url, "payload": payload, "headers": headers})
    assert url == server.SERPER_API_URL, url
    assert headers.get("X-API-KEY") == "test-key-not-real", headers
    if stub_mode["kind"] == "ok":
        return 200, SERPER_FIXTURE
    if stub_mode["kind"] == "http500":
        return 500, {"message": "stub upstream error"}
    raise ConnectionError("stub transport failure")

server.http_post_json = fake_http_post_json

srv = ThreadingHTTPServer(("127.0.0.1", 0), server.H)
B = f"http://127.0.0.1:{srv.server_address[1]}"
threading.Thread(target=srv.serve_forever, daemon=True).start()

def call(method, path, body=None, token=None):
    req = urllib.request.Request(B + path, method=method,
        data=json.dumps(body).encode() if body is not None else None,
        headers={"Content-Type": "application/json",
                 **({"Authorization": "Bearer " + token} if token else {})})
    with urllib.request.urlopen(req) as r:
        return json.loads(r.read())

def register():
    return call("POST", "/v1/register", {})["token"]

def charged_total():
    return call("GET", "/v1/telemetry")["charged_total_sandbox_usd"]

# --- A. Key set, upstream OK: parsed delivery + cache at 10% ------------------
os.environ["SERPER_API_KEY"] = "test-key-not-real"
stub_mode["kind"] = "ok"
tok = register()
buy = call("POST", "/v1/buy", {"category": "search", "quantity": 1,
                               "payload": {"q": "depot adapter test"}}, tok)
assert buy["status"] == "delivered" and buy["source"] == "supplier", buy
assert buy["charged_usd"] == 0.01, buy
d = buy["delivery"]
assert d["supplier"] == "serper" and d["query"] == "depot adapter test", d
assert d["results"][0] == {"title": "Stub Result One", "link": "https://example.com/one",
                           "snippet": "First stubbed snippet.", "position": 1}, d
assert d["results"][1]["title"] == "Stub Result Two", d
assert d["answer_box"]["answer"] == "42", d
assert buy["receipt"]["supplier"] == "serper", buy
assert len(stub_calls) == 1 and stub_calls[0]["payload"] == {"q": "depot adapter test"}, stub_calls
buy2 = call("POST", "/v1/buy", {"category": "search", "quantity": 1,
                                "payload": {"q": "depot adapter test"}}, tok)
assert buy2["source"] == "cache" and buy2["charged_usd"] == 0.001, buy2
assert len(stub_calls) == 1, "cache hit must not call upstream again"
print("A OK: key-set path parses Serper response into a delivery; cache hit at 10% with no 2nd upstream call")

# --- B. Key set, upstream fails (HTTP 500 and transport error): $0 ------------
before = charged_total()
stub_mode["kind"] = "http500"
fail1 = call("POST", "/v1/buy", {"category": "search", "quantity": 1,
                                 "payload": {"q": "unique query http500"}}, tok)
assert fail1["status"] == "failed_refunded" and fail1["charged_usd"] == 0.0, fail1
stub_mode["kind"] = "raise"
fail2 = call("POST", "/v1/buy", {"category": "search", "quantity": 1,
                                 "payload": {"q": "unique query transport"}}, tok)
assert fail2["status"] == "failed_refunded" and fail2["charged_usd"] == 0.0, fail2
assert charged_total() == before, (before, charged_total())
print("B OK: upstream HTTP 500 and transport error both -> failed_refunded, charged $0")

# --- C. Key unset: mock path unchanged, stub untouched ------------------------
del os.environ["SERPER_API_KEY"]
n_stub = len(stub_calls)
tok3 = register()
buy3 = call("POST", "/v1/buy", {"category": "search", "quantity": 1,
                                "payload": {"q": "unique mock query"}}, tok3)
assert buy3["status"] == "delivered" and buy3["charged_usd"] == 0.01, buy3
assert buy3["delivery"]["supplier"] == "depot-search-mock", buy3
assert buy3["delivery"]["result"] == "mock delivery for prototype verification", buy3
assert len(stub_calls) == n_stub, "mock path must not call the HTTP layer"
print("C OK: key-unset path returns the mock, HTTP layer never called")

srv.shutdown()
print("SERPER ADAPTER TESTS OK")
