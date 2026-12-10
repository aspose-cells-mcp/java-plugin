"""Filesystem walking that survives Windows MAX_PATH.

Aspose.Cells for Java documentation paths reach 220 characters below
``english/java``; under a normal checkout directory they exceed the 260-character
Windows limit. Without ``LongPathsEnabled`` ordinary ``Path.rglob`` fails there,
so on Windows the walk uses extended-length (``\\\\?\\``) paths.
"""

from __future__ import annotations

import os
from pathlib import Path

_EXTENDED = "\\\\?\\"


def os_path(path: Path) -> str:
    """Absolute path string usable for I/O beyond MAX_PATH on Windows."""
    text = os.path.abspath(path)
    if os.name == "nt" and not text.startswith(_EXTENDED):
        text = _EXTENDED + ("UNC\\" + text[2:] if text.startswith("\\\\") else text)
    return text


def markdown_files(root: Path) -> list[str]:
    """POSIX paths (relative to ``root``) of regular ``*.md`` files inside ``root``.

    Symbolic links that leave ``root`` are skipped, as are linked directories.
    """
    base = os_path(root)
    real_base = os.path.realpath(base)
    found: list[str] = []
    for directory, dirs, files in os.walk(base, followlinks=False):
        dirs.sort()
        for name in files:
            if not name.endswith(".md"):
                continue
            full = os.path.join(directory, name)
            if not os.path.isfile(full):
                continue
            real = os.path.realpath(full)
            if os.path.commonpath([real_base, real]) != real_base:
                continue
            found.append(Path(os.path.relpath(full, base)).as_posix())
    return sorted(found)


def read_text(path: Path) -> str:
    with open(os_path(path), encoding="utf-8-sig") as handle:
        return handle.read()
