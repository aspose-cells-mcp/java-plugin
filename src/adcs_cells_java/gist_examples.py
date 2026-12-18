"""Pinned, offline Gist examples owned by the Cells/Java documentation plugin.

Run this module explicitly to populate the cache; extraction never fetches URLs.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shlex
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from adcs_cells_java.paths import markdown_files, read_text

PLUGIN_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CACHE = PLUGIN_ROOT / "sources/gist-examples.json"
GIST = re.compile(r"{{(?P<open>[<%])\s*gist\b(?P<args>.*?)\s*(?P<close>[>%])}}", re.S)


def references(text: str):
    for match in GIST.finditer(text):
        args = shlex.split(match["args"])
        if (
            (match["open"], match["close"]) not in {("<", ">"), ("%", "%")}
            or len(args) != 3
            or not re.fullmatch(r"[\w-]+", args[0])
            or not re.fullmatch(r"[a-fA-F0-9]+", args[1])
            or not args[2] or "/" in args[2] or "\\" in args[2]
            or args[2] in {".", ".."}
        ):
            raise ValueError("Gist examples require an owner, hexadecimal ID and filename")
        yield match, tuple(args)


def key(reference: tuple[str, str, str]) -> str:
    return "/".join(reference)


def read_cache(path: Path) -> dict:
    if not path.exists():
        return {"schema": 1, "examples": {}}
    cache = json.loads(path.read_text(encoding="utf-8"))
    if cache.get("schema") != 1 or not isinstance(cache.get("examples"), dict):
        raise ValueError("Invalid Cells Gist example cache")
    return cache


def checked_code(entry: dict) -> str:
    code = entry["code"]
    if (
        not isinstance(code, str) or not code.strip()
        or hashlib.sha256(code.encode()).hexdigest() != entry["sha256"]
        or not re.fullmatch(r"[a-fA-F0-9]{40}", entry["revision"])
    ):
        raise ValueError("Gist cache revision/content checksum validation failed")
    return code


UNAVAILABLE_MARKER = "<!-- adcs:gist-unavailable {key} -->"
UNAVAILABLE_RE = re.compile(r"^<!-- adcs:gist-unavailable (\S+) -->$", re.M)


# Upstream Gists sometimes keep an older or misspelled file name. A verified
# alias is used only when the documented name is absent from that Gist
# revision; the cache records the file actually read (``source_filename``).
# Same approach as the Cells/.NET plugin (aspose-cells-mcp/net-plugin cbacd15).
FILENAME_ALIASES: dict[str, dict[str, str]] = {
    # Checked by content on 18 Dec 2026 (Gist revision as cloned that day).
    "5876dc77e47649b66bdb5deefb4b5639": {
        # "Supplimentary" spelling upstream; same example (load, save as PDF).
        "Examples-src-main-java-com-aspose-cells-examples-files-utility-RenderUnicodeSupplementaryCharacterToPDF-1.java":
            "Examples-src-main-java-com-aspose-cells-examples-files-utility-RenderUnicodeSupplimentaryCharacterToPDF-1.java",
        # "rows_cloumns" folder spelling upstream; hideRow/hideColumn.
        "Examples-src-main-java-com-aspose-cells-examples-rows_columns-HidingRowsandColumns-HidingRowsandColumns.java":
            "Examples-src-main-java-com-aspose-cells-examples-rows_cloumns-HidingRowsandColumns-HidingRowsandColumns.java",
        # "rows_cloumns" folder spelling upstream; unhideRow/unhideColumn.
        "Examples-src-main-java-com-aspose-cells-examples-rows_columns-UnhidingRowsandColumns-UnhidingRowsandColumns.java":
            "Examples-src-main-java-com-aspose-cells-examples-rows_cloumns-UnhidingRowsandColumns-UnhidingRowsandColumns.java",
        # The worksheet-scope folder holds a file named ...WorkbookScope.java whose code sets the
        # worksheet-scoped name "Sheet1!local" (its comment is copied from the workbook example,
        # which sets "workbookScope").
        "Examples-src-main-java-com-aspose-cells-examples-articles-AddNamedRangeWithWorksheetScope-AddNamedRangeWithWorksheetScope.java":
            "Examples-src-main-java-com-aspose-cells-examples-articles-AddNamedRangeWithWorksheetScope-AddNamedRangeWithWorkbookScope.java",
    },
}


def validated_entry(entry: dict) -> str | None:
    """Return code, or None for an example recorded as absent upstream."""
    if entry.get("unavailable") is True:
        if (
            not re.fullmatch(r"[a-fA-F0-9]{40}", str(entry.get("revision", "")))
            or not str(entry.get("reason", "")).strip()
        ):
            raise ValueError("Gist cache unavailable-entry validation failed")
        return None
    return checked_code(entry)


def expand(text: str, *, cache_path: Path = DEFAULT_CACHE) -> str:
    matches = list(references(text))
    if not matches:
        return text
    cache = read_cache(cache_path)
    for match, reference in reversed(matches):
        entry = cache["examples"].get(key(reference))
        if entry is None:
            raise ValueError(
                f"Missing Gist example {key(reference)}; run gist_examples preparation"
            )
        code = validated_entry(entry)
        if code is None:
            # Recorded during preparation as absent from the pinned Gist revision.
            # Keep the page; the docs extractor turns this marker into a warning.
            marker = UNAVAILABLE_MARKER.format(key=key(reference))
            text = text[:match.start()] + "\n" + marker + "\n" + text[match.end():]
            continue
        extension = Path(reference[2]).suffix.lower()
        language = {
            ".java": "java", ".kt": "kotlin", ".xml": "xml", ".json": "json",
            ".cs": "csharp", ".vb": "vbnet",
        }.get(extension, "text")
        # The existing Markdown parser supports triple fences. Refuse embedded
        # closing fences instead of silently corrupting the surrounding content.
        if any(line.lstrip().startswith("```") for line in code.splitlines()):
            raise ValueError(f"Unsupported Markdown fence inside Gist {key(reference)}")
        replacement = f"\n```{language}\n{code.rstrip()}\n```\n"
        text = text[:match.start()] + replacement + text[match.end():]
    return text


def prepare(source_root: Path, cache_path: Path, *, refresh: bool = False) -> dict:
    if not source_root.is_dir():
        raise ValueError(f"Documentation source directory does not exist: {source_root}")
    refs = sorted({
        reference for name in markdown_files(source_root)
        for _, reference in references(read_text(source_root / name))
    })
    if not refs:
        raise ValueError("No Gist examples found in the selected documentation source")
    cache = read_cache(cache_path)
    pending = []
    for reference in refs:
        existing = cache["examples"].get(key(reference))
        # A reference recorded as unavailable is retried once a verified alias exists for it,
        # without refreshing (and re-pinning) the examples that are already cached.
        retry = (existing is not None and existing.get("unavailable") is True
                 and reference[2] in FILENAME_ALIASES.get(reference[1], {}))
        if existing is not None and not refresh and not retry:
            validated_entry(existing)
        else:
            pending.append(reference)
    unavailable: list[str] = []
    with TemporaryDirectory(prefix="cells-gists-") as temporary:
        for gist_id in sorted({ref[1] for ref in pending}):
            checkout = Path(temporary) / gist_id
            subprocess.run(
                # No working tree: files are read as blobs below, so long Gist file
                # names never become filesystem paths (Windows MAX_PATH).
                ["git", "-c", "core.longpaths=true", "clone", "--depth", "1",
                 "--no-checkout", "https://gist.github.com/" + gist_id + ".git",
                 str(checkout)],
                check=True, timeout=180,
            )
            revision = subprocess.check_output(
                ["git", "-C", str(checkout), "rev-parse", "HEAD"], text=True, timeout=30,
            ).strip()
            listing = subprocess.check_output(
                ["git", "-C", str(checkout), "ls-tree", "-z", revision], timeout=30,
            ).decode("utf-8")
            blobs = {}
            for record in filter(None, listing.split("\0")):
                meta, _, name = record.partition("\t")
                if meta.split()[1] == "blob":
                    blobs[name] = meta.split()[2]
            for reference in (ref for ref in pending if ref[1] == gist_id):
                filename = reference[2]
                alias = FILENAME_ALIASES.get(gist_id, {}).get(filename)
                if filename not in blobs and alias in blobs:
                    filename = alias
                if filename not in blobs:
                    # Upstream documentation references a file the Gist does not
                    # contain. Record that fact with its revision as evidence.
                    cache["examples"][key(reference)] = {
                        "unavailable": True, "revision": revision,
                        "reason": "file not present in Gist revision",
                        "source_url":
                            f"https://gist.github.com/{reference[0]}/{gist_id}/{revision}",
                    }
                    unavailable.append(key(reference))
                    continue
                code = subprocess.check_output(
                    ["git", "-C", str(checkout), "cat-file", "blob", blobs[filename]],
                    timeout=30,
                ).decode("utf-8-sig")
                entry = {
                    "revision": revision, "code": code,
                    "sha256": hashlib.sha256(code.encode()).hexdigest(),
                    "source_url": f"https://gist.github.com/{reference[0]}/{gist_id}/{revision}",
                }
                if filename != reference[2]:
                    entry["source_filename"] = filename
                checked_code(entry)
                cache["examples"][key(reference)] = entry
    # Write only after every referenced file has been fetched and validated.
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = cache_path.with_suffix(".tmp")
    temporary_path.write_text(
        json.dumps(cache, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    temporary_path.replace(cache_path)
    newly_unavailable = len(unavailable)
    unavailable += [
        key(ref) for ref in refs
        if key(ref) not in unavailable and cache["examples"][key(ref)].get("unavailable")
    ]
    return {
        "references": len(refs), "downloaded": len(pending) - newly_unavailable,
        "unavailable": sorted(unavailable), "cache": str(cache_path),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--source-root", type=Path, default=PLUGIN_ROOT / "sources/documentation/english/java"
    )
    parser.add_argument("--cache", type=Path, default=DEFAULT_CACHE)
    parser.add_argument("--refresh", action="store_true", help="Explicitly update pinned examples")
    args = parser.parse_args()
    print(json.dumps(prepare(args.source_root, args.cache, refresh=args.refresh)))


if __name__ == "__main__":
    main()
