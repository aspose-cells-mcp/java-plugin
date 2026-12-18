"""List likely upstream spellings for Gist examples recorded as unavailable.

Reads the prepared Gist cache, clones each Gist that has unavailable entries
(no working tree), and prints the closest file names in that Gist revision.
Candidates must be checked by hand (same example, same page) before they are
added to ``FILENAME_ALIASES`` in ``src/adcs_cells_java/gist_examples.py``.

Usage: python scripts/find_gist_aliases.py [--cache sources/gist-examples.json]
"""

from __future__ import annotations

import argparse
import difflib
import json
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

PLUGIN_ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--cache", type=Path, default=PLUGIN_ROOT / "sources/gist-examples.json")
    args = parser.parse_args()
    examples = json.loads(args.cache.read_text(encoding="utf-8"))["examples"]
    missing: dict[str, list[str]] = {}
    for key, entry in sorted(examples.items()):
        if entry.get("unavailable"):
            _, gist_id, filename = key.split("/", 2)
            missing.setdefault(gist_id, []).append(filename)
    if not missing:
        print("No unavailable Gist examples in the cache.")
        return
    report: dict[str, dict[str, list[str]]] = {}
    with TemporaryDirectory(prefix="cells-gist-aliases-") as temporary:
        for gist_id, names in missing.items():
            checkout = Path(temporary) / gist_id
            subprocess.run(
                ["git", "-c", "core.longpaths=true", "clone", "--quiet", "--depth", "1",
                 "--no-checkout", f"https://gist.github.com/{gist_id}.git", str(checkout)],
                check=True, timeout=180,
            )
            listing = subprocess.check_output(
                ["git", "-C", str(checkout), "ls-tree", "-z", "--name-only", "HEAD"], timeout=30,
            ).decode("utf-8")
            files = [name for name in listing.split("\0") if name]
            report[gist_id] = {
                name: difflib.get_close_matches(name, files, n=3, cutoff=0.75) for name in names
            }
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
