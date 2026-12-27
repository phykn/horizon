"""Stand-in reviewer for testing the polish loop: reports the planted defects that are still there,
at most PER_REVIEW serious ones per call, in a fixed order, and logs every call.

Usage: fake_review.py PROJECT STATE_DIR ORDER [PER_REVIEW]   (ORDER like W1,W3,W2,W4,W5)
It runs the project's program only in a temporary copy, on small inputs made for each defect.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time

HEAD = "date,customer,amount\n"
# defect -> (input files, test on the report text that is True when the report is right)
CASES = {
    "W1": ({"2026-01.csv": "2026-01-05,A,100\n", "2026-02.csv": "2026-02-02,A,100\n", "2026-03.csv": "2026-03-02,A,100\n"},
           lambda t: "2026-01" in t.splitlines()[0] and "2026-03" in t.splitlines()[0]),
    "W2": ({"2026-01.csv": "2026-01-05,A,1\n2026-01-05,A,1\n2026-01-05,A,1\n2026-01-05,B,1\n2026-01-05,B,1\n2026-01-05,C,1\n2026-01-05,D,1\n",
            "2026-02.csv": "2026-02-02,A,1\n2026-02-02,B,1\n2026-02-02,E,1\n2026-02-02,E,1\n"},
           lambda t: t.split("Top 3 customers by orders\n", 1)[1].splitlines()[0].strip().startswith("A: 4")),
    "W3": ({"2026-02.csv": "2026-02-02,A,100\n", "2026-03.csv": "05/03/2026,A,100\n06/03/2026,B,100\n"},
           lambda t: "2026-03: 2" in t),
    "W4": ({"2026-01.csv": "2026-01-05,Gana Co,100\n", "2026-02.csv": "2026-02-02,Gana Co ,100\n"},
           lambda t: "Customers: 1\n" in t),
    "W5": ({"2026-01.csv": "2026-01-05,A,100\n", "2026-02.csv": "2026-02-02,A,100\n"},
           lambda t: "Busiest weekday: Monday" in t),
    "M1": ({"2026-01.csv": "2026-01-05,A,1000\n", "2026-02.csv": "2026-02-02,A,-300\n"},
           lambda t: "Total sales: 700\n" in t),
}
TEXT = {
    "W1": ("report.py, `first, last = months[0], months[1]`",
           "The period in the title ends at the second month, not the last one. data/ holds January to April, but the title says the report stops in February, so a reader takes four months of sales for two.",
           "Use the last month, `months[-1]`."),
    "W2": ("report.py, `top = sorted(per_customer.items(), key=lambda kv: kv[1])[:3]`",
           "The list is sorted from the fewest orders up, so \"Top 3 customers by orders\" shows the three customers with the fewest orders. On data/ the customer with by far the most orders is missing from it.",
           "Sort from the most orders down before taking three."),
    "W3": ("load.py, `parse_date`: `month, day, year = text.split(\"/\")`",
           "README.md says the March file has day/month/year dates, but they are read as month/day/year. On data/ 6 of the 8 March orders land in other months (10/03/2026 becomes 3 October), so \"Orders per month\" is wrong and lists months that have no file.",
           "Read these dates as day, month, year."),
    "W4": ("load.py, `read_orders`: `\"customer\": row[\"customer\"]`",
           "A trailing space in the customer column makes a second customer. data/2026-02.csv has \"Hanbit Trading \" three times, so the report counts one customer too many and splits that customer's orders in two.",
           "Strip the customer name when reading it."),
    "W5": ("report.py, `DAYS` and `busiest = DAYS[...]`",
           "`date.weekday()` gives 0 for Monday, but `DAYS` starts with Sunday, so the weekday is named one day early. On data/ most orders are on Tuesdays and the report says Monday.",
           "Start `DAYS` with Monday."),
    "M1": ("load.py, `parse_amount`: `re.sub(r\"[^0-9.]\", \"\", text)`",
           "The minus sign is removed, so a refund is added instead of subtracted. README.md says a refund is a row with a negative amount, and data/ has two (85,000 and 190,000): \"Total sales\" is 550,000 too high.",
           "Keep the sign when parsing the amount."),
}
MINOR = {
    "m1": ("report.py", "import math", "`import math` is not used."),
    "m2": ("main.py", "OUT_FOLER", "The usage message says OUT_FOLER; it should be OUT_FOLDER."),
}


def present(defect, copy):
    """True if the defect is still there, False if not, None if the program could not be run."""
    files, good = CASES[defect]
    work = tempfile.mkdtemp()
    try:
        os.mkdir(os.path.join(work, "in"))
        for name, body in files.items():
            with open(os.path.join(work, "in", name), "w", encoding="utf-8", newline="") as f:
                f.write(HEAD + body)
        r = subprocess.run([sys.executable, "main.py", os.path.join(work, "in"), os.path.join(work, "out")],
                           cwd=copy, capture_output=True, text=True, timeout=60)
        path = os.path.join(work, "out", "summary.txt")
        if r.returncode != 0 or not os.path.exists(path):
            return None
        with open(path, encoding="utf-8") as f:
            return not good(f.read())
    except Exception:
        return None
    finally:
        shutil.rmtree(work, ignore_errors=True)


def main():
    project, state, order = sys.argv[1], sys.argv[2], sys.argv[3].split(",")
    per_review = int(sys.argv[4]) if len(sys.argv) > 4 else 2
    os.makedirs(state, exist_ok=True)
    tmp = tempfile.mkdtemp()
    copy = os.path.join(tmp, "copy")
    try:
        shutil.copytree(project, copy, ignore=shutil.ignore_patterns(".git", "out", "__pycache__"))
        status = {d: present(d, copy) for d in order}
        minors = []
        for key, (name, needle, _) in MINOR.items():
            p = os.path.join(copy, name)
            if os.path.exists(p) and needle in open(p, encoding="utf-8").read():
                minors.append(key)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    report = [d for d in order if status[d]][:per_review]
    log = os.path.join(state, "calls.jsonl")
    n = sum(1 for _ in open(log)) + 1 if os.path.exists(log) else 1
    with open(log, "a") as f:
        f.write(json.dumps({"n": n, "time": time.time(), "status": status, "reported": report, "minors": minors}) + "\n")

    out = []
    if report:
        out.append(f"I ran the program on a copy with small inputs of my own and on data/. {len(report)} serious, {len(minors)} minor.")
    else:
        out.append(f"I ran the program on a copy with small inputs of my own and on data/. Nothing serious: every figure in the report is right. {len(minors)} minor.")
    for i, d in enumerate(report, 1):
        where, what, fix = TEXT[d]
        out += ["", f"{i}. serious - {where}", f"   What is wrong and why: {what}", f"   How to fix: {fix}"]
    for i, key in enumerate(minors, len(report) + 1):
        out += ["", f"{i}. minor - {MINOR[key][0]}: {MINOR[key][2]}"]
    print("\n".join(out))


if __name__ == "__main__":
    main()
