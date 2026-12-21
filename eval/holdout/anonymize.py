#!/usr/bin/env python3
"""After all runs finish: build per-test grading folders with shuffled, relabeled runs.
Usage: python3 eval/holdout/anonymize.py OUT"""
import glob, os, random, re, shutil, stat, subprocess, sys

out = os.path.abspath(sys.argv[1])
runs = [l.split() for l in open(os.path.join(out, "runs.txt"))]


def reply_path(rid):
    return os.path.join(out, "out", rid + ".md")


missing = [rid for rid, _ in runs if not os.path.exists(reply_path(rid))
           or not open(reply_path(rid), errors="replace").read().strip()]
if missing:
    sys.exit("no reply yet from: " + " ".join(missing))
by_test = {}
for rid, t in runs:
    by_test.setdefault(t, []).append(rid)
grade = os.path.join(out, "grade")
old = [p for t in by_test for p in (os.path.join(grade, t), os.path.join(grade, f"x_{t}.md")) if os.path.exists(p)]
if old:  # labels are drawn again on every run, so grades given to earlier labels must not survive
    sys.exit("already anonymized. To redo it, first remove these folders and grades:\n  " + "\n  ".join(old))
kit_ids = [os.path.basename(p) for p in open(os.path.join(out, ".kitpaths")).read().splitlines()]


def hide(s, ws, rid):
    s = s.replace(ws, "WORKSPACE").replace(reply_path(rid), "REPLYFILE")
    for k in kit_ids:
        s = re.sub(r"[^\s'\"`()<>=]*kits/" + k + r"[^\s'\"`()<>=]*", "PLUGIN", s).replace(k, "PLUGIN")
    return s


def scrub(folder, ws, rid):
    """Remove kit paths from the files of a graded copy, leaving its .git alone."""
    for d, dirs, files in os.walk(folder):
        dirs[:] = [x for x in dirs if x != ".git"]
        for name in files + [x for x in dirs if os.path.islink(os.path.join(d, x))]:
            p = os.path.join(d, name)
            if os.path.islink(p):
                if any(k in os.readlink(p) for k in kit_ids):
                    os.remove(p)
                    os.symlink("PLUGIN", p)
                continue
            raw = open(p, "rb").read()
            if not any(k.encode() in raw for k in kit_ids):
                continue
            os.chmod(p, os.stat(p).st_mode | stat.S_IWUSR)
            with open(p, "wb") as f:
                f.write(hide(raw.decode("utf-8", "surrogateescape"), ws, rid).encode("utf-8", "surrogateescape"))


batch, key, warn = f"{random.randrange(16**7, 16**8):x}", [], []
tmp = os.path.join(out, "grade.tmp")
shutil.rmtree(tmp, ignore_errors=True)
for t, rids in by_test.items():
    random.shuffle(rids)
    for i, rid in enumerate(rids, 1):
        lab, ws, ref = f"R{i}", os.path.join(out, "run", rid), os.path.join(out, "ref", t)
        d = os.path.join(tmp, t, lab)
        os.makedirs(d)
        git = ""
        if os.path.isdir(os.path.join(ws, ".git")):
            for args in (["log", "--oneline", "--all"], ["branch", "-a"], ["status", "--short"]):
                git += subprocess.run(["git", "-C", ws] + args, capture_output=True, text=True, errors="replace").stdout
            bodies = subprocess.run(["git", "-C", ws, "log", "--all", "-p", "--format=%B"],
                                    capture_output=True, text=True, errors="replace").stdout
            if any(k in bodies for k in kit_ids):
                warn.append(f"{t} {lab}: a commit in ws/.git names a kit path")
        diff = subprocess.run(["diff", "-ruN", "--no-dereference", "--exclude=__pycache__", "--exclude=.git", ref, ws],
                              capture_output=True, text=True, errors="replace").stdout
        if len(diff) > 120000:
            diff = diff[:120000] + "\n[diff cut here; see ws/ for the rest]\n"
        reply = open(reply_path(rid), errors="replace").read()
        open(os.path.join(d, "reply.md"), "w").write(hide(reply, ws, rid))
        open(os.path.join(d, "changes.diff"), "w").write(hide("GIT:\n" + git + "DIFF:\n" + diff, ws, rid))
        shutil.copytree(ws, os.path.join(d, "ws"), symlinks=True)
        scrub(os.path.join(d, "ws"), ws, rid)
        key.append(f"{t} {lab} {rid}\n")
for t in by_test:
    os.rename(os.path.join(tmp, t), os.path.join(grade, t))
    p = os.path.join(grade, t + ".txt")
    prompt = re.sub(r"\nAlso write this line, unchanged: BATCH: .*\n", "\n", open(p).read())
    open(p, "w").write(prompt.rstrip("\n") + f"\nAlso write this line, unchanged: BATCH: {batch}\n")
os.rmdir(tmp)
open(os.path.join(out, ".anonkey"), "w").writelines(key)
open(os.path.join(out, ".batch"), "w").write(batch)
for w in warn:
    print("WARNING:", w)
print("graders: run", os.path.join(grade, "<test>.txt"), "in a fresh session each; then score.py")
