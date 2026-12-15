# Vercel Python entrypoint: re-export Depot's stdlib handler.
# Vercel looks for a `handler` (BaseHTTPRequestHandler subclass) in api/*.py.
import os, sys
_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)
try:
    os.chdir(_ROOT)  # server.py reads static/ relative to the repo root
except Exception:
    pass
from server import H as handler
