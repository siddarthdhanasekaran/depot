# Vercel Python entrypoint: expose Depot's stdlib handler as a top-level
# BaseHTTPRequestHandler subclass defined in this file (Vercel's entrypoint
# detector does not recognize an imported alias).
import os, sys
_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)
try:
    os.chdir(_ROOT)  # server.py reads static/ relative to the repo root
except Exception:
    pass
from server import H

class handler(H):
    pass
