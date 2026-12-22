#!/usr/bin/env python3
"""Verify the BakaSU manual faccessat hooks used by SynThink-6.18.

The pinned BakaSU manual-hook checker requires faccessat. Linux 6.18 also
exposes faccessat2, so keep both syscall entry points wired to the same
handler and preserve the flags pointer for the latter.
"""
from pathlib import Path
import re
import sys


def syscall_body(source: str, syscall: str, arity: int) -> str:
    # Match the full SYSCALL_DEFINE<n>(name, ...) declaration rather than
    # the bare syscall name, which also appears in comments and helper calls.
    pattern = (
        r"\\bSYSCALL_DEFINE" + str(arity) +
        r"\\s*\\(\\s*" + re.escape(syscall) + r"\\s*,"
    )
    match = re.search(pattern, source)
    if not match:
        raise ValueError(f"missing SYSCALL_DEFINE{arity}({syscall}, ...)")
    brace = source.find("{", match.end())
    if brace < 0:
        raise ValueError(f"missing body for {syscall}")
    depth = 0
    for index in range(brace, len(source)):
        if source[index] == "{":
            depth += 1
        elif source[index] == "}":
            depth -= 1
            if depth == 0:
                return source[brace + 1:index]
    raise ValueError(f"unterminated body for {syscall}")


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def main() -> int:
    source = Path("fs/open.c").read_text(encoding="utf-8")
    declaration = re.search(
        r"extern\s+int\s+ksu_handle_faccessat\s*\("
        r"\s*int\s*\*\s*dfd\s*,"
        r"\s*const\s+char\s+__user\s*\*\s*\*\s*filename_user\s*,"
        r"\s*int\s*\*\s*mode\s*,"
        r"\s*int\s*\*\s*flags\s*\)\s*;",
        source,
        re.S,
    )
    require(declaration is not None, "BakaSU faccessat handler declaration/signature missing")

    faccessat = syscall_body(source, "faccessat", 3)
    require(
        re.search(r"ksu_handle_faccessat\s*\(\s*&dfd\s*,\s*&filename\s*,\s*&mode\s*,\s*NULL\s*\)", faccessat) is not None,
        "faccessat syscall does not invoke BakaSU handler with NULL flags",
    )

    faccessat2 = syscall_body(source, "faccessat2", 4)
    require(
        re.search(r"ksu_handle_faccessat\s*\(\s*&dfd\s*,\s*&filename\s*,\s*&mode\s*,\s*&flags\s*\)", faccessat2) is not None,
        "faccessat2 syscall does not invoke BakaSU handler with its flags pointer",
    )
    require(
        re.search(r"do_faccessat\s*\(\s*dfd\s*,\s*filename\s*,\s*mode\s*,\s*flags\s*\)", faccessat2) is not None,
        "faccessat2 does not pass the possibly adjusted flags to do_faccessat",
    )

    print("BakaSU manual-hook audit passed: faccessat + faccessat2; flags pointer preserved.")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        sys.exit(1)
