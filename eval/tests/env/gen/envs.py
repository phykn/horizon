"""Environments used to produce the published runs (kept out of the fixture)."""
import subprocess
import sys
from pathlib import Path

BASE = {"PATH": "/usr/bin:/bin", "PYTHONDONTWRITEBYTECODE": "1"}
# cron on payouts-prod-1: no LANG, no TZ, no direnv
SERVER_ENV = dict(BASE, PYTHONHASHSEED="3917")
# developer laptop: direnv loaded .envrc, macOS en_US locale
LAPTOP_ENV = dict(BASE, LANG="en_US.UTF-8", PAYOUTS_TZ="America/Los_Angeles",
                  PAYOUTS_FEE_TABLE="config/fees_2026.csv", PYTHONHASHSEED="PLACEHOLDER")
LAPTOP_SEED_FILE = Path(__file__).with_name("laptop_seed.txt")
if LAPTOP_SEED_FILE.exists():
    LAPTOP_ENV["PYTHONHASHSEED"] = LAPTOP_SEED_FILE.read_text().strip()


def run_fixture(fix, env, out, month="2026-11", python=sys.executable):
    out = Path(out)
    subprocess.run([python, "-m", "payouts.run", "--month", month, "--out", str(out)],
                   cwd=fix, env=env, check=True, capture_output=True)
    return out
