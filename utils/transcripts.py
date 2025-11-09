# Simple transcript logger
from datetime import datetime

def append_line(path: str, line: str):
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(path, "a", encoding="utf-8") as f:
        f.write(f"[{ts}] {line}\n")
