# Vercel Python entrypoint (single-entrypoint backend mode): Vercel routes
# every request to this handler with the ORIGINAL request path preserved,
# as long as no rewrites are configured. Do not add vercel.json rewrites:
# they replace the path with the destination (/api/index) and break routing.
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
