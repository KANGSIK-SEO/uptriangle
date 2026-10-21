"""Mini Redis 대화형 CLI (REPL)."""

import sys
from mini_redis.store import MiniRedisStore


def repl() -> None:
    """Mini Redis REPL 실행 루프."""
    store = MiniRedisStore()

    while True:
        try:
            line = input("mini-redis> ")
        except (EOFError, KeyboardInterrupt):
            print()
            break

        stripped = line.strip()
        if not stripped:
            continue

        if stripped.lower() in ("exit", "quit"):
            break

        result = store.execute(line)
        if result is not None:
            print(result)


if __name__ == "__main__":
    repl()
