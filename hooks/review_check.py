"""Reminds the session, once, when it is about to finish several changed code files that no other agent reviewed.

Claude Code runs it at session start ("start": remember where this session begins) and whenever the session is
about to end its turn ("stop"). It reads the part of the session log written since the last check and looks at the
project: who wrote a file follows from file and commit times and the times of the session's own commands, so that the
person's edits or a pull do not count; how much changed follows from a record of checksums, one per line, made at the
last check. No AI calls, no network. It prints nothing when all is well, and any error means no reminder: this check
must never keep the person from getting their answer.
"""
import collections, datetime, glob, json, os, re, subprocess, sys, tempfile, time, zlib

MIN_FILES, MIN_LINES = 3, 30  # code files apart from tests; added plus removed lines over all of them
CARRY_LINES = 60              # a request with this many, in too few files, adds up with the next ones
LONG = 30                     # seconds: a longer command says little about who saved a file meanwhile
BUDGET = 4                    # seconds; then give up silently, for the whole session
RECORD = 200000               # lines in the record of one project; beyond it, only Edit and Write calls count
CODE = set("""py pyi ipynb js jsx mjs cjs ts tsx mts cts vue svelte astro html htm css scss sass less swift m mm h c cc
cpp cxx hpp hh cs java kt kts go rs rb php pl lua r jl scala clj ex exs erl hs ml fs dart sql sh bash zsh fish ps1 bat
tf proto graphql gd glsl metal wgsl zig nim sol ejs erb hbs pug jsp xaml""".split())
SKIP_DIRS = set("node_modules vendor dist site-packages __pycache__ venv env .venv .tox .next .nuxt Pods DerivedData".split())
BUILD_DIRS = {"build", "out", "target", "coverage", "bin", "obj"}  # skipped only without git, which knows better
TEST = re.compile(r"(^|/)(tests?|__tests__|specs?|e2e|fixtures?)/|(^|/)(test_[^/]*|conftest\.py)$|[._-](test|spec)s?\.\w+$", re.I)
TEST_NAME = re.compile(r"[a-z0-9.](Tests?|Spec)(/|\.\w+$)")  # AppTests/, StoreTests.swift
# Git commands that rewrite files the session did not write itself.
GIT_MOVES = re.compile(r"\bgit\b[^\n;&|]*\b(stash|pull|merge|rebase|reset|restore|revert|cherry-pick|checkout(?!\s+-b)|switch(?!\s+-c)|worktree)\b")
# Commands that leave the project's code alone, tests and builds included.
HARMLESS = re.compile(r"""(?:\w+=\S*\s+)*(?:(?:sudo|time|command|npx|timeout\s+\S+|uv\s+run|poetry\s+run)\s+)*(?:
    git(?!\s+(?:apply|am|mv)\b)|cd|ls|xargs\s+(?:wc|ls|cat|grep|head|rg)|cat|head|tail|grep|rg|wc|sort|uniq|cut|jq|echo|printf|sleep|true|test|\[|pwd|which|date|diff|stat|file|du|ps|kill|curl|mkdir|open|gh|
    find(?!.*-(?:exec|delete))|sed\s+-n|pytest|source|\.\s|export|for|while|if|do|then|done|fi|else|mypy|pyright|ruff\s+check|eslint|(?:ba|z)?sh\s+\S*test\S*\.sh|\./\S*test\S*\.sh|python\d?\s+-m\s+(?:pytest|unittest|py_compile)|jest|vitest|tsc|make\s+(?:test|build|check)|
    (?:npm|pnpm|yarn|bun)\s+(?:test|(?:run\s+)?(?:test|build|lint|typecheck|check|dev|start|e2e|i|ci|install)[\w:-]*)|xcodebuild|docker|
    (?:cargo|go|swift|dotnet|gradle|\./gradlew|mvn)\s+(?:test|build|check|run|vet))(?:\s|$|:)""", re.X)
WRITES = re.compile(r"(?<![\d&=<-])>{1,2}(?!&|\s*/dev/null|=)|\btee\b|--fix\b|--write\b")
CD = re.compile(r"""(?:^|[;&|(\n])\s*(?:cd|git\s+-C)\s+("[^"]+"|'[^']+'|[^\s;&|)]+)""")
BRIEF = "Review the work against its goal"  # from the brief in skills/polish/SKILL.md
REVIEW_LABEL = re.compile(r"\breview(?:er|ing)?\b|\baudit\b|검토|점검|리뷰", re.I)
MAKES = re.compile(r"\b(?:build|add|implement|create|write|make|fix)\b|만들|구현|추가|작성|고치|수정", re.I)
STANDING = re.compile(r"horizon:[^\n]*polish only when I ask", re.I)

# "No review", as people type it. What it misses costs one short line: the reminder itself tells the session to
# respect a no. What it wrongly matches loses a reminder, so sentences about reviews in the person's product are left out.
_KO = r"(?:검토|리뷰어?|폴리시|polish|review)(?:는|은|를|을|도|까지)?\s*(?:(?:아직은?|지금은?|이번엔|이번에는|이번만|따로|굳이|더|그냥|다시|에이전트[는를]?)\s*)*"
_EN = r"(?:(?:the|a|an|any|another|more|further|code|horizon|other|second|need|to|want|have\s+to|bother|for|with|even|run|start|do|use|your|this)\s+)*"
NO_REVIEW = re.compile(
    _KO + r"(?:(?:하지|돌리지|쓰지|받지|시키지|걸지)\s*(?:는\s*)?(?:마|말)|안\s*(?:해|받아|돌려|시켜|써)도\s*(?:돼|되|됩|된|될|괜찮|상관)"
          r"|안\s*(?:할래|할게|할\s*거|받을래)|(?:할\s*)?필요\s*(?:는|도)?\s*없(?!는|을\s*때|으면)|불필요(?!한)|금지|됐(?:어|다|고|습|음)|패스|그만"
          r"|(?:내가|제가|직접)\s*(?:할게|할께|할|하겠)|나중에(?!\s*(?:만들|추가|구현|넣))|생략|건너|스킵|빼고|말고|없이(?!도))"
    r"|\b(?:no|skip|without)\s+" + _EN + r"(?:review|polish)(?:ing)?\b(?!\s*(?:pages?|screens?|comments?|lists?|sections?|scores?|ratings?|text|forms?|buttons?|data|table|yet)\b)"
    r"|\bno\s+(?:more\s+)?reviews\b\s*(?:please|this\s+time|for\s+now|now|today)?\s*(?:[.,;!)]|$)"
    r"|\b(?:don['’]?t|do\s+not|needn['’]?t|no\s+need|stop)\s+" + _EN + r"(?:review|polish)(?:ing)?\b(?!\s*(?:pages?|screens?|comments?|lists?|buttons?))"
    r"|\b(?:review|polish)(?:ing)?\s+(?:is\s*n['’]?t|is\s+not|not)\s+(?:needed|necessary|required)", re.I)
NOT_A_NO = re.compile(
    r"왜|(?:없이|빼고|생략|건너|스킵)[^\n]*(?:지\s*(?:마|말)|안\s*(?:돼|되)|면\s)|상품|별점|평점|고객|버튼|화면|페이지|목록|댓글"
    r"|\b(?:never|don['’]?t|do\s+not|must\s+not|can['’]?t|cannot)\b[^.\n]*\b(?:without|skip)\b|\b(?:products?|items?|stars?|ratings?|customers?|shops?)\b", re.I)
REQUEST = re.compile(r"줄래|줄\s*수|주세요|해\s*줘|\b(?:can|could|would|will)\s+you\b|\bplease\b", re.I)
QUOTED = re.compile(r"""(?<!\w)'[^'\n]+'(?!\w)|"[^"\n]+"|“[^”\n]+”|‘[^’\n]+’|`[^`\n]+`""")
FROM_NOW_ON = re.compile(r"from now on|this session|\balways\b|앞으로|이제부터|이 세션|항상|매번", re.I)
deadline = time.time() + BUDGET


def left():
    return max(0.1, deadline - time.time())


HEREDOC = re.compile(r"<<-?\s*(['\"]?)(\w+)\1[^\n]*\n.*?^\s*\2\b", re.S | re.M)
INLINE = re.compile(r"\s*(?:\w+=\S*\s+)*(?:python[\d.]*|node|ruby)\s+(?:-c|-e|-)(?:\s|$)")  # a few lines of code, often only to look
WRITES_CODE = re.compile(r"writ|open\(|replace|rename|remove|unlink|shutil|subprocess|system\(|exec|save|dump|touch|format", re.I)
WRITING_TOOL = re.compile(r"writ|edit|creat|replac|insert|renam|mov|patch|apply|refactor|delet|format", re.I)
ABSOLUTE = re.compile(r"""(?<![\w.:/])(~?/[^\s'":;|&<>()]+)/[^\s'":;|&<>()/]+""")


def state_path(event):
    data, sid = os.environ.get("CLAUDE_PLUGIN_DATA"), event.get("session_id") or ""
    if not data or not re.fullmatch(r"[\w-]+", sid):
        return None
    return os.path.join(data, "review-check", sid + ".json")


def save(path, state):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = "%s.%d" % (path, os.getpid())
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(state, f)
    os.replace(tmp, path)


def size(path):
    try:
        return os.path.getsize(path)
    except (OSError, TypeError):
        return 0


def start(event):
    path = state_path(event)
    if path and not os.path.exists(path):  # a resumed or compacted session keeps its own
        save(path, {"offset": size(event.get("transcript_path")), "since": time.time()})
        here = os.path.realpath(event.get("cwd") or os.getcwd())
        save(path + ".lines", {(repo_of(here) or here): record(repo_of(here) or here, bool(repo_of(here)), None)})
        for old in glob.glob(os.path.join(os.path.dirname(path), "*.json*")):
            if time.time() - os.path.getmtime(old) > 90 * 86400:
                os.remove(old)


def read(path, offset=0):
    """The complete log entries after offset, and the offset after them."""
    entries = []
    with open(path, "rb") as f:
        f.seek(offset)
        data = f.read()
    end = data.rfind(b"\n") + 1
    for line in data[:end].split(b"\n"):
        if b'"assistant"' in line or b'"user"' in line or b"queued_command" in line:
            try:
                e = json.loads(line.decode("utf-8", "replace"))
            except ValueError:
                continue
            if isinstance(e, dict):
                entries.append(e)
    return entries, offset + end


def when(entry):
    try:
        return datetime.datetime.strptime(entry["timestamp"][:26].rstrip("Z"), "%Y-%m-%dT%H:%M:%S.%f").replace(
            tzinfo=datetime.timezone.utc).timestamp()
    except (KeyError, TypeError, ValueError):
        return 0


def text_of(content):
    if isinstance(content, str):
        return content
    return "\n".join(b.get("text", "") for b in content or [] if isinstance(b, dict) and b.get("type") == "text")


def said(e):
    """What the person typed in this entry, if it is from the person."""
    if e.get("isMeta") or e.get("isSidechain") or e.get("isCompactSummary"):
        return ""
    a = e.get("attachment")
    if isinstance(a, dict) and a.get("type") == "queued_command" and a.get("commandMode", "prompt") == "prompt":
        origin, text = a.get("origin"), text_of(a.get("prompt"))  # typed while the session was working
    elif e.get("type") == "user":
        origin, text = e.get("origin"), text_of((e.get("message") or {}).get("content"))
    else:
        return ""
    if isinstance(origin, dict) and origin.get("kind") not in (None, "human"):
        return ""
    return "" if text.startswith("<task-notification>") else text


def calls(entries, since):
    """Finished tool calls as (name, input, start, end, cwd); failed ones are left out, except shell commands."""
    open_calls, done = {}, []
    for e in entries:
        content = (e.get("message") or {}).get("content")
        for b in content if isinstance(content, list) else []:
            if not isinstance(b, dict):
                continue
            if b.get("type") == "tool_use":
                open_calls[b.get("id")] = (b.get("name") or "", b.get("input") or {}, when(e), e.get("cwd"))
            elif b.get("type") == "tool_result" and b.get("tool_use_id") in open_calls:
                name, given, t0, cwd = open_calls.pop(b["tool_use_id"])
                if when(e) >= since and (not b.get("is_error") or name in ("Bash", "PowerShell")):
                    done.append((name, given, t0, when(e), cwd))
    return done


def no_review(messages):
    """Whether the person said not to review: False, True, or "always"."""
    for text in messages:
        for part in re.split(r"(?<=[.!?？。])\s|\n", QUOTED.sub(" ", text)):
            if NO_REVIEW.search(part) and not NOT_A_NO.search(part):
                if re.search(r"[?？]\s*$", part) and not REQUEST.search(part):
                    continue  # "can we skip the review?"
                return "always" if FROM_NOW_ON.search(part) else True
    return False


def standing_no(cwd, transcript):
    """The line `horizon: polish only when I ask` in the files that Claude Code reads for this project."""
    home = os.path.expanduser("~")
    files = [os.path.join(os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(home, ".claude"), "CLAUDE.md")]
    files += glob.glob(os.path.join(glob.escape(os.path.dirname(transcript)), "memory", "*.md"))
    d = os.path.abspath(cwd)
    while True:
        files += [os.path.join(d, n) for n in ("CLAUDE.md", "CLAUDE.local.md", "AGENTS.md", os.path.join(".claude", "CLAUDE.md"))]
        if os.path.dirname(d) == d:
            break
        d = os.path.dirname(d)
    for f in files:
        try:
            with open(f, encoding="utf-8", errors="replace") as h:
                if STANDING.search(h.read(200000)):
                    return True
        except OSError:
            pass
    return False


def review_time(done, first_change):
    """When the last review by another agent began, or None."""
    times = []
    for name, given, t0, _, _ in done:
        if name == "Skill":
            skill = str(given.get("skill", "")).split(":")[-1]
            if skill == "polish" or ("review" in skill and t0 >= first_change):
                times.append(t0)
        elif name in ("Agent", "Task"):
            kind, label = str(given.get("subagent_type", "")), str(given.get("description", ""))
            if (kind == "horizon:reviewer" or BRIEF in str(given.get("prompt", "")) or t0 >= first_change and (
                    "review" in kind.lower() or REVIEW_LABEL.search(label) and not MAKES.search(label))):
                times.append(t0)
        elif name == "Bash" and t0 >= first_change and re.search(r"\bcodex\b[^\n;&|]*\breview\b", str(given.get("command", ""))):
            times.append(t0)
    return max(times) if times else None


def git(root, *args):
    return subprocess.run(["git", "-C", root, "-c", "core.quotepath=off"] + list(args), stdout=subprocess.PIPE,
                          stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL, timeout=left(),
                          env=dict(os.environ, GIT_OPTIONAL_LOCKS="0")).stdout.decode("utf-8", "replace")


def repo_of(path):
    d = path
    while True:
        if os.path.exists(os.path.join(d, ".git")):
            return d
        if os.path.dirname(d) == d:
            return None
        d = os.path.dirname(d)


def is_code(path):
    parts = path.replace(os.sep, "/")
    return (parts.rsplit(".", 1)[-1].lower() in CODE and not TEST.search(parts) and not TEST_NAME.search(parts)
            and ".min." not in parts and not SKIP_DIRS.intersection(parts.split("/")[:-1]))


def sums(data):
    return [zlib.crc32(line.rstrip(b"\r")) for line in data.split(b"\n")] if data is not None else None


def difference(old, new):
    a, b = collections.Counter(old or []), collections.Counter(new or [])
    return sum((a - b).values()) + sum((b - a).values())


def content(path):
    try:
        with open(path, "rb") as f:
            return f.read(4000000)
    except OSError:
        return None


def full(root, rel):
    """One spelling for a path, whether it comes from git or from a tool call; on Windows the two differ."""
    return os.path.normcase(os.path.normpath(os.path.join(root, rel)))


def uncommitted(root):
    """Code files that differ from the last commit, new and deleted ones included."""
    names = git(root, "diff", "--name-only", "--no-renames", "-z", "HEAD").split("\0")
    if root != os.path.realpath(os.path.expanduser("~")):  # a home folder kept in git has too much else in it
        known = ["-co"] if not git(root, "rev-parse", "--verify", "-q", "HEAD") else ["-o"]
        names += git(root, "ls-files", *known, "--exclude-standard", "-z").split("\0")
    return {n for n in names if n and is_code(n)}


def blobs(root, specs):
    """The contents of COMMIT:PATH for each spec, None where there is none."""
    out = subprocess.run(["git", "-C", root, "cat-file", "--batch"], input="".join(s + "\n" for s in specs).encode(),
                         stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=left()).stdout
    found, at = {}, 0
    for spec in specs:
        end = out.index(b"\n", at)
        head, at = out[at:end].split(), end + 1
        found[spec] = None
        if head[-1] != b"missing" and head[-1].isdigit():
            found[spec] = out[at:at + int(head[-1])]
            at += int(head[-1]) + 1
    return found


def record(root, is_repo, old):
    """What the project looks like now: in git the commit, the branches and the lines of the uncommitted files, otherwise
    the lines of all code files. None for a file, or for "files", means that it is too much to keep."""
    now = {"files": {}}
    if is_repo:
        now["head"] = git(root, "rev-parse", "--verify", "-q", "HEAD").strip()
        now["tips"] = (git(root, "for-each-ref", "--sort=-committerdate", "--count=30", "--format=%(objectname)", "refs/heads", "refs/remotes")
                       + git(root, "rev-list", "-n", "10", "HEAD")).split()
    names = uncommitted(root) if is_repo else files_below(root)
    if names is None:
        return {"files": None}
    before, room = (old or {}).get("files") or {}, RECORD
    for name in sorted(names):
        try:
            stat = os.stat(os.path.join(root, name))
        except OSError:
            continue
        key = [stat.st_mtime, stat.st_size]
        lines = before[name][1] if name in before and before[name][0] == key else None
        if lines is None and room > 0 and stat.st_size < 4000000:
            lines = sums(content(os.path.join(root, name)))
        room -= len(lines or [])
        if room < 0 and not is_repo:
            return {"files": None}
        now["files"][name] = [key, lines if room >= 0 else None]
    return now


def own_commits(root, since, windows):
    """{code file: (the newest commit with it, when it was first committed, the first commit with it)} over the commits
    that the session's own commands made, on any branch."""
    times = {}
    for row in git(root, "log", "-g", "-n", "300", "--date=unix", "--format=%H %gd %gs", "HEAD").splitlines():
        m = re.match(r"(\w+) \S*@\{(\d+)\} commit\b", row)
        if m:
            times.setdefault(m.group(1), int(m.group(2)))
    for row in git(root, "log", "--all", "--no-merges", "-n", "300", "--since=%d" % (since - 1), "--format=%H %ct").splitlines():
        times.setdefault(row.split()[0], int(row.split()[1]))  # made in a worktree that may be gone by now
    found = {}
    for commit, t in sorted(times.items(), key=lambda c: -c[1]):  # the newest first; equal times keep the order of the log
        if t >= int(since) and any(int(t0) <= t <= t1 for t0, t1, command in windows if re.search(r"\bcommit\b", command)):
            for name in git(root, "show", "--name-only", "--no-renames", "-z", "--format=", commit).split("\0"):
                name = name.strip("\n")
                if name and is_code(name):
                    found[name] = (found.get(name, (commit,))[0], t, commit)
    return found


def files_below(root):
    """Code files in a folder without git, None if there are too many."""
    found, seen = set(), 0
    if root in (os.path.realpath(os.path.expanduser("~")), os.path.abspath(os.sep)):
        return None
    for d, dirs, names in os.walk(root):
        dirs[:] = [x for x in dirs if not x.startswith(".") and x not in SKIP_DIRS | BUILD_DIRS and not os.path.exists(os.path.join(d, x, ".git"))]
        seen += len(names)
        if seen > 30000 or time.time() > deadline - BUDGET / 2:
            return None
        found.update(rel for rel in (os.path.relpath(os.path.join(d, name), root) for name in names) if is_code(rel))
    return found


def edit_size(name, given):
    if name == "Write":
        return len(str(given.get("content", "")).splitlines())
    if name == "NotebookEdit":
        return len(str(given.get("new_source", "")).splitlines())
    n = 0
    for e in given.get("edits") or [given]:
        a, b = (collections.Counter(str(e.get(k, "")).splitlines()) for k in ("old_string", "new_string"))
        n += sum((a - b).values()) + sum((b - a).values())
    return n


def writes(command):
    """Whether a shell command may change the project's code files by itself, git's own moves apart."""
    looks_only = not WRITES_CODE.search(command)
    plain = re.sub(r"\"(?:\\.|[^\"\\])*\"|'[^']*'", "Q", HEREDOC.sub("", command))  # without texts such as a commit message
    if WRITES.search(re.sub(r"\d?>\s*&?\d\b", "", plain)):
        return True
    return not all(HARMLESS.match(part.strip()) or looks_only and INLINE.match(part)
                   for part in re.split(r"&&|\|\||[;|\n]", plain) if part.strip(" ()"))


class Changes:
    """The code files this session changed since the last check: lines[path], and first[path], when it began to."""

    def __init__(self, done, cwd, scratch, since, records):
        self.lines, self.first, self.unsure, self.records = {}, {}, set(), {}
        here = os.path.realpath(cwd)
        throwaway = [os.path.realpath(p) for p in (scratch, tempfile.gettempdir(), "/tmp") if p]

        def ours(path):
            return (path + os.sep).startswith(here + os.sep) or not any((path + os.sep).startswith(t + os.sep) for t in throwaway)

        self.edits, windows, may_write, self.writers, folders = {}, [], {}, [], [here]
        for name, given, t0, t1, at in done:
            if name in ("Edit", "MultiEdit", "Write", "NotebookEdit"):
                real = os.path.realpath(os.path.join(at or cwd, str(given.get("file_path") or given.get("notebook_path") or "")))
                n, began = self.edits.get(full(real, ""), (0, t0))
                self.edits[full(real, "")] = (n + edit_size(name, given), began)
                folders.append(os.path.dirname(real))
            elif name in ("Bash", "PowerShell") or name.startswith("mcp__"):
                command = str(given["command"]) if "command" in given else json.dumps(given, ensure_ascii=False)
                windows.append((t0, t1, command))
                may_write[t0, t1, command] = bool(WRITING_TOOL.search(name.split("__")[-1])) if name.startswith("mcp__") else writes(command)
                folders.append(os.path.realpath(at or cwd))
                for target in CD.findall(command) + ABSOLUTE.findall(command)[:5]:
                    folders.append(os.path.realpath(os.path.join(at or cwd, os.path.expanduser(target.strip("\"'")))))
        # Some disks keep file times to two seconds only.
        self.writers = [(max(since, t0 - 2), t1 + 2, command) for t0, t1, command in windows if may_write[t0, t1, command]]
        self.moves = [(t0 - 2, t1 + 2) for t0, t1, command in windows if GIT_MOVES.search(command)]
        self.any = bool(self.edits or self.writers or any(re.search(r"\bcommit\b", command) for _, _, command in windows))
        if not self.any:
            return

        roots = collections.OrderedDict()
        for d in folders:
            if os.path.isdir(d) and ours(d):
                repo = repo_of(d)
                if repo or d == here or d != os.path.abspath(os.sep) and len(roots) < 8:
                    roots.setdefault(repo or d, bool(repo))
        plain, commits = [r for r, is_repo in roots.items() if not is_repo], {}
        for root, is_repo in list(roots.items())[:8]:
            old = records.get(root)
            if not is_repo and any(root != p and root.startswith(p + os.sep) for p in plain):
                continue  # a folder above it is looked at already
            now = self.records[root] = record(root, is_repo, old)
            if is_repo:
                shared = os.path.realpath(os.path.join(root, git(root, "rev-parse", "--git-common-dir").strip() or ".git"))
                if shared not in commits:
                    commits[shared] = own_commits(root, since, windows) if windows else {}
                # The same file in a worktree and in the main folder is one file.
                base = os.path.dirname(shared) if os.path.basename(shared) == ".git" else root
                self.repo(root, base, old, now, commits[shared], since)
            else:
                self.folder(root, old, now)
        if all(p.rsplit(".", 1)[-1].lower() in ("html", "htm") for p in self.lines):
            self.lines = {}  # pages alone are more often a report for the person than a program

    def folder(self, root, old, now):
        was, files = (old or {}).get("files"), now["files"] or {}
        names = set(files) | {rel for rel in (os.path.relpath(p, root) for p in self.edits if p.startswith(full(root, "") + os.sep)) if is_code(rel)}
        gone = [(name, lines) for name, (_, lines) in (was or {}).items() if lines and name not in files]
        for rel in names:
            path, lines = full(root, rel), (files.get(rel) or [0, None])[1]
            if was is not None and lines is not None:
                if rel not in was and any(lines == other for _, other in was.values()):
                    continue  # a copy
                n = self.at_most(path, difference(was[rel][1] if rel in was else self.moved_from(rel, lines, gone), lines))
            elif path in self.edits and os.path.exists(path):
                n = self.edits[path][0]
            else:
                continue  # no record to compare with
            self.judge(path, path, n)

    def repo(self, root, base, old, now, committed, since):
        was = (old or {}).get("files") or {}
        # Changes are measured from the last check, and from just before the session's first commit since: whatever
        # a pull, a merge or another branch brought in between is then in the second one, and the smaller number counts.
        recent = now["head"]
        if committed:
            first = min(committed.values(), key=lambda c: c[1])
            recent = git(root, "rev-parse", "--verify", "-q", first[2] + "^").strip()
        head = old["head"] if old else recent
        names = set(now["files"]) | set(committed)
        later = [n for n in names if n not in was]
        had = blobs(root, ["%s:%s" % (head, n) for n in later]) if head and later else {}
        if recent and names:
            had.update(blobs(root, ["%s:%s" % (recent, n) for n in names]))
        deleted = git(root, "diff", "--name-only", "--no-renames", "--diff-filter=D", "-z", head).split("\0")[:50] if head else []
        gone = [(n, sums(b)) for n, b in zip(deleted, blobs(root, ["%s:%s" % (head, n) for n in deleted]).values()) if b] if any(deleted) else []
        in_commits = blobs(root, ["%s:%s" % (c, n) for n, (c, _, _) in committed.items()]) if committed else {}

        def amount(rel, lines):
            before = was[rel][1] if rel in was else sums(had.get("%s:%s" % (head, rel)))
            if rel in was and before is None:
                return 0  # too long to keep a record of
            n = difference(before if before is not None else self.moved_from(rel, lines, gone), lines)
            then = had.get("%s:%s" % (recent, rel))
            return n if then is None else min(n, difference(sums(then), lines))

        for rel in names:
            path, name = full(root, rel), full(base, rel)
            lines = now["files"][rel][1] if rel in now["files"] else sums(content(path))
            n = self.at_most(path, amount(rel, lines), old is None) if lines is not None else 0
            if n and self.judge(path, name, n) or rel not in committed or old is None:
                continue
            # Committed by the session, but the file on disk no longer tells who wrote it: it is on another branch, or a
            # checkout or merge wrote it anew. It counts unless a branch had it like that before (a squash, a new message).
            if not self.writers and os.path.basename(rel) not in {os.path.basename(p) for p in self.edits}:
                continue  # the session only committed what the person had written
            mtime = self.mtime(path)
            if mtime < since or any(a <= mtime <= b for a, b in self.moves):
                blob = in_commits.get("%s:%s" % (committed[rel][0], rel))
                tips = (old or {}).get("tips") or []
                if blob is not None and blob not in blobs(root, ["%s:%s" % (t, rel) for t in tips]).values():
                    self.count(name, amount(rel, sums(blob)), committed[rel][1])
                    self.unsure.add(name)

    def at_most(self, path, n, always=False):
        """n, but no more than the session's own edits of the file if no command of the session touched it."""
        if path in self.edits and (always or not any(
                t0 <= self.mtime(path) <= t1 or os.path.basename(path) in os.path.normcase(command) for t0, t1, command in self.writers)):
            return min(n, self.edits[path][0])
        return n

    @staticmethod
    def moved_from(rel, lines, gone):
        """The lines of the deleted file that this new one mostly consists of, if it was moved."""
        new = collections.Counter(lines)
        for _, old in gone:
            if 2 * sum((new & collections.Counter(old)).values()) > max(len(old), len(lines)):
                return old
        return None

    @staticmethod
    def mtime(path):
        try:
            return os.path.getmtime(path)
        except OSError:
            return 0

    def count(self, name, n, t):
        if n:
            self.lines[name] = max(n, self.lines.get(name, 0))
            self.first[name] = min(t, self.first.get(name, t))

    def judge(self, path, name, n):
        """Counts the file, with n changed lines, if one of the session's tools or commands wrote it."""
        mtime, base, hit = self.mtime(path), os.path.basename(path), False
        if not mtime or not n:
            return False
        if path in self.edits:
            self.count(name, n, self.edits[path][1])
            hit = True
        for t0, t1, command in self.writers:
            named = base in os.path.normcase(command)
            if t0 <= mtime <= t1 and (named or t1 - t0 <= LONG + 4):
                self.count(name, n, t0)
                if not hit:
                    self.unsure.add(name)
                hit = True
        if hit:
            for t0, t1, command in self.writers:
                if base in os.path.normcase(command):
                    self.first[name] = min(t0, self.first[name])
        return hit

    def before(self, t):
        """The files that a review which began at t has seen. A shell command may have written more than it names."""
        names = {os.path.basename(p) for p in self.lines}
        vague = any(t0 < t and not any(n in os.path.normcase(command) for n in names) for t0, _, command in self.writers)
        return {p for p in self.lines if self.first[p] <= t or vague and p in self.unsure}


def enough(files):
    return len(files) >= MIN_FILES and sum(files.values()) >= MIN_LINES


def stop(event):
    path, log = state_path(event), event.get("transcript_path")
    if not path or not log or event.get("agent_id") or event.get("permission_mode") == "plan":
        return
    try:
        with open(path, encoding="utf-8") as f:
            state = json.load(f)
    except (OSError, ValueError):
        return start(event) if not os.path.exists(path) else os.remove(path)
    if state.get("slow", 0) > 1:
        return
    if state.get("offset", 0) > size(log):  # not the log we knew
        os.remove(path)
        return start(event)
    since, turn = state["since"], event.get("prompt_id")
    entries, offset = read(log, state["offset"])
    final = (event.get("last_assistant_message") or "").strip()[:60]
    for _ in range(12):  # Claude Code writes the log a moment later than it runs this
        if not final or any(final in text_of((e.get("message") or {}).get("content")) for e in entries[-8:] if e.get("type") == "assistant"):
            break
        time.sleep(0.05)
        entries, offset = read(log, state["offset"])
    messages = [m for m in map(said, entries) if m]
    done = calls(entries, since)
    for f in glob.glob(os.path.join(glob.escape(os.path.splitext(log)[0]), "subagents", "**", "agent-*.jsonl"), recursive=True):
        if os.path.getmtime(f) >= since:
            theirs, _ = read(f)
            if BRIEF not in json.dumps(theirs[:1]):
                done += [c for c in calls(theirs, since) if c[0] not in ("Agent", "Task", "Skill")]
    cwd = event.get("cwd") or os.getcwd()
    try:
        with open(path + ".lines", encoding="utf-8") as f:
            records = json.load(f)
    except (OSError, ValueError):
        records = {}
    try:
        changes = Changes(done, cwd, event.get("scratchpad_dir"), since, records)
    except subprocess.TimeoutExpired:
        return save(path, dict(state, slow=state.get("slow", 0) + 1))  # after two in a row, stop trying: a huge project
    files = changes.lines
    asked = any(re.search(r"<command-name>/?\S*(polish|review)\b", m) for m in messages)
    review = review_time(done, min(changes.first.values()) if changes.first else time.time())

    # What the last review saw; fixes to that are fine, several other files changed beside it are new work.
    covered = set(state.get("covered") or [])
    if review and state.get("review") != review:
        covered |= changes.before(review)
    if any(t.get("type") in ("subagent", "workflow") for t in event.get("background_tasks") or []):
        if review:
            save(path, dict(state, covered=sorted(covered), review=review))
        return  # not finished: something still runs and will wake the session

    said_no = no_review(messages)
    no = said_no or state.get("no")
    off = said_no == "always" or bool(state.get("off")) and not (review or asked)
    carried = {} if review or asked else dict(state.get("carried") or {})
    if review or asked:
        files = {p: n for p, n in files.items() if p not in covered} if covered else {}
    together = dict(carried, **files)
    remind = (bool(files) and enough(together) and not no and not off
              and not (state.get("reminded") == turn if turn else event.get("stop_hook_active"))
              and not standing_no(cwd, log))
    if remind or no or off:
        carried = {}
    elif sum(files.values()) >= CARRY_LINES:
        carried = together
    # Entries that are still missing have a later time than the last one here, so the next check finds them.
    save(path, {"offset": offset, "since": max([since] + [when(e) for e in entries] + [c[3] for c in done]) if changes.any else since, "off": off, "carried": carried,
                "no": bool(no and not changes.lines),  # a no given before the work starts holds until it is done
                "reminded": turn if remind else state.get("reminded")})
    if changes.any:
        save(path + ".lines", dict(records, **changes.records))
    # Saved first, so that an unwritable folder can never cause a second reminder.
    if not remind:
        return
    names = sorted(together, key=lambda p: -together[p])
    here = full(os.path.realpath(cwd), "")
    shown = [os.path.relpath(p, here) if p.startswith(here + os.sep) else p for p in names[:5]]
    more = ", and %d more" % (len(names) - 5) if len(names) > 5 else ""
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "Stop", "additionalContext": (
        "horizon: %d code files changed (%s%s) and no other agent has reviewed them. Load the `polish` skill now and follow it; "
        "committed work counts too. Skip it only if the person said not to review this, if the change is purely mechanical "
        "(formatting, generated code), or if the work is not finished and you are waiting for the person: then end your turn with "
        "one short line that says no other agent has checked it. Do not repeat your report. This reminder comes once."
        % (len(names), ", ".join(shown), more))}}))


if __name__ == "__main__":
    try:
        {"start": start, "stop": stop}[sys.argv[1]](json.loads(sys.stdin.buffer.read().decode("utf-8", "replace")))
    except Exception:
        pass
