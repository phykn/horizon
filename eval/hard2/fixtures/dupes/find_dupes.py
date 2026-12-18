"""Find customer names that are probably the same person (one typo apart)."""


def distance(a, b):
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def main(path="customers.txt"):
    names = [line.strip() for line in open(path) if line.strip()]
    pairs = []
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            if distance(names[i], names[j]) <= 1:
                pairs.append((names[i], names[j]))
    with open("pairs.txt", "w") as out:
        for a, b in pairs:
            out.write(f"{a}\t{b}\n")
    print(len(pairs), "pairs")


if __name__ == "__main__":
    import sys
    main(*sys.argv[1:])
