"""Mechanical checks. Run elevated with the agent live."""
import sys, json, time, statistics, platform
sys.path.insert(0, "C:\\ProgramData\\RuntimeBroker\\agent")
import hid, capture
g = capture.Grabber()
res = {"pass": True, "checks": {}}
def put(k, ok, detail=""):
    res["checks"][k] = {"ok": bool(ok), "detail": detail}
    if not ok: res["pass"] = False
sw, sh = g.size()
put("size", sw >= 1280 and sh >= 720, str(sw) + "x" + str(sh))
put("platform", platform.release() != "10", platform.release())
gaps, black = [], 0
for _ in range(20):
    t = time.perf_counter()
    f = g.frame(None, 68, force=True)
    gaps.append((time.perf_counter() - t) * 1000)
    if f is None: black += 1
put("frames", black < 20, str(20 - black) + "/20 produced")
try:
    p95 = statistics.quantiles(gaps, n=20)[18]
except statistics.StatisticsError:
    p95 = max(gaps)
put("interval_p95", p95 < 90, "p95 %.1fms" % p95)
put("capture_mode", g.mode == "dxgi", g.mode)
worst = 0
for gx in (0.2, 0.5, 0.8):
    for gy in (0.2, 0.5, 0.8):
        tx, ty = int(sw * gx), int(sh * gy)
        hid.move(tx, ty); time.sleep(0.05)
        ax, ay = hid.cursor()
        worst = max(worst, abs(ax - tx), abs(ay - ty))
put("coords", worst <= 3, "worst drift " + str(worst) + "px")
try:
    import winreg
    k = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                       r"SOFTWARE\Microsoft\Windows NT\CurrentVersion")
    build = winreg.QueryValueEx(k, "CurrentBuildNumber")[0]
    put("build", int(build) >= 26100, build)
except Exception as e:
    put("build", False, str(e))
print(json.dumps(res, indent=1))
open(time.strftime("verify-%Y%m%d-%H%M.json"), "w").write(json.dumps(res, indent=1))
sys.exit(0 if res["pass"] else 1)


