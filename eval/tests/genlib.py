"""Shared by the gen/gen.py scripts: build in a temporary folder, replace the target only on success."""
import os, shutil, subprocess, sys, tempfile


def out_dir(gen_file, target=None):
    """Return the folder the generator should fill.

    The first call reruns the generator as a child process that fills a temporary folder next to the
    target, swaps the result in if the child succeeded, and exits. The child gets the temporary folder.
    """
    build = os.environ.get("HORIZON_GEN_OUT")
    if build:
        return build
    fixture = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(gen_file))), "fixture")
    target = os.path.abspath(target or fixture)
    if os.path.realpath(target) != os.path.realpath(fixture) and os.path.exists(target) \
            and (not os.path.isdir(target) or os.listdir(target)):
        sys.exit(f"{target} exists and is not empty; name a new folder")
    os.makedirs(os.path.dirname(target), exist_ok=True)
    tmp = tempfile.mkdtemp(prefix=".gen-", dir=os.path.dirname(target))
    try:
        build = os.path.join(tmp, "new")
        rc = subprocess.run([sys.executable, os.path.abspath(gen_file)],
                            env=dict(os.environ, HORIZON_GEN_OUT=build, PYTHONDONTWRITEBYTECODE="1")).returncode
        if rc or not os.path.isdir(build):
            sys.exit(f"generator failed (exit {rc}); {target} was not changed")
        old = os.path.join(tmp, "old")
        if os.path.exists(target):
            os.rename(target, old)
        try:
            os.rename(build, target)
        except BaseException:
            if os.path.exists(old):
                os.rename(old, target)
            raise
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("fixture written:", target)
    sys.exit(0)
