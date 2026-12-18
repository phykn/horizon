"""Write one text report per export in data/orders/ to reports/."""
import sys
from pathlib import Path

from orderstats.report import build_report, format_report, load_rows


def main(argv):
    src = Path(argv[1]) if len(argv) > 1 else Path("data/orders")
    out = Path("reports")
    out.mkdir(exist_ok=True)
    for path in sorted(src.glob("*.csv")):
        report = build_report(load_rows(path))
        (out / f"{path.stem}.txt").write_text(format_report(report) + "\n", encoding="utf-8")
        print(f"wrote reports/{path.stem}.txt")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
