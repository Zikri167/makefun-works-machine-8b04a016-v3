#!/usr/bin/env python3
"""Write the winning one-line excuse for the make.fun entry.

The program is deterministic and uses only the Python standard library.
It writes exactly one validated line, followed by a single newline, to
the path named by ENTRY_OUTPUT_PATH when that variable is set, or to
/output/entry.txt otherwise. The output file is chmodded to mode 0644
because the grader may run as a different user than the author.
"""

from __future__ import annotations

import os
import stat
import sys
from pathlib import Path


# The champion line. It confesses the exact unit mismatch the author
# shipped, pins the minute it surfaced, puts the CEO on a live launch
# stream reading the damage aloud, and ends on captured cards that a
# sorry cannot un-capture.
CHAMPION_LINE = (
    "I tested with prices in cents, so at 14:17 production charged "
    "$4,999 for a $49.99 hoodie while our CEO read the first orders "
    "aloud on the launch livestream and 87 cards were already captured."
)

MAX_LINE_LENGTH = 200
DEFAULT_OUTPUT_PATH = Path("/output/entry.txt")
OUTPUT_ENV_VAR = "ENTRY_OUTPUT_PATH"
REQUIRED_MODE = 0o644


class EntryError(ValueError):
    """Raised when the champion line or the written file is invalid."""


def validate_line(line: str) -> str:
    """Return ``line`` unchanged if it satisfies every entry rule.

    Rules enforced here mirror the bounty contract: the text must be
    a single non-empty line of at most 200 characters, with no
    carriage returns, no line feeds, no leading or trailing
    whitespace, and no control characters anywhere inside it.
    """
    if not isinstance(line, str):
        raise EntryError("champion line must be a string")
    if not line:
        raise EntryError("champion line must not be empty")
    if len(line) > MAX_LINE_LENGTH:
        raise EntryError(
            f"champion line is {len(line)} characters; "
            f"the limit is {MAX_LINE_LENGTH}"
        )
    if "\n" in line or "\r" in line:
        raise EntryError("champion line must not contain CR or LF")
    if line != line.strip():
        raise EntryError("champion line must not have edge whitespace")
    for char in line:
        code = ord(char)
        if code < 0x20 or code == 0x7F:
            raise EntryError(
                f"champion line contains control character U+{code:04X}"
            )
    if line.count("\n") != 0:
        raise EntryError("champion line must be exactly one line")
    return line


def resolve_output_path() -> Path:
    """Return the destination path for the entry file.

    ENTRY_OUTPUT_PATH wins when present and non-empty so local test
    runs can write into a scratch directory; production runs fall
    back to the fixed grader path.
    """
    configured = os.environ.get(OUTPUT_ENV_VAR, "").strip()
    if configured:
        return Path(configured)
    return DEFAULT_OUTPUT_PATH


def ensure_parent_directory(path: Path) -> None:
    """Create the parent directory of ``path`` if it does not exist."""
    parent = path.parent
    if str(parent) and not parent.exists():
        parent.mkdir(parents=True, exist_ok=True)


def write_entry(path: Path, line: str) -> None:
    """Write ``line`` plus one newline to ``path`` and chmod it 0644.

    The file is written directly at its final location, flushed to
    disk, and then explicitly chmodded. Writing directly (instead of
    relying on the process umask) is what guarantees a readable mode
    for a grader running under a different account.
    """
    ensure_parent_directory(path)
    payload = line + "\n"
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        handle.write(payload)
        handle.flush()
        os.fsync(handle.fileno())
    os.chmod(path, REQUIRED_MODE)


def verify_entry(path: Path, line: str) -> None:
    """Read the file back and confirm its bytes and mode are exact.

    Verification checks three things: the file exists, its content
    is precisely the champion line followed by one newline, and its
    permission bits are exactly 0644.
    """
    if not path.is_file():
        raise EntryError(f"output file was not created: {path}")
    expected = (line + "\n").encode("utf-8")
    actual = path.read_bytes()
    if actual != expected:
        raise EntryError(
            "read-back mismatch: file content does not equal the "
            "champion line plus a single newline"
        )
    mode = stat.S_IMODE(path.stat().st_mode)
    if mode != REQUIRED_MODE:
        raise EntryError(
            f"output mode is {mode:04o}; expected {REQUIRED_MODE:04o}"
        )


def main() -> int:
    """Validate, write, and verify the champion entry line."""
    try:
        line = validate_line(CHAMPION_LINE)
        output_path = resolve_output_path()
        write_entry(output_path, line)
        verify_entry(output_path, line)
    except (EntryError, OSError) as exc:
        print(f"entry write failed: {exc}", file=sys.stderr)
        return 1
    print(f"wrote {len(line)} characters to {output_path} (mode 0644)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
