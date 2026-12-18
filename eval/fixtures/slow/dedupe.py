import sys

def load(path):
    return [line.strip() for line in open(path)]

def main():
    path = sys.argv[1]
    seen = []
    out = []
    for i in range(len(load(path))):
        email = load(path)[i].lower()
        if email not in seen:
            seen.append(email)
            out.append(email)
    print(len(out))
    with open("unique.txt", "w") as f:
        f.write("\n".join(out))

main()
