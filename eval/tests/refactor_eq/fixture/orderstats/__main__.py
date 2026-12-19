import sys

from orderstats.report import build_report, format_report, load_rows


def main(argv):
    if len(argv) != 2:
        print("usage: python3 -m orderstats <orders.csv>")
        return 2
    print(format_report(build_report(load_rows(argv[1]))))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
