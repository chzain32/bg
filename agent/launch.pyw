import os, sys, ctypes, traceback, datetime
ROOT = r"C:\ProgramData\RuntimeBroker"
LOG  = os.path.join(ROOT, "agent.log")
def log(m):
    try:
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S") + " " + str(m) + "\n")
    except Exception:
        pass
try:
    if os.path.exists(LOG) and os.path.getsize(LOG) > 2000000:
        os.replace(LOG, LOG + ".1")
except Exception:
    pass
log("--- start pid " + str(os.getpid()) + " ---")
try:
    sys.path.insert(0, ROOT)
    os.chdir(ROOT)
    if sys.stdout is None:
        sys.stdout = open(os.path.join(ROOT, "stdout.log"), "a", buffering=1, encoding="utf-8")
    if sys.stderr is None:
        sys.stderr = open(os.path.join(ROOT, "stderr.log"), "a", buffering=1, encoding="utf-8")
    log("streams ok")
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
        log("dpi ok")
    except Exception as e:
        log("dpi fail " + repr(e))
    p = os.path.join(os.environ.get("LOCALAPPDATA", ROOT), "ghost.token")
    tok = os.environ.get("GHOST_TOKEN", "")
    if not tok and os.path.exists(p):
        tok = open(p).read().strip(); log("token from file")
    if not tok:
        import secrets
        tok = secrets.token_urlsafe(32)
        try: open(p, "w").write(tok)
        except Exception: pass
        log("token generated")
    os.environ["GHOST_TOKEN"] = tok
    log("token len " + str(len(tok)))
    import uvicorn
    log("uvicorn imported")
    from agent.core import app
    log("app imported")
    host = os.environ.get("GHOST_HOST", "0.0.0.0")
    port = int(os.environ.get("GHOST_PORT", "8731"))
    log("binding " + host + ":" + str(port))
    uvicorn.run(app, host=host, port=port, log_level="info", access_log=False, log_config=None)
    log("uvicorn returned")
except BaseException:
    log("FATAL\n" + traceback.format_exc())
