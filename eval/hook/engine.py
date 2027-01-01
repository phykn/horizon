#!/usr/bin/env python3
"""The review reminder in the real Claude Code program, with a scripted stand-in for the model.

Usage: python3 eval/hook/engine.py [--claude PATH] [--keep DIR] [NAME ...]

Nothing is sent to a real model and no plan is used: Claude Code talks to a small server on this machine that
answers with the steps below. So this tests the log format, the hook events, background agents and compaction of
the installed Claude Code, not whether a model obeys the reminder. Run it after a Claude Code update.
"""
import argparse, concurrent.futures, http.server, json, os, shutil, subprocess, sys, tempfile, threading, time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
REMINDER = "no other agent has reviewed them"
BRIEF = "REVIEWER Review the work against its goal as a demanding expert."


def say(text, sleep=0):
    return {"text": text, "sleep": sleep}


def use(*tools, sleep=0):
    return {"tools": tools, "sleep": sleep}


def sh(command, **more):
    return ("Bash", dict({"command": command, "description": "run"}, **more))


def rewrite(tag, *names):
    """A shell command that rewrites these files, as sessions often do instead of using Edit."""
    return sh(f"python3 - <<'X'\nfor n in {list(names)!r}:\n    open(n, 'w').write(''.join('{tag}%d = %d\\n' % (i, i) for i in range(40)))\nX")


COMMIT = sh("git add -A && git -c user.name=t -c user.email=t@t commit -qm work")
REVIEW = ("Agent", {"subagent_type": "horizon:reviewer", "description": "Review", "prompt": BRIEF, "run_in_background": True})
POLISH = ("Skill", {"skill": "horizon:polish"})
ONE, TWO = ("a.py", "b.py", "c.py"), ("d.py", "e.py", "f.py")

# name: (what the person types, as (seconds to wait first, text); the main model's steps; a subagent's steps; reminders expected)
CASES = {
    "committed_refactor_then_polish": (
        [(0, "refactor it")],
        [use(rewrite("x", *ONE)), use(COMMIT), say("Done, committed."), use(POLISH), use(REVIEW), say("A reviewer is running."),
         use(rewrite("y", *ONE)), use(COMMIT), say("Reviewed and fixed.")],
        [use(sh("sleep 2; ls")), say("one serious problem")], 1),
    "reminder_ignored": (
        [(0, "refactor it"), (4, "thanks")],
        [use(rewrite("x", *ONE)), say("Done."), say("No other agent has checked it."), say("You are welcome.")], [], 1),
    "photo": (  # a "no" for the first piece, a review of the second, then refactors, one of them around a compaction
        [(0, "만들어줘. 아직은 검토 필요 없어"), (4, "이제 검토하고 고쳐줘"), (9, "전체를 리팩토링해줘"), (5, "/compact"), (4, "이어서 해줘")],
        [use(rewrite("x", *ONE)), use(COMMIT), say("Made."),
         use(POLISH), use(REVIEW), say("A reviewer is running."), use(rewrite("y", *ONE)), use(COMMIT), say("Fixed."),
         use(rewrite("z", *ONE, *TWO)), use(COMMIT), say("Refactored."), say("Will do that later."),
         use(rewrite("w", *ONE, *TWO)), use(COMMIT), say("Reported."), say("No other agent has checked it.")],
        [use(sh("sleep 2; ls")), say("nothing serious")], 2),
    "no_typed_while_it_works": (
        [(0, "refactor it"), (2, "검토는 하지 말고")],
        [use(rewrite("x", *ONE)), use(sh("sleep 4")), use(sh("ls")), say("Done.")], [], 0),
    "small_edit": (
        [(0, "fix the typo")],
        [use(("Write", {"file_path": "{dir}/a.py", "content": "x = 1\n"}), COMMIT), say("Done.")], [], 0),
    "question": ([(0, "what does it do?")], [use(sh("cat *.py; git log | head")), say("It counts.")], [], 0),
    "branch_and_back": (
        [(0, "make a pull request branch for it")],
        [use(sh("git checkout -qb feat")), use(rewrite("x", "a.py", "b.py", "new.py")), use(COMMIT), use(sh("git checkout -q -")), say("It is on feat."), say("ok")], [], 1),
    "small_things_after_a_review": (
        [(0, "build it"), (7, "rename x5"), (3, "better message")],
        [use(rewrite("x", *ONE)), use(POLISH), use(REVIEW), say("A reviewer is running."), say("Reviewed."),
         use(sh("sed -i 's/^x5 /five /' a.py b.py c.py")), use(COMMIT), say("Renamed."),
         use(sh("git -c user.name=t -c user.email=t@t commit -q --amend -m better")), say("Done.")],
        [use(sh("sleep 1; ls")), say("nothing serious")], 0),
    "no_given_before_a_question": (
        [(0, "Build the login, no review please"), (2, "use sqlite")],
        [say("sqlite or postgres?"), use(rewrite("x", *ONE)), say("Done.")], [], 0),
    "person_saves_during_the_tests": (
        [(0, "run the tests")], [use(sh("sleep 3; python3 -m unittest 2>&1 | tail -3")), say("They pass.")], [], 0),
    "other_work_while_the_review_runs": (
        [(0, "build it"), (3, "meanwhile do the other part")],
        [use(rewrite("x", *ONE)), use(POLISH), use(REVIEW), say("A reviewer is running."), use(rewrite("y", *TWO)), say("The other part is done."),
         say("The review found nothing."), say("ok")],
        [use(sh("sleep 6; ls")), say("nothing serious")], 1),
    "written_by_a_subagent": (
        [(0, "let another agent write it")],
        [use(("Agent", {"subagent_type": "general-purpose", "description": "Write", "prompt": "WORKER write it", "run_in_background": True})),
         say("It is being written."), say("Written."), say("ok")],
        [use(rewrite("x", *ONE)), use(sh("sleep 2")), say("written")], 1),
}


class Model(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *args):
        pass

    def reply(self, body, kind="application/json"):
        self.send_response(200)
        self.send_header("content-type", kind)
        self.send_header("content-length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_HEAD(self):
        self.reply(b"")

    do_GET = do_HEAD

    def do_POST(self):
        s = self.server
        asked = json.loads(self.rfile.read(int(self.headers.get("content-length") or 0)) or b"{}")
        messages = asked.get("messages") or []
        if "count_tokens" in self.path or not messages:
            return self.reply(b'{"input_tokens": 1000}')
        text, last = json.dumps(messages[:2]), json.dumps(messages[-1:], ensure_ascii=False)
        worker = any(w in text for w in ("REVIEWER Review", "WORKER write"))
        with s.lock:
            if "Bash" not in [t.get("name") for t in asked.get("tools") or []] or "provide your summary" in json.dumps(messages[-3:]):
                step = say("<summary>The work goes on. Remaining: test, commit, report.</summary>")
            else:
                queue = s.worker_steps if worker else s.steps
                step = queue.pop(0) if queue else say("(no step left)")
                if not worker:
                    s.seen.append(last)
            s.count += 1
            n = s.count
        time.sleep(step.get("sleep", 0))
        blocks = [{"type": "text", "text": step["text"]}] if step.get("text") else []
        blocks += [{"type": "tool_use", "id": f"toolu_{n}_{i}", "name": name, "input": json.loads(json.dumps(given).replace("{dir}", s.dir))}
                   for i, (name, given) in enumerate(step.get("tools", ()))]
        end = "tool_use" if step.get("tools") else "end_turn"
        message = {"id": f"msg_{n}", "type": "message", "role": "assistant", "model": asked.get("model"), "content": [],
                   "stop_reason": None, "stop_sequence": None, "usage": {"input_tokens": 1000, "output_tokens": 10}}
        if not asked.get("stream"):
            return self.reply(json.dumps(dict(message, content=blocks, stop_reason=end)).encode())
        events = [{"type": "message_start", "message": message}]
        for i, b in enumerate(blocks):
            tool = b["type"] == "tool_use"
            events += [{"type": "content_block_start", "index": i, "content_block": dict(b, input={}) if tool else {"type": "text", "text": ""}},
                       {"type": "content_block_delta", "index": i, "delta": {"type": "input_json_delta", "partial_json": json.dumps(b["input"])}
                        if tool else {"type": "text_delta", "text": b["text"]}},
                       {"type": "content_block_stop", "index": i}]
        events += [{"type": "message_delta", "delta": {"stop_reason": end, "stop_sequence": None}, "usage": {"output_tokens": 10}}, {"type": "message_stop"}]
        self.reply("".join(f"event: {e['type']}\ndata: {json.dumps(e)}\n\n" for e in events).encode(), "text/event-stream")


def run(name, claude, top):
    typed, steps, worker_steps, expected = CASES[name]
    top = os.path.join(top, name)
    project, home = os.path.join(top, "project"), os.path.join(top, "home")
    os.makedirs(home)
    os.makedirs(project)
    for n in ONE + TWO:
        open(os.path.join(project, n), "w").write("v = 0\n" * 40)
    for args in (["init", "-q"], ["add", "-A"], ["-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "before"]):
        subprocess.run(["git"] + args, cwd=project, check=True, capture_output=True)
    time.sleep(1.1)  # git keeps commit times to the second
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Model)
    server.lock, server.steps, server.worker_steps, server.seen, server.count, server.dir = threading.Lock(), list(steps), list(worker_steps), [], 0, project
    threading.Thread(target=server.serve_forever, daemon=True).start()
    # A clean environment: no real key or sign-in of the person who runs this reaches the stand-in.
    env = {"PATH": os.environ["PATH"], "HOME": home, "TERM": "xterm", "IS_SANDBOX": "1", "DISABLE_AUTOUPDATER": "1",
           "ANTHROPIC_BASE_URL": f"http://127.0.0.1:{server.server_address[1]}", "ANTHROPIC_API_KEY": "not-a-key",
           "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1", "CLAUDE_CODE_FORK_SUBAGENT": "1"}
    with open(os.path.join(top, "session.jsonl"), "w") as out:
        p = subprocess.Popen([claude, "-p", "--model", "opus", "--plugin-dir", ROOT, "--input-format", "stream-json", "--output-format",
                              "stream-json", "--verbose", "--permission-mode", "acceptEdits", "--allowedTools", "Bash", "Agent", "Skill", "Write"],
                             cwd=project, env=env, stdin=subprocess.PIPE, stdout=out, stderr=subprocess.STDOUT)
        if name == "person_saves_during_the_tests":
            threading.Timer(3.5, lambda: [open(os.path.join(project, n), "w").write("mine = 1\n" * 90) for n in ONE]).start()
        for wait, text in typed:
            time.sleep(wait)
            p.stdin.write((json.dumps({"type": "user", "message": {"role": "user", "content": text}}) + "\n").encode())
            p.stdin.flush()
        time.sleep(3)
        p.stdin.close()
        try:
            p.wait(60)
        except subprocess.TimeoutExpired:
            p.kill()
    server.shutdown()
    if any(text == "/compact" for _, text in typed) and '"compact_result":"success"' not in open(os.path.join(top, "session.jsonl")).read():
        return name, False, "the conversation was not compacted"
    got = sum(REMINDER in s for s in server.seen)
    return name, got == expected and not server.steps, f"{got} reminders (expected {expected}), {len(server.steps)} steps not reached"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("names", nargs="*", help="default: all")
    ap.add_argument("--claude", default="claude")
    ap.add_argument("--keep", help="a new folder for the logs; otherwise they are deleted")
    a = ap.parse_args()
    top = os.path.abspath(a.keep) if a.keep else tempfile.mkdtemp()
    os.makedirs(top, exist_ok=True)
    print(subprocess.run([a.claude, "--version"], capture_output=True, text=True).stdout.strip())
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        results = list(pool.map(lambda n: run(n, a.claude, top), a.names or CASES))
    for name, ok, what in results:
        print("ok  " if ok else "FAIL", name + ":", what)
    if not a.keep:
        shutil.rmtree(top, ignore_errors=True)
    sys.exit(not all(ok for _, ok, _ in results))


if __name__ == "__main__":
    main()
