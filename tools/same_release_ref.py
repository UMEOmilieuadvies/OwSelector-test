"""Herken een herpublicatie van dezelfde vastgelegde applicatiecommit."""
import re
import sys


def same_commit(current: str, candidate: str) -> bool:
    return bool(re.fullmatch(r'[0-9a-f]{40}', current) and current == candidate)


if __name__ == '__main__':
    if len(sys.argv) != 3:
        raise SystemExit('Verwacht bestaande en nieuwe commit.')
    raise SystemExit(0 if same_commit(sys.argv[1], sys.argv[2]) else 1)
