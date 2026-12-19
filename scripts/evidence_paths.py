"""Resolve evidence names within the configured local runs directory."""
from pathlib import Path


def child_directory(root, name, prefix):
    if not isinstance(name, str) or not name.startswith(prefix):
        raise ValueError("Unexpected evidence directory name")
    if not name or any(not (c.isascii() and (c.isalnum() or c in "-_") ) for c in name):
        raise ValueError("Invalid evidence directory name")
    base = Path(root).resolve()
    child = (base / name).resolve()
    child.relative_to(base)
    return str(child)


def parse_time(value):
    value = value.replace("Z", "+00:00")
    head, dot, rest = value.partition(".")
    if dot:
        offset_at = next((i for i, c in enumerate(rest) if c in "+-"), len(rest))
        fraction, offset = rest[:offset_at], rest[offset_at:]
        value = head + "." + fraction[:6].ljust(6, "0") + offset
    from datetime import datetime
    return datetime.fromisoformat(value)
