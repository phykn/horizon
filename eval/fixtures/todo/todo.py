import json, sys

FILE = "todos.json"

def load():
    with open(FILE) as f:
        return json.load(f)

def save(todos):
    with open(FILE, "w") as f:
        json.dump(todos, f)

def main():
    cmd = sys.argv[1]
    todos = load()
    if cmd == "add":
        todos.append({"text": sys.argv[2], "done": False})
    elif cmd == "list":
        for i, t in enumerate(todos):
            mark = "x" if t["done"] else " "
            print(f"{i}. [{mark}] {t['text']}")
    elif cmd == "done":
        todos[int(sys.argv[2])]["done"] = True
    elif cmd == "rm":
        todos.pop(int(sys.argv[2]) - 1)
    save(todos)

main()
