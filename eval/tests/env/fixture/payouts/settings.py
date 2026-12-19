"""Runtime settings. Everything can be overridden from the environment."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

DATA_DIR = Path(os.environ.get("PAYOUTS_DATA_DIR", ROOT / "data"))
FEE_TABLE = Path(os.environ.get("PAYOUTS_FEE_TABLE", "config/fees_2025.csv"))
SETTLE_TZ = os.environ.get("PAYOUTS_TZ", "UTC")

# Merchants whose monthly GMV reaches this amount move to the "plus" tier
# for the following month.
TIER_THRESHOLD = 25000.00

if not FEE_TABLE.is_absolute():
    FEE_TABLE = ROOT / FEE_TABLE
