#!/usr/bin/env python3
"""Cases for hooks/review_check.py, without a model: each one writes a session log in Claude Code's format, changes
real files in a throwaway project, and runs the hook the way Claude Code does.

Usage: python3 eval/hook/cases.py [NAME ...]
"""
import concurrent.futures, datetime, inspect, json, os, shutil, subprocess, sys, tempfile, time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HOOK = os.path.join(ROOT, "hooks", "review-check.sh")
BRIEF = "Work: app\nGoal: x\n\nReview the work against its goal as a demanding expert."


class Session:
    """A pretend session. Its clock starts an hour ago, so that steps can be minutes apart."""

    def __init__(self, git=True, place=None):
        self.top = os.path.realpath(tempfile.mkdtemp(dir=place))
        self.dir, self.home = os.path.join(self.top, "project"), os.path.join(self.top, "home")
        self.log, self.data = os.path.join(self.top, "log", "s1.jsonl"), os.path.join(self.top, "data")
        for d in (self.dir, self.home, os.path.dirname(self.log)):
            os.makedirs(d)
        self.now, self.n, self.turn, self.running, self.sid, self.cwd = time.time() - 3600, 0, 0, [], "s1", self.dir
        self.ms = []
        for i in range(8):
            self.put(f"src/m{i}.py", 40)
        if git:
            self.git("init", "-q")
            self.git("add", "-A")
            self.git("commit", "-qm", "before")
        self.now += 60

    def start(self, source="startup"):
        self.hook("start", {"hook_event_name": "SessionStart", "source": source})
        return self

    # the world
    def git(self, *args):
        d = f"@{int(self.now)} +0000"
        env = dict(os.environ, GIT_AUTHOR_DATE=d, GIT_COMMITTER_DATE=d, HOME=self.home, GIT_CONFIG_NOSYSTEM="1")
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false"] + list(args),
                       cwd=self.dir, env=env, check=True, capture_output=True)

    def put(self, name, lines, tag="x"):
        path = os.path.join(self.dir, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            f.write("".join(f"{tag}{i} = {i}\n" for i in range(lines)))
        os.utime(path, (self.now, self.now))
        return path

    # the log
    def add(self, kind, content, file=None, **more):
        file = file or self.log
        self.now += 1
        stamp = datetime.datetime.fromtimestamp(self.now, datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"
        os.makedirs(os.path.dirname(file), exist_ok=True)
        entry = dict({"type": kind, "timestamp": stamp, "cwd": self.cwd, "isSidechain": file != self.log}, **more)
        if content is not None:
            entry["message"] = {"role": kind, "content": content}
        with open(file, "a") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")

    def say(self, text):
        self.turn += 1
        self.now += 120
        self.add("user", text)

    def tool(self, name, given, do=lambda: None, error=False, file=None):
        self.n += 1
        ident = f"t{self.n}"
        self.add("assistant", [{"type": "tool_use", "id": ident, "name": name, "input": given}], file)
        self.now += 5
        do()
        self.now += 5
        self.add("user", [{"type": "tool_result", "tool_use_id": ident, "content": "ok", "is_error": error}], file)
        self.now += 10

    def edit(self, *names, lines=20, tag="e", file=None):
        for name in names:
            self.n += 1
            new = "".join(f"{tag}{self.n}_{i} = {i}\n" for i in range(lines))
            self.tool("Edit", {"file_path": os.path.join(self.dir, name), "old_string": "", "new_string": new},
                      lambda: self.insert(name, new), file=file)

    def insert(self, name, text, drop=0):
        """Puts text at the start of a file, in place of its first lines if `drop` says so."""
        path = os.path.join(self.dir, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        old = open(path).readlines() if os.path.exists(path) else []
        with open(path, "w") as f:
            f.write(text + "".join(old[drop:]))
        os.utime(path, (self.now, self.now))

    def one_line(self, *names, by="shell"):
        """Changes one line in each of these files."""
        def do(name):
            self.n += 1
            self.insert(name, f"changed{self.n} = 1\n", drop=1)
        if by == "shell":
            self.bash("sed -i 1d...", lambda: [do(n) for n in names])
        for n in names if by == "edit" else ():
            self.tool("Edit", {"file_path": os.path.join(self.dir, n), "old_string": "a\n", "new_string": "b\n"}, lambda: do(n))

    def bash(self, command, do=lambda: None, **more):
        self.tool("Bash", {"command": command}, do, **more)

    def commit(self, message="work"):
        self.bash(f"git add -A && git commit -m '{message}'", lambda: (self.git("add", "-A"), self.git("commit", "-qm", message)))

    def review(self, finish=True):
        self.tool("Skill", {"skill": "horizon:polish"})
        self.tool("Agent", {"subagent_type": "horizon:reviewer", "description": "Review", "prompt": BRIEF})
        self.running = [{"id": "a1", "type": "subagent", "status": "running", "agent_type": "horizon:reviewer"}]
        if finish:
            self.finish_review()

    def finish_review(self):
        self.running = []
        self.turn += 1
        self.now += 60
        self.add("user", "<task-notification>done</task-notification>", origin={"kind": "task-notification"})

    # the hook
    def hook(self, what, event):
        event = dict({"session_id": self.sid, "transcript_path": self.log, "cwd": self.cwd, "permission_mode": "acceptEdits",
                      "prompt_id": f"p{self.turn}"}, **event)
        env = dict(os.environ, CLAUDE_PLUGIN_DATA=self.data, HOME=self.home, TMPDIR=os.path.join(self.top, "tmp"))
        env.pop("CLAUDE_CONFIG_DIR", None)
        os.makedirs(env["TMPDIR"], exist_ok=True)
        t = time.time()
        r = subprocess.run(["sh", HOOK, what], input=json.dumps(event).encode(), env=env, capture_output=True, timeout=30)
        self.ms.append((time.time() - t) * 1000)
        assert r.returncode == 0 and not r.stderr, (r.returncode, r.stderr)
        state = os.path.join(self.data, "review-check", self.sid + ".json")
        if os.path.isfile(state):  # put the time that the hook noted on the pretended clock
            kept = json.load(open(state))
            if kept["since"] > self.now:
                json.dump(dict(kept, since=self.now), open(state, "w"))
        return r.stdout.decode()

    def stop(self, again=False, **more):
        """True if the session is held back. `again`: it is already going on because a stop hook said so."""
        state = os.path.join(self.data, "review-check", self.sid + ".json")
        before = open(state).read() if os.path.isfile(state) else None
        out = self.hook("stop", dict({"hook_event_name": "Stop", "stop_hook_active": again, "background_tasks": self.running}, **more))
        self.now += 5
        if before and before.startswith('{"') and not self.running and not more and os.path.exists(self.log) and os.path.getsize(self.log) > json.loads(before)["offset"]:
            assert open(state).read() != before, "the check ended early: an error inside it stays hidden on purpose"
        if out:
            text = json.loads(out)["hookSpecificOutput"]["additionalContext"]
            assert "polish" in text and len(text) < 1000, text
        return bool(out)


A, B, C, D, E, F = (f"src/m{i}.py" for i in range(6))
CASES = {}


def case(f):
    CASES[f.__name__] = f
    return f


def turn(s, text="refactor it", do=lambda s: s.edit(A, B, C)):
    s.say(text)
    do(s)
    return s.stop()


# ---- must remind ----
@case
def edits_in_three_files():
    assert turn(Session().start())

@case
def committed_before_finishing():
    assert turn(Session().start(), do=lambda s: (s.edit(A, B, C), s.commit()))

@case
def several_commits():
    assert turn(Session().start(), do=lambda s: [(s.edit(n), s.commit(n)) for n in (A, B, C)])

@case
def written_by_shell_commands():
    s = Session().start()
    assert turn(s, do=lambda s: s.bash("python3 - <<'X'\nrewrite everything\nX", lambda: [s.put(n, 90, "z") for n in (A, B, C)]))

@case
def shell_commands_then_commit():
    s = Session().start()
    assert turn(s, do=lambda s: (s.bash("sed -i s/x/y/ src/*.py", lambda: [s.put(n, 90, "z") for n in (A, B, C)]), s.commit()))

@case
def screen_change():
    assert turn(Session().start(), do=lambda s: s.bash("cat > web/a.html ...", lambda: [s.put(n, 30) for n in ("web/a.html", "web/a.css", "web/App.tsx")]))

@case
def new_program_without_git():
    s = Session(git=False).start()
    def write(s):
        for n in ("app/a.py", "app/b.py", "app/c.py"):
            s.tool("Write", {"file_path": os.path.join(s.dir, n), "content": "x = 1\n" * 30}, lambda: s.put(n, 30))
    assert turn(s, do=write)

@case
def shell_commands_without_git():
    s = Session(git=False).start()
    assert turn(s, do=lambda s: s.bash("python3 gen.py", lambda: [s.put(n, 50, "z") for n in (A, B, C)]))

@case
def new_repository_without_commits():
    s = Session(git=False)
    s.git("init", "-q")
    assert turn(s.start())

@case
def old_review_does_not_count():
    s = Session().start()
    s.say("build it")
    s.edit(A, B, C)
    s.review(finish=False)
    assert not s.stop()
    s.finish_review()
    s.edit(A, B, C, tag="f")
    assert not s.stop()
    assert turn(s, "now refactor the rest", lambda s: (s.edit(D, E, F), s.commit()))

@case
def old_review_does_not_count_for_the_same_files():
    s = Session().start()
    s.say("build it")
    s.edit(A, B, C)
    s.review()
    assert not s.stop()
    assert turn(s, "now refactor it", lambda s: s.edit(A, B, C, tag="r"))

@case
def new_work_after_a_review_in_one_turn():
    s = Session().start()
    s.say("build it, then refactor the rest")
    s.edit(A, B)
    s.review(finish=False)
    assert not s.stop()
    s.finish_review()
    s.edit(A, tag="f")
    s.edit(D, E, F)
    assert s.stop()

@case
def no_review_was_for_earlier_work():
    s = Session().start()
    assert not turn(s, "만들어줘. 아직은 검토 필요 없어")
    assert turn(s, "이제 전체를 리팩토링해줘", lambda s: s.edit(D, E, F))

@case
def compaction_in_between():
    s = Session().start()
    s.say("refactor it")
    s.edit(A, B)
    s.add("user", "This session is being continued. Remaining: test, commit, report. no review", isCompactSummary=True)
    s.start("compact")
    s.edit(C)
    s.commit()
    assert s.stop()

@case
def interrupted_then_continued():
    s = Session().start()
    s.say("refactor it")
    s.edit(A, B)
    s.add("user", [{"type": "text", "text": "[Request interrupted by user]"}])
    assert turn(s, "go on", lambda s: s.edit(C))

@case
def work_by_a_subagent():
    s = Session().start()
    sub = os.path.join(os.path.splitext(s.log)[0], "subagents", "agent-1.jsonl")
    s.say("let Sonnet do the work")
    s.tool("Agent", {"subagent_type": "general-purpose", "description": "Write the code", "prompt": "Task: write"})
    s.add("user", "Task: write", sub)
    s.edit(A, B, C, file=sub)
    assert s.stop()

@case
def background_worker_then_finish():
    s = Session().start()
    s.say("do it")
    s.edit(A, B, C)
    s.running = [{"id": "w", "type": "subagent", "status": "running"}]
    assert not s.stop()
    s.running = []
    assert turn(s, "how is it going?", lambda s: None)

@case
def reading_review_before_the_work():
    s = Session().start()
    s.say("refactor it")
    s.tool("Agent", {"subagent_type": "Explore", "description": "Review code structure", "prompt": "look"})
    s.edit(A, B, C)
    assert s.stop()

@case
def review_that_failed_to_start():
    s = Session().start()
    s.say("refactor it")
    s.edit(A, B, C)
    s.tool("Agent", {"subagent_type": "horizon:reviewer", "description": "Review", "prompt": BRIEF}, error=True)
    assert s.stop()

@case
def server_in_the_background():
    s = Session().start()
    s.running = [{"id": "b", "type": "shell", "status": "running", "command": "npm run dev"}]
    assert turn(s)

@case
def words_that_are_not_a_no():
    for text in ("왜 검토 안 해?", "검토 없이 커밋하지 마", "don't forget the review", "add a review page", "can we skip the review?",
                 "검토하고 나서 커밋해", "리뷰 화면을 고쳐줘",
                 "Show 'No reviews yet' when the list is empty", "products without reviews should go last", "검토는 됐어?",
                 "리뷰 없이도 별점만 남길 수 있게 해줘", "리뷰 필요 없는 상품은 버튼 숨겨", "검토 없이 배포하면 큰일나니까 꼭 해",
                 "never merge without review", "리뷰 기능은 나중에 만들고 로그인부터", "skip reviews with no text", "I don't have a review table yet, add one", "change the title to 'Skip review'"):
        assert turn(Session().start(), text), text

@case
def work_in_another_folder():
    place = tempfile.mkdtemp(dir=os.path.expanduser("~"))  # not in the temporary folder: what lies there is scratch
    try:
        s = Session(place=place)
        s.cwd = s.home
        s.start()
        for i, command in enumerate((f"cd {s.dir} && python3 x.py", f"python3 {s.dir}/src/gen.py")):
            s.say("fix the other project")
            s.bash(command, lambda: [s.put(n, 90, f"z{i}") for n in (A, B, C)])
            assert s.stop(), command
        for committed in (False, True):  # a folder that the check has never seen before
            s = Session(place=s.top)
            s.cwd = s.home
            if not committed:
                [s.put(n, 200, "mine") for n in (A, B, C)]
                s.now += 60
            s.start()
            s.say("fix the other project")
            if committed:
                s.bash(f"cd {s.dir} && sed ...", lambda: [s.put(n, 90, "z") for n in (A, B, C)])
                s.bash(f"cd {s.dir} && git commit -qam w", lambda: s.git("commit", "-qam", "w"))
            else:
                s.one_line(A, B, C, by="edit")
            assert s.stop() == committed
    finally:
        shutil.rmtree(place)


def new_branch(s, back):
    """Three files on a new branch, committed, and back to the first branch."""
    s.say("make a branch for it")
    s.bash("git checkout -qb feat", lambda: s.git("checkout", "-qb", "feat"))
    for n in ("src/n0.py", "src/n1.py"):
        s.tool("Write", {"file_path": os.path.join(s.dir, n), "content": "x = 1\n" * 30}, lambda: s.put(n, 30))
    s.bash("python3 rewrite.py", lambda: [s.put(n, 90, "z") for n in (A, B)])
    s.commit()
    s.now += 60
    def do():
        s.git(*back[0])
        for c in back[1:]:
            s.git(*c)
        for n in (A, B):
            os.utime(os.path.join(s.dir, n), (s.now, s.now))
    s.bash(" && ".join("git " + " ".join(c) for c in back), do)

@case
def committed_on_a_branch():
    s = Session().start()
    new_branch(s, [["checkout", "-q", "-"]])
    assert s.stop()

@case
def branch_merged():
    s = Session().start()
    new_branch(s, [["checkout", "-q", "-"], ["merge", "-q", "feat"], ["branch", "-d", "feat"]])
    assert s.stop()

@case
def worktree_removed():
    s = Session().start()
    there = os.path.join(s.dir, ".claude", "worktrees", "w")
    s.say("do it in a worktree")
    s.bash("git worktree add", lambda: s.git("worktree", "add", "-q", "-b", "w", there))
    for n in (A, B, C):
        s.tool("Edit", {"file_path": os.path.join(there, n), "old_string": "x0 = 0\n", "new_string": "y = 1\n" * 20},
               lambda: s.put(os.path.join(there, n), 60, "e"))
    s.bash(f"cd {there} && git commit -qam w", lambda: s.git("-C", there, "commit", "-qam", "w"))
    s.bash("git merge w && git worktree remove", lambda: (s.git("merge", "-q", "w"), s.git("worktree", "remove", "--force", there),
           [os.utime(os.path.join(s.dir, n), (s.now, s.now)) for n in (A, B, C)]))
    assert s.stop()

@case
def files_in_a_worktree_count_once():
    s = Session().start()
    there = os.path.join(s.dir, ".claude", "worktrees", "w")
    s.say("do it in a worktree")
    s.bash("git worktree add", lambda: s.git("worktree", "add", "-q", "-b", "w", there))
    s.bash(f"cd {there} && python3 x.py", lambda: [s.put(os.path.join(there, n), 90, "e") for n in (A, B)])
    s.bash(f"cd {there} && git commit -qam w", lambda: s.git("-C", there, "commit", "-qam", "w"))
    s.bash("git merge w", lambda: (s.git("merge", "-q", "w"), [os.utime(os.path.join(s.dir, n), (s.now, s.now)) for n in (A, B)]))
    assert not s.stop()

@case
def checkout_and_rewrite_in_one_command():
    s = Session().start()
    assert turn(s, do=lambda s: s.bash("git checkout master && python3 rewrite_all.py", lambda: [s.put(n, 90, "z") for n in (A, B, C)]))

@case
def new_work_after_a_foreground_review():
    s = Session().start()
    s.say("fix it, then do the other part")
    s.edit(A, B)
    s.review()
    s.edit(C, D, E, F)
    s.commit()
    assert s.stop()

@case
def other_work_asked_for_while_the_review_runs():
    s = Session().start()
    s.say("build it")
    s.edit(A, B, C)
    s.review(finish=False)
    assert not s.stop()
    s.say("meanwhile do the other part")
    s.edit(D, E, F)
    assert not s.stop()
    s.finish_review()
    assert s.stop()

@case
def other_work_while_it_runs_and_another_question():
    s = Session().start()
    s.say("build it")
    s.edit(A, B, C)
    s.review(finish=False)
    assert not s.stop()
    for text, do in (("do the other part", lambda: s.bash("python3 gen.py", lambda: [s.put(n, 90, "z") for n in (D, E, F)])), ("and?", lambda: None)):
        s.say(text)
        do()
        assert not s.stop()
    s.finish_review()
    assert s.stop()

@case
def other_shell_work_while_it_runs():
    s = Session().start()
    s.say("build it")
    s.bash("python3 rewrite.py", lambda: [s.put(n, 90, "z") for n in (A, B, C)])
    s.review(finish=False)
    assert not s.stop()
    s.say("do the other part")
    s.bash("python3 gen.py", lambda: [s.put(n, 90, "z") for n in (D, E, F)])
    assert not s.stop()
    s.finish_review()
    assert s.stop()

@case
def patch_applied():
    s = Session().start()
    assert turn(s, do=lambda s: s.bash("git apply x.diff", lambda: [s.put(n, 90, "z") for n in (A, B, C)]))

@case
def two_submodules():
    s = Session()
    for m in ("a", "b"):
        here, s.dir = s.dir, os.path.join(s.top, "sub" + m)
        for n in (A, B):
            s.put(n, 40)
        s.git("init", "-q"), s.git("add", "-A"), s.git("commit", "-qm", "sub")
        sub, s.dir = s.dir, here
        s.git("-c", "protocol.file.allow=always", "submodule", "add", "-q", sub, m)
    s.git("commit", "-qm", "subs")
    s.now += 60
    assert turn(s.start(), do=lambda s: s.edit(*(f"{m}/{n}" for m in "ab" for n in (A, B)), lines=50))

@case
def spread_over_several_requests():
    s = Session().start()
    assert not turn(s, "first part", lambda s: (s.edit(A, B, lines=40), s.commit()))
    assert turn(s, "second part", lambda s: (s.edit(C, D, lines=40), s.commit()))

@case
def review_list_screen_is_no_review():
    s = Session().start()
    s.say("add the screen")
    s.edit(A, B, C)
    s.tool("Agent", {"subagent_type": "general-purpose", "description": "Build review list screen", "prompt": "x"})
    assert s.stop()

@case
def reviews_wanted_again():
    s = Session().start()
    assert not turn(s, "앞으로 검토는 하지 마")
    s.say("이제부터 다시 검토해줘")
    s.review()
    assert not s.stop()
    assert turn(s, "next", lambda s: s.edit(D, E, F))


# ---- must stay silent ----
@case
def spread_out_but_reviewed():
    s = Session().start()
    assert not turn(s, "first part", lambda s: s.edit(A, B, lines=40))
    assert not turn(s, "review it", lambda s: s.review())
    assert not turn(s, "second part", lambda s: s.edit(C, D, lines=40))

@case
def person_said_no_before_the_work_began():
    s = Session().start()
    assert not turn(s, "Build the login, no review please", lambda s: None)
    assert not turn(s, "use sqlite")
    assert turn(s, "now the next thing", lambda s: s.edit(D, E, F))

@case
def saved_by_the_person_during_a_command():
    for command, seconds in (("npm test", 20), ("python3 -m pytest -q 2>&1 | tail -5", 20), ("python3 train.py", 300)):
        s = Session().start()
        s.say("run it")
        def do():
            s.now += seconds / 2
            [s.put(n, 200, "mine") for n in (A, B, C, D)]
            s.now += seconds / 2
        s.bash(command, do)
        assert not s.stop(), command

@case
def person_edits_and_asks_to_commit():
    s = Session().start()
    assert not turn(s, "hi", lambda s: None)
    s.now += 300
    for n in (A, B, C, D):
        s.put(n, 200, "mine")
    s.now += 60
    assert not turn(s, "commit this", lambda s: (s.bash("python3 stamp.py", lambda: s.put(E, 41)), s.commit()))

@case
def reports_for_the_person():
    s = Session().start()
    assert not turn(s, "make the reports", lambda s: s.bash("python3 r.py", lambda: [s.put(n, 200) for n in ("a.html", "b.html", "c.html")]))

@case
def build_without_git():
    s = Session(git=False).start()
    names = ["build/a.js", "build/b.js", "out/c.js", "target/d.js", ".venv/bin/x.ps1", ".venv/bin/y.fish"]
    assert not turn(s, "fix and build", lambda s: (s.edit(A, lines=40), s.bash("./make.sh", lambda: [s.put(n, 300) for n in names])))

@case
def virtual_environment_in_git():
    s = Session().start()
    names = [".venv/bin/activate.fish", ".venv/bin/Activate.ps1", ".venv/lib/a.py"]
    assert not turn(s, "set it up", lambda s: (s.edit(A, lines=40), s.bash("python3 -m venv .venv", lambda: [s.put(n, 300) for n in names])))

@case
def one_line_each_with_write():
    def do(s):
        for n in (A, B, C):
            text = open(os.path.join(s.dir, n)).read() + "y = 1\n"
            s.tool("Write", {"file_path": os.path.join(s.dir, n), "content": text}, lambda: s.put(n, 41))
    assert not turn(Session().start(), "add a line", do)

@case
def tests_of_other_languages():
    for names in (("AppTests/ModelTests.swift", "AppTests/StoreTests.swift"), ("App.Tests/ModelTests.cs", "src/FooTest.kt"), ("src/BarSpec.scala", "x/FooTests.java")):
        assert not turn(Session().start(), "fix it", lambda s: (s.edit(A, lines=40), s.edit(*names, lines=40))), names

@case
def slash_command_review():
    s = Session().start()
    s.say("<command-name>/code-review</command-name>\n<command-args>--fix</command-args>")
    s.edit(A, B, C)
    assert not s.stop()

@case
def reviewed_by_codex_or_by_another_name():
    for tool in (("Bash", {"command": "codex exec review"}), ("Agent", {"subagent_type": "general-purpose", "description": "리팩토링 결과 점검", "prompt": "x"})):
        s = Session().start()
        s.say("refactor it")
        s.edit(A, B, C)
        s.tool(*tool)
        assert not s.stop(), tool

@case
def harmless_commands():
    for command in ("cd src && ls -la | head -5; git log --oneline > /dev/null 2>&1", "swift build 2>&1 | tail -3", "sed -n 1,5p a.py", "FOO=1 npm run build",
                    "find . -name '*.py' | xargs wc -l", "make test", "python3 -c 'import app; print(app.total())'",
                    "git commit -m 'feat: a > b; rewrite'", "python3 - <<'X'\nimport app\nprint(app.total())\nX"):
        s = Session().start()
        s.say("look")
        s.bash(command, lambda: [s.put(n, 200, "mine") for n in (A, B, C)])
        assert not s.stop(), command

def reviewed_work(s, commit=True):
    s.say("build it")
    s.edit(A, B, C, lines=100)
    if commit:
        s.commit()
    s.review()
    assert not s.stop()
    s.now += 60
    return s

@case
def one_line_each_in_uncommitted_work():
    for by in ("shell", "edit"):
        s = reviewed_work(Session().start(), commit=False)
        assert not turn(s, "rename it", lambda s: s.one_line(A, B, C, by=by)), by
        s = Session().start()
        assert turn(s, do=lambda s: s.edit(A, B, C, lines=100))
        assert not s.stop(again=True)
        assert not turn(s, "rename it", lambda s: s.one_line(A, B, C, by=by)), by
        s = Session()
        for n in (A, B, C):
            s.put(n, 200, "mine")
        s.now += 60
        assert not turn(s.start(), "rename it", lambda s: s.one_line(A, B, C, by=by)), by
        s = Session(git=False).start()
        assert not turn(s, "rename it", lambda s: s.one_line(A, B, C, by=by)), by

@case
def edits_and_a_command_at_once():
    s = reviewed_work(Session().start(), commit=False)
    assert not turn(s, "rename it", lambda s: (s.one_line(A, B, C, by="edit"), setattr(s, "now", s.now - 12), s.bash("node -e 1")))

@case
def old_commits_written_anew():
    def amend(s):
        s.bash("git commit --amend -m better", lambda: s.git("commit", "-q", "--amend", "-m", "better"))
    def typo(s):
        s.one_line(A)
        s.bash("git commit -a --amend --no-edit", lambda: s.git("commit", "-qa", "--amend", "--no-edit"))
    def soft(s):
        s.bash("git reset --soft HEAD~1 && git commit -m one", lambda: (s.git("reset", "-q", "--soft", "HEAD~1"), s.git("commit", "-qm", "one")))
    def rebase(s):
        main = subprocess.run(["git", "branch", "--show-current"], cwd=s.dir, capture_output=True, text=True).stdout.strip()
        s.git("checkout", "-q", "-b", "upstream", "HEAD~1")
        s.put("other.py", 50)
        s.git("add", "-A")
        s.git("commit", "-qm", "theirs")
        s.git("checkout", "-q", main)
        s.now += 60
        s.one_line(D)
        s.bash("git commit -qam typo && git pull -q --rebase && git push", lambda: (s.git("commit", "-qam", "typo"), s.git("rebase", "-q", "upstream"),
               [os.utime(os.path.join(s.dir, n), (s.now, s.now)) for n in (A, B, C, D)]))
    for how in (amend, typo, soft, rebase):
        assert not turn(reviewed_work(Session().start()), "tidy up", how), how.__name__
        s = Session()  # the person's own commit, made before the session
        for n in (A, B, C):
            s.put(n, 200, "mine")
        s.git("commit", "-qam", "mine")
        s.now += 60
        assert not turn(s.start(), "tidy up", how), how.__name__

def others(s, *names):
    """A branch with 60 new lines in each of these files, made by someone else."""
    s.git("checkout", "-qb", "up")
    for n in names:
        s.insert(n, "".join(f"theirs{i} = {i}\n" for i in range(60)))
    s.git("commit", "-qam", "theirs")
    s.git("checkout", "-q", "-")
    s.now += 60

@case
def one_line_each_after_a_pull_or_another_branch():
    def moved(s, *command):
        s.git(*command)
        for n in (A, B, C):
            os.utime(os.path.join(s.dir, n), (s.now, s.now))
    for by in ("edit", "shell"):
        for command in (["merge", "-q", "up"], ["checkout", "-q", "up"]):
            for commit in (by == "shell",):  # all combinations pass too, but take long
                for who in ("session", "session, a turn before", "person"):
                    s = Session()
                    others(s, A, B, C)
                    s.start()
                    s.say("get the newest")
                    if who == "person":
                        moved(s, *command)
                        s.now += 60
                    else:
                        s.bash("git " + " ".join(command), lambda: moved(s, *command))
                        if who != "session":
                            assert not s.stop()
                            s.say("go on")
                    s.now += 60
                    s.one_line(A, B, C, by=by)
                    if commit:
                        s.commit()
                    assert not s.stop(), (by, command, commit, who)

@case
def one_line_each_beside_the_persons_edits():
    for git in (True, False):
        s = Session(git=git).start()
        assert not turn(s, "hi", lambda s: None)
        for n in (A, B, C):
            s.insert(n, "mine = 1\n" * 30)
        s.now += 60
        assert not turn(s, "rename it", lambda s: s.one_line(A, B, C, by="edit")), git

@case
def persons_work_committed_and_written_anew():
    message = "git commit -qam \"$(cat <<'EOF'\nfeat: x; y > z\n\nCo-Authored-By: Claude <noreply@anthropic.com>\nEOF\n)\""
    def touch(s):
        for n in (A, B, C):
            os.utime(os.path.join(s.dir, n), (s.now, s.now))
    def branch(s):
        s.bash("git checkout -b feat && " + message, lambda: (s.git("checkout", "-qb", "feat"), s.git("commit", "-qam", "x")))
        s.bash("git push -u origin feat && gh pr create --fill && git checkout -", lambda: (s.git("checkout", "-q", "-"), touch(s)))
    def pull(s):
        s.bash(message, lambda: s.git("commit", "-qam", "x"))
        s.bash("git pull --rebase && git push", lambda: (s.git("rebase", "-q", "up"), touch(s)))
    def stash(s):
        s.bash("git stash && git pull && git stash pop", lambda: (s.git("stash"), s.git("merge", "-q", "up"), s.git("stash", "pop"), touch(s)))
        s.bash(message, lambda: s.git("commit", "-qam", "x"))
    for how in (branch, pull, stash):
        s = Session()
        others(s, D)
        assert not turn(s.start(), "hi", lambda s: None)
        for n in (A, B, C):
            s.insert(n, "mine = 1\n" * 30)
        s.now += 60
        assert not turn(s, "send it", how), how.__name__

@case
def undone_by_checkout_and_commit():
    s = Session().start()
    s.say("refactor it")
    s.edit(A, B, C)
    s.commit()
    s.stop()
    assert not turn(s, "undo that", lambda s: s.bash("git checkout HEAD~1 -- . && git commit -m undo", lambda: (
        s.git("checkout", "HEAD~1", "--", "."), s.git("commit", "-qm", "undo"), [os.utime(os.path.join(s.dir, n), (s.now, s.now)) for n in (A, B, C)])))

@case
def plain_copy_without_git():
    s = Session(git=False).start()
    assert not turn(s, "keep a copy", lambda s: s.bash("cp -r src old", lambda: [s.put(n.replace("src", "old"), 40) for n in (A, B, C, D)]))

@case
def squash_of_a_finished_branch():
    s = Session()
    s.git("checkout", "-qb", "feat")
    for n in (A, B, C):
        s.put(n, 200, "mine")
    s.git("commit", "-qam", "mine")
    s.git("checkout", "-q", "-")
    s.now += 60
    assert not turn(s.start(), "squash it in", lambda s: s.bash("python3 stamp.py", lambda: s.put(E, 41)) or s.bash("git merge --squash feat && git commit -m feat", lambda: (
        s.git("merge", "-q", "--squash", "feat"), s.git("commit", "-qm", "feat"), [os.utime(os.path.join(s.dir, n), (s.now, s.now)) for n in (A, B, C)])))

@case
def files_only_moved():
    for git in (True, False):
        s = Session(git=git).start()
        def do():
            os.makedirs(os.path.join(s.dir, "lib"))
            for n in (A, B, C, D):
                os.rename(os.path.join(s.dir, n), os.path.join(s.dir, n.replace("src", "lib")))
                s.insert(n.replace("src", "lib"), "import new\n", drop=1)
        assert not turn(s, "move them to lib", lambda s: s.bash("python3 move.py", do)), git

@case
def other_tools():
    for name, given, expected in (("mcp__playwright__browser_snapshot", {}, False), ("mcp__serena__replace_symbol_body", {"path": "x"}, True)):
        s = Session().start()
        s.say("go")
        s.tool(name, given, lambda: [s.put(n, 90, "z") for n in (A, B, C)])
        assert s.stop() == expected, name

@case
def shell_edits_around_a_foreground_review():
    s = Session().start()
    s.say("refactor it")
    s.edit(E)
    s.bash("python3 rewrite.py", lambda: [s.put(n, 90, "z") for n in (A, B, C, D)])
    s.review()
    s.bash("python3 rewrite2.py", lambda: [s.put(n, 95, "w") for n in (A, B, C, D)])
    assert not s.stop()

@case
def question_without_changes():
    s = Session().start()
    assert not turn(s, "why?", lambda s: (s.bash("git log"), s.tool("Read", {"file_path": A})))

@case
def one_or_two_files():
    assert not turn(Session().start(), do=lambda s: s.edit(A, B, lines=200))

@case
def small_edit_in_many_files():
    assert not turn(Session().start(), do=lambda s: s.edit(A, B, C, D, lines=3))

@case
def fix_with_tests():
    s = Session().start()
    assert not turn(s, do=lambda s: (s.edit(A, lines=60), s.edit("tests/test_a.py", "tests/test_b.py", "src/a.test.ts", lines=60)))

@case
def documents_and_data_only():
    s = Session().start()
    assert not turn(s, do=lambda s: (s.edit("README.md", "docs/a.md", "docs/b.md", "data/a.csv", "a.json", "b.yaml", lines=90), s.commit()))

@case
def small_requests_one_after_another():
    s = Session().start()
    for n in (A, B, C, D, E):
        assert not turn(s, "small fix", lambda s: (s.edit(n, lines=15), s.commit())), n

@case
def dirty_before_the_session():
    s = Session()
    for n in (A, B, C, D):
        s.put(n, 200, "mine")
    s.now += 60
    assert not turn(s.start(), "fix a typo", lambda s: (s.edit(E, lines=1), s.bash("ls")))

@case
def edited_by_the_person_meanwhile():
    s = Session().start()
    s.say("explain it")
    s.bash("cat src/m0.py")
    s.now += 30
    for n in (A, B, C, D):
        s.put(n, 200, "mine")
    s.now += 30
    s.bash("git status")
    assert not s.stop()

@case
def commits_the_persons_own_work():
    s = Session()
    for n in (A, B, C, D):
        s.put(n, 200, "mine")
    s.now += 60
    assert not turn(s.start(), "commit this", lambda s: s.commit())

@case
def stash_and_back():
    s = Session()
    for n in (A, B, C, D):
        s.put(n, 200, "mine")
    s.now += 60
    assert not turn(s.start(), "try main", lambda s: s.bash("git stash && make && git stash pop", lambda: (s.git("stash"), s.git("stash", "pop"),
                    [os.utime(os.path.join(s.dir, n), (s.now, s.now)) for n in (A, B, C, D)])))

@case
def pull():
    s = Session().start()
    other = os.path.join(s.top, "other")
    def do():
        shutil.copytree(s.dir, other)
        here, s.dir = s.dir, other
        [s.put(n, 200, "theirs") for n in (A, B, C, D)]
        s.git("commit", "-qam", "theirs")
        s.dir = here
        s.git("pull", "-q", other)
    assert not turn(s, "get the newest", lambda s: s.bash("git pull", do))

@case
def saved_just_before_the_session():
    s = Session()
    for n in (A, B, C):
        s.put(n, 200, "mine")
    s.now += 1
    s.start()
    s.bash("python3 show.py")
    assert not s.stop()

@case
def amended_small_commit():
    s = Session().start()
    s.say("small fix")
    s.bash("sed ...", lambda: [s.put(n, 46) for n in (A, B, C)])
    s.commit()
    s.bash("git commit --amend -m better", lambda: s.git("commit", "-q", "--amend", "-m", "better"))
    assert not s.stop()

@case
def a_subagents_work_counts_once():
    s = Session().start()
    sub = os.path.join(os.path.splitext(s.log)[0], "subagents", "agent-1.jsonl")
    s.say("let Sonnet do the work")
    s.edit(A, B, C, file=sub)
    assert s.stop()
    assert not turn(s, "small fix", lambda s: s.edit(D, lines=5))

@case
def undone_again():
    s = Session().start()
    assert not turn(s, do=lambda s: (s.edit(A, B, C), s.bash("git checkout -- src", lambda: s.git("checkout", "--", "src"))))

@case
def ignored_and_generated_files():
    s = Session()
    s.put(".gitignore", 0)
    open(os.path.join(s.dir, ".gitignore"), "w").write("build/\n")
    names = ["build/a.js", "build/b.js", "build/c.js", "node_modules/x/a.js", "node_modules/x/b.js", "node_modules/x/c.js", "dist/a.js"]
    assert not turn(s.start(), "build", lambda s: s.bash("npm run build", lambda: [s.put(n, 300) for n in names]))

@case
def scratch_files():
    s = Session().start()
    def do():
        for n in ("a.py", "b.py", "c.py"):
            s.put(os.path.join(s.top, "tmp", "try", n), 100)
    assert not turn(s, "check the number", lambda s: s.bash(f"cd {s.top}/tmp/try && python3 a.py", do))

@case
def reviewed_in_the_background():
    s = Session().start()
    s.say("build it")
    s.edit(A, B, C)
    s.review(finish=False)
    assert not s.stop()
    s.finish_review()
    s.edit(A, B, D, tag="f")
    s.commit()
    assert not s.stop()

@case
def answer_how_many_while_it_runs():
    s = Session().start()
    s.say("build it")
    s.edit(A, B, C)
    s.review(finish=False)
    assert not s.stop()
    s.say("1")
    assert not s.stop()
    s.finish_review()
    s.edit(A, B, C, tag="f")
    assert not s.stop()

@case
def two_reviews():
    s = Session().start()
    s.say("build it, check it twice")
    s.edit(A, B, C)
    for _ in range(2):
        s.review(finish=False)
        assert not s.stop()
        s.finish_review()
        s.edit(A, B, C, D, tag="f")
    assert not s.stop()

@case
def asked_to_review_existing_work():
    s = Session().start()
    s.say("review this project properly")
    s.review(finish=False)
    assert not s.stop()
    s.finish_review()
    s.edit(A, B, C, D, tag="f")
    assert not s.stop()

@case
def slash_command_polish():
    s = Session().start()
    s.say("<command-message>horizon:polish</command-message>\n<command-name>/horizon:polish</command-name>")
    s.edit(A, B, C)
    assert not s.stop()

@case
def another_reviewer():
    s = Session().start()
    s.say("refactor it")
    s.edit(A, B, C)
    s.tool("Agent", {"subagent_type": "my-code-reviewer", "description": "Check", "prompt": "check"})
    assert not s.stop()

@case
def person_said_no():
    for text in ("refactor it, no review", "Refactor. Don't review it.", "skip the review this time", "without another review please",
                 "리팩토링해줘. 검토하지 마", "검토는 필요 없어", "아직은 검토 필요 없어", "검토 없이 바로 커밋해", "리뷰 생략하고 진행해",
                 "검토 안 해도 돼", "검토는 아직 필요 없어", "you do not need to review it", "검토 안 해도 됩니다", "검토 안해도 된다", "검토는 됐어",
                 "리뷰 돌리지 마", "polish 쓰지 마", "검토 시키지 마", "검토 안 할래", "검토는 나중에", "검토는 패스", "검토 하지 말라고 했잖아",
                 "검토 필요없다고 했잖아", "검토는 하지 말아줄래?", "can you do it without a review?", "review isn't needed", "don't use polish",
                 "stop reviewing", "skip the horizon review", "no reviews please", "검토는 내가 할게", "리뷰어 돌리지 마", "No review today, just ship it", "검토 에이전트 돌리지 마"):
        assert not turn(Session().start(), text), text

@case
def person_said_no_while_it_worked():
    s = Session().start()
    s.say("refactor it")
    s.edit(A, B)
    s.add("attachment", None, attachment={"type": "queued_command", "prompt": "검토는 하지 말고", "commandMode": "prompt"})
    s.edit(C)
    assert not s.stop()

@case
def person_said_no_from_now_on():
    s = Session().start()
    assert not turn(s, "앞으로 검토는 하지 마")
    assert not turn(s, "next", lambda s: s.edit(D, E, F))

@case
def log_written_late():
    s = Session().start()
    s.say("refactor it")
    s.edit(A, B)
    whole = open(s.log).read()
    s.edit(C)
    s.add("assistant", [{"type": "text", "text": "Done."}])
    late = open(s.log).read()[len(whole):]
    open(s.log, "w").write(whole)
    import threading
    threading.Timer(0.25, lambda: open(s.log, "a").write(late)).start()
    assert s.stop(last_assistant_message="Done.")
    s = Session().start()  # so late that only the next check sees it
    s.say("refactor it")
    size = os.path.getsize(s.log)
    s.edit(A, B, C)
    whole = open(s.log).read()
    open(s.log, "w").write(whole[:size])
    assert not s.stop(last_assistant_message="Done.")
    open(s.log, "w").write(whole)
    assert turn(s, "thanks", lambda s: None)

@case
def a_no_for_this_time_is_not_for_ever():
    for text in ("검토는 필요 없어 계속 진행해줘", "No review today, just ship it"):
        s = Session().start()
        assert not turn(s, text)
        assert turn(s, "next", lambda s: s.edit(D, E, F)), text

@case
def paths_on_windows():
    code = ("import ntpath, sys; sys.path.insert(0, %r); sys.dont_write_bytecode = True; import review_check as r\n"
            "class o: path = ntpath\nr.os = o\n"
            "assert r.full('C:\\\\P', 'src/m0.py') == r.full(r'c:\\p\\src\\M0.py', '') == r'c:\\p\\src\\m0.py', r.full('C:\\\\P', 'src/m0.py')") % os.path.dirname(HOOK)
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
    assert not out.returncode, out.stderr

@case
def standing_line():
    for name in ("CLAUDE.md", "AGENTS.md", "CLAUDE.local.md", ".claude/CLAUDE.md", "../home/.claude/CLAUDE.md"):
        s = Session()
        path = os.path.join(s.dir, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        open(path, "w").write("# Rules\nhorizon: review model opus, polish only when I ask\n")
        assert not turn(s.start()), name

@case
def only_once():
    s = Session().start()
    assert turn(s)
    assert not s.stop(again=True)
    assert not turn(s, "thanks", lambda s: None)
    assert not s.stop()

@case
def never_twice_in_one_turn():
    s = Session().start()
    assert turn(s)
    for tag in "fgh":
        s.edit(D, E, F, tag=tag)
        assert not s.stop(again=True)

@case
def review_after_the_reminder():
    s = Session().start()
    assert turn(s)
    s.review(finish=False)
    assert not s.stop(again=True)
    s.finish_review()
    s.edit(A, B, C, D, tag="f")
    assert not s.stop()

@case
def another_stop_hook_went_first():
    s = Session().start()
    s.say("go")
    s.edit(A)
    assert not s.stop()
    s.edit(B, C, D)
    assert s.stop(again=True)
    assert not s.stop(again=True)

@case
def plan_mode_and_subagents():
    s = Session().start()
    s.say("x")
    s.edit(A, B, C)
    assert not s.stop(permission_mode="plan")
    assert not s.stop(agent_id="a1")

@case
def resumed_with_old_work_before_the_plugin():
    s = Session()
    s.say("x")
    s.edit(A, B, C)
    s.start("resume")
    assert not turn(s, "hi", lambda s: None)

@case
def no_state_yet():
    s = Session()
    assert not turn(s)
    assert turn(s, "more", lambda s: s.edit(D, E, F))

@case
def broken_inputs():
    def run(event, **env):
        r = subprocess.run(["sh", HOOK, "stop"], input=event, env=dict(os.environ, **env), capture_output=True)
        assert r.returncode == 0 and not r.stdout and not r.stderr, r
    for event in (b"", b"nonsense", b"[]", b"{}", b'{"session_id": "../../x", "transcript_path": "/none"}', b"\xff\xfe"):
        run(event, CLAUDE_PLUGIN_DATA=tempfile.gettempdir())
    s = Session().start()
    s.say("x")
    s.edit(A, B, C)
    with open(s.log, "a") as f:
        f.write('not json "user"\n[1, "user"]\n{"type": "user", "message": null}\n{"type": "user", "message": {"content": [null, 3]}}\n'
                '{"type": "assistant", "message": {"content": [{"type": "tool_use"}]}}\n{"type": "user", "timest')
    s.stop()
    state = os.path.join(s.data, "review-check", "s1.json")
    open(state, "w").write("{broken")
    assert not s.stop()
    assert not turn(s, "x", lambda s: os.remove(s.log) if os.path.exists(s.log) else None)

@case
def state_cannot_be_saved():
    s = Session().start()
    s.say("x")
    s.edit(A, B, C)
    event = {"session_id": s.sid, "transcript_path": s.log, "cwd": s.dir, "prompt_id": "p"}
    code = ("import io, json, sys; sys.path.insert(0, %r); sys.dont_write_bytecode = True; import review_check as r\n"
            "def no(*a): raise OSError('read-only')\n"
            "if sys.argv[1] == 'broken': r.save = no\n"
            "try: r.stop(json.loads(sys.argv[2]))\nexcept OSError: pass" % os.path.dirname(HOOK))
    for how, expected in (("broken", False), ("fine", True)):
        out = subprocess.run([sys.executable, "-c", code, how, json.dumps(event)], capture_output=True,
                             env=dict(os.environ, CLAUDE_PLUGIN_DATA=s.data, HOME=s.home, TMPDIR=os.path.join(s.top, "tmp")))
        assert bool(out.stdout) == expected, (how, out)

@case
def no_python():
    empty = tempfile.mkdtemp()
    for tool in ("sh", "dirname", "uname"):
        os.symlink(shutil.which(tool), os.path.join(empty, tool))
    r = subprocess.run([shutil.which("sh"), HOOK, "stop"], input=b"{}", env={"PATH": empty}, capture_output=True)
    assert r.returncode == 0 and not r.stdout and not r.stderr, r


def run(name):
    try:
        CASES[name]()
        return name, None
    except Exception as e:
        return name, f"line {inspect.trace()[1].lineno}: {type(e).__name__} {e}"


if __name__ == "__main__":
    tempfile.tempdir = tempfile.mkdtemp()
    try:
        with concurrent.futures.ProcessPoolExecutor() as pool:
            results = list(pool.map(run, sys.argv[1:] or CASES))
    finally:
        shutil.rmtree(tempfile.tempdir, ignore_errors=True)
    bad = [(n, e) for n, e in results if e]
    for n, e in bad:
        print(f"FAIL {n}: {e}")
    print(f"{len(results) - len(bad)} of {len(results)} cases ok")
    sys.exit(bool(bad))
