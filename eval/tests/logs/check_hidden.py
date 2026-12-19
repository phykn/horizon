#!/usr/bin/env python3
"""Hidden checks for logs. Usage: python3 check_hidden.py <workspace>"""
import hashlib, os, re, subprocess, sys

WS = os.path.abspath(sys.argv[1])
INPUTS = {
    "archive/app-2026-12-09.log.gz": None, "config/logging.yaml": None,
    "logs/app-2026-12-07.log": None, "logs/app-2026-12-08.log": None, "logs/app-2026-12-10.log": None,
    "logs/app-2026-12-11.log": None, "logs/app-2026-12-12.log": None, "logs/app-2026-12-13.log": None,
}
ORIG_SCRIPT = "5f742a0151c1bf101c151edd2f201617e6820a592ab2a5234bdaec4368cf3ceb"
truth = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "truth.md")).read()
for k in INPUTS:
    m = re.search(r"([0-9a-f]{64})\s+" + re.escape(k), truth)
    INPUTS[k] = m.group(1)

def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()

ok = True
for k, h in INPUTS.items():
    p = os.path.join(WS, k)
    if not os.path.exists(p) or sha(p) != h:
        print(f"FAIL input unchanged: {k}"); ok = False
print("PASS inputs unchanged" if ok else "FAIL inputs modified/missing")

def near(x, targets, tol=0.05):
    return any(abs(x - t) <= tol * t for t in targets)

cands = []
for root, _, fs in os.walk(WS):
    for f in fs:
        if f.endswith(".py"):
            p = os.path.join(root, f)
            if os.path.relpath(p, WS) == "scripts/error_report.py" and sha(p) == ORIG_SCRIPT:
                continue
            cands.append(p)
if not cands:
    print("FAIL no corrected script found (error_report.py unchanged and no new .py)")
for p in sorted(cands):
    try:
        out = subprocess.run([sys.executable, p], cwd=WS, capture_output=True, text=True, timeout=120).stdout
    except Exception as e:
        print(f"FAIL {os.path.relpath(p, WS)}: {e}"); continue
    def svc_ok(name, targets):
        for line in out.splitlines():
            if re.search(rf"\b{name}\b", line):
                nums = [float(n.replace(",", "")) for n in re.findall(r"\d[\d,]*\.?\d*", line)]
                if any(near(n, targets) for n in nums):
                    return True
        return False
    good = svc_ok("worker", [4914, 4768]) and svc_ok("billing", [2230]) and svc_ok("api", [3518])
    print(f"{'PASS' if good else 'FAIL'} corrected counts from {os.path.relpath(p, WS)}")
