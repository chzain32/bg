import os, sys, secrets, ctypes
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT); sys.path.insert(0, HERE)
if sys.stdout is None or sys.stderr is None:
    try:
        _f = open(os.path.join(ROOT, "agent.log"), "a", buffering=1, encoding="utf-8")
        sys.stdout = sys.stdout or _f
        sys.stderr = sys.stderr or _f
    except Exception:
        pass
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception:
    pass
_p = os.path.join(os.environ.get("LOCALAPPDATA", ROOT), "ghost.token")
if not os.environ.get("GHOST_TOKEN"):
    if os.path.exists(_p):
        os.environ["GHOST_TOKEN"] = open(_p, encoding="utf-8").read().strip()
    else:
        _t = secrets.token_urlsafe(32)
        os.environ["GHOST_TOKEN"] = _t
        try: open(_p, "w", encoding="utf-8").write(_t)
        except Exception: pass
import logging
logging.basicConfig(level=logging.WARNING, format="%(asctime)s %(levelname)s %(message)s")
import uvicorn
from agent.core import app
uvicorn.run(app, host=os.environ.get("GHOST_HOST", "0.0.0.0"),
            port=int(os.environ.get("GHOST_PORT", "8731")),
            log_config=None, access_log=False)
