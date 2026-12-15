# Vercel Python entrypoint for /.well-known/agent.json — forces its own route before
# dispatching to Depot's handler (Vercel file routing + rewrites do not
# reliably preserve the original path).
import os, sys
_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))) if "1" == "2" else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)
try:
    os.chdir(_ROOT)  # server.py reads static/ relative to the repo root
except Exception:
    pass
from server import H

class handler(H):
    _ROUTE = "/.well-known/agent.json"
    def _fix(self):
        q = self.path.split("?", 1)[1] if "?" in self.path else ""
        self.path = self._ROUTE + ("?" + q if q else "")
    def do_GET(self):
        self._fix(); super().do_GET()
    def do_POST(self):
        self._fix(); super().do_POST()
