"""Offline tests for Java documentation: Gist examples, highlight labels, cleanup."""

import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from adcs_cells_java import docs_extractor, gist_examples, worker  # noqa: E402
from helpers import FIXTURES, request  # noqa: E402

OWNER = "aspose-cells-gists"
GIST_ID = "5876dc77e47649b66bdb5deefb4b5639"
HELLO = "Examples-src-main-java-com-aspose-cells-examples-articles-ExtractThemeData-ExtractThemeData.java"
SENDER = "Examples-src-main-java-com-aspose-cells-examples-articles-Other-Other.java"
SHORTCODE = '{{< gist "' + OWNER + '" "' + GIST_ID + '" "' + HELLO + '" >}}'
# Synthetic cache content (the real file is fetched by gist_examples on a networked machine).
CODE = (
    'Workbook workbook = new Workbook(dataDir + "TestBook.xlsx");\n'
    "String themeName = workbook.getTheme();\n"
    "System.out.println(themeName);\n"
    'workbook.save(dataDir + "output.xlsx");'
)


def entry(code):
    return {"revision": "a" * 40, "code": code,
            "sha256": hashlib.sha256(code.encode()).hexdigest()}


class GistExamplesTest(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)
        self.cache = self.root / "examples.json"
        sender = (
            'Workbook workbook = new Workbook("book.xlsx");\n'
            'workbook.save("book.pdf", SaveFormat.PDF);'
        )
        self.cache.write_text(json.dumps({"schema": 1, "examples": {
            f"{OWNER}/{GIST_ID}/{HELLO}": entry(CODE),
            f"{OWNER}/{GIST_ID}/{SENDER}": entry(sender),
        }}))
        patcher = patch.object(docs_extractor, "expand", side_effect=lambda t: (
            gist_examples.expand(t, cache_path=self.cache)
        ))
        patcher.start()
        self.addCleanup(patcher.stop)

    def run_docs(self, raw, relative="english/java/developer-guide/cells-formatting/excel-themes-and-colors/extract-theme-data-from-excel-file/_index.md"):
        return worker.handle(request("docs", raw, relative))

    def test_real_page_gist_alert_highlight_and_assistant(self):
        page = (FIXTURES / "extract-theme-data-docs-real.md").read_text(encoding="utf-8")
        result = self.run_docs(page)
        self.assertFalse(result["page"]["parse_warnings"])
        document = result["normalized_document"]["document"]
        self.assertEqual(
            document["canonical_url"], "https://docs.aspose.com/cells/java/extract-theme-data-from-excel-file/"
        )
        languages = [b["language"] for b in result["page"]["code_blocks"]]
        self.assertEqual(languages, ["java", "java"])
        snippets = [s for c in result["chunk_records"] for s in c["executable_snippets"]]
        self.assertIn(CODE, [s["code"] for s in snippets])
        text = "\n".join(c["text"] for c in result["chunk_records"])
        self.assertIn("extract theme", text)
        for artifact in ("{{<", "{{%", "gist", "assistant", "alert"):
            self.assertNotIn(artifact, text)

    def test_tick_and_cross_marks_in_feature_tables(self):
        page = (FIXTURES / "introduction-of-gridweb-docs-real.md").read_text(encoding="utf-8")
        result = self.run_docs(page, "english/java/UI-Components/aspose-cells-gridweb/introduction-of-gridweb/_index.md")
        text = "\n".join(c["text"] for c in result["chunk_records"])
        self.assertIn("\u2713", text)
        self.assertIn("\u2717", text)
        self.assertNotIn("emoticons", text)

    def test_url_of_another_platform_is_cited_as_published_and_reported(self):
        page = (FIXTURES / "gridjs-basics-docs-real.md").read_text(encoding="utf-8")
        result = self.run_docs(page, "english/java/UI-Components/aspose-cells-gridjs/basics/_index.md")
        self.assertEqual(
            result["normalized_document"]["document"]["canonical_url"],
            "https://docs.aspose.com/cells/net/aspose-cells-gridjs/basics/",
        )
        codes = [w["code"] for w in result["page"]["parse_warnings"]]
        self.assertEqual(codes, ["FRONT_MATTER_URL_OTHER_PLATFORM"])

    def test_csharp_label_is_corrected_only_for_evident_java(self):
        cases = (
            ('Document doc = new Document();\ndoc.save("out.pdf");', "java"),
            ('String[] names = {"A"};', "java"),
            ('var doc = new Document();\ndoc.Save("out.pdf");', "csharp"),
            ("public Shape InsertOleObject(Stream stream, string progId)", "csharp"),
            ('<<[s.getName()]>> says: "<<[s.getMessage()]>>."', "csharp"),
            ("persons.count()", "csharp"),
        )
        for code, expected in cases:
            with self.subTest(code=code):
                raw = "# Example\n{{< highlight csharp >}}\n" + code + "\n{{< /highlight >}}\n"
                result = self.run_docs(raw, "english/java/example/_index.md")
                self.assertEqual(result["page"]["code_blocks"][0]["language"], expected)

    def test_html_headings_and_alerts_are_removed_from_text(self):
        raw = """---
title: Convert a Document
url: /java/convert-a-document/
---
<h2>Convert Word to PDF</h2>
{{% alert color="primary" %}}
Use the <strong>save</strong> method.
{{% /alert %}}
```java
builder.insertHtml("<h2>Heading inside code</h2>");
```
"""
        result = self.run_docs(raw, "english/java/convert-a-document/_index.md")
        text = result["page"]["body_plain"]
        self.assertIn("Convert Word to PDF", text)
        self.assertNotIn("<h2>Convert", text)
        self.assertNotIn("<strong>", text)
        self.assertIn("<h2>Heading inside code</h2>", result["page"]["code_blocks"][0]["code"])

    def test_missing_and_corrupt_cache_fail_explicitly(self):
        with self.assertRaisesRegex(ValueError, "Missing Gist"):
            gist_examples.expand(SHORTCODE, cache_path=self.root / "missing.json")
        data = json.loads(self.cache.read_text(encoding="utf-8"))
        next(iter(data["examples"].values()))["code"] = "changed"
        self.cache.write_text(json.dumps(data), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "checksum"):
            gist_examples.expand(SHORTCODE, cache_path=self.cache)

    def test_prepare_reuses_pinned_cache_without_network(self):
        (self.root / "page.md").write_text(SHORTCODE, encoding="utf-8")
        with patch.object(gist_examples.subprocess, "run") as run:
            result = gist_examples.prepare(self.root, self.cache)
        run.assert_not_called()
        self.assertEqual(result["downloaded"], 0)

    def test_prepare_records_revision_and_reuses_duplicate_reference(self):
        (self.root / "page.md").write_text(SHORTCODE + "\n" + SHORTCODE, encoding="utf-8")
        with patch.object(gist_examples.subprocess, "run") as run, patch.object(
            gist_examples.subprocess, "check_output", side_effect=[
                "b" * 40 + "\n", f"100644 blob {'c' * 40}\t{HELLO}\0".encode(), CODE.encode(),
            ]
        ):
            result = gist_examples.prepare(self.root, self.cache, refresh=True)
        self.assertEqual(run.call_count, 1)
        self.assertEqual(result["references"], 1)
        examples = json.loads(self.cache.read_text(encoding="utf-8"))["examples"]
        cached = examples[f"{OWNER}/{GIST_ID}/{HELLO}"]
        self.assertEqual(cached["revision"], "b" * 40)
        self.assertEqual(gist_examples.checked_code(cached), CODE)

    def test_verified_alias_is_used_only_when_the_documented_name_is_absent(self):
        (self.root / "page.md").write_text(SHORTCODE, encoding="utf-8")
        misspelled = HELLO.replace("ExtractThemeData.java", "ExtractThemData.java")
        aliases = {GIST_ID: {HELLO: misspelled}}
        with patch.dict(gist_examples.FILENAME_ALIASES, aliases), patch.object(
            gist_examples.subprocess, "run"
        ), patch.object(
            gist_examples.subprocess, "check_output", side_effect=[
                "b" * 40 + "\n", f"100644 blob {'c' * 40}\t{misspelled}\0".encode(), CODE.encode(),
            ]
        ):
            report = gist_examples.prepare(self.root, self.cache, refresh=True)
        self.assertEqual(report["unavailable"], [])
        entry = json.loads(self.cache.read_text(encoding="utf-8"))["examples"][
            f"{OWNER}/{GIST_ID}/{HELLO}"]
        self.assertEqual(entry["source_filename"], misspelled)
        self.assertEqual(gist_examples.checked_code(entry), CODE)
        # The documented name wins when the Gist has it.
        with patch.dict(gist_examples.FILENAME_ALIASES, aliases), patch.object(
            gist_examples.subprocess, "run"
        ), patch.object(
            gist_examples.subprocess, "check_output", side_effect=[
                "b" * 40 + "\n",
                (f"100644 blob {'c' * 40}\t{HELLO}\0" f"100644 blob {'d' * 40}\t{misspelled}\0").encode(),
                CODE.encode(),
            ]
        ) as output:
            gist_examples.prepare(self.root, self.cache, refresh=True)
        self.assertIn("c" * 40, output.call_args_list[-1].args[0])
        entry = json.loads(self.cache.read_text(encoding="utf-8"))["examples"][
            f"{OWNER}/{GIST_ID}/{HELLO}"]
        self.assertNotIn("source_filename", entry)

    def test_unavailable_entry_is_retried_when_an_alias_is_added(self):
        (self.root / "page.md").write_text(SHORTCODE, encoding="utf-8")
        with patch.object(gist_examples.subprocess, "run"), patch.object(
            gist_examples.subprocess, "check_output", side_effect=[
                "b" * 40 + "\n", f"100644 blob {'c' * 40}\tOther.java\0".encode(),
            ]
        ):
            self.assertEqual(len(gist_examples.prepare(self.root, self.cache, refresh=True)["unavailable"]), 1)
        with patch.object(gist_examples.subprocess, "run") as run:
            gist_examples.prepare(self.root, self.cache)
        run.assert_not_called()  # no alias yet: the recorded fact is reused offline
        with patch.dict(gist_examples.FILENAME_ALIASES, {GIST_ID: {HELLO: "Other.java"}}), patch.object(
            gist_examples.subprocess, "run"
        ) as run, patch.object(
            gist_examples.subprocess, "check_output", side_effect=[
                "b" * 40 + "\n", f"100644 blob {'c' * 40}\tOther.java\0".encode(), CODE.encode(),
            ]
        ):
            report = gist_examples.prepare(self.root, self.cache)
        self.assertEqual(run.call_count, 1)
        self.assertEqual(report["unavailable"], [])
        entry = json.loads(self.cache.read_text(encoding="utf-8"))["examples"][f"{OWNER}/{GIST_ID}/{HELLO}"]
        self.assertEqual(entry["source_filename"], "Other.java")

    def test_alias_table_maps_within_one_gist_to_a_different_java_name(self):
        for gist_id, aliases in gist_examples.FILENAME_ALIASES.items():
            self.assertRegex(gist_id, r"^[0-9a-f]{32}$")
            for documented, actual in aliases.items():
                self.assertNotEqual(documented, actual)
                self.assertTrue(documented.endswith(".java") and actual.endswith(".java"))

    def test_failed_download_preserves_previous_cache(self):
        original = self.cache.read_bytes()
        (self.root / "page.md").write_text(SHORTCODE, encoding="utf-8")
        with patch.object(gist_examples.subprocess, "run", side_effect=RuntimeError("offline")):
            with self.assertRaisesRegex(RuntimeError, "offline"):
                gist_examples.prepare(self.root, self.cache, refresh=True)
        self.assertEqual(self.cache.read_bytes(), original)

    def test_files_missing_upstream_are_recorded_and_pages_still_extract(self):
        (self.root / "page.md").write_text(SHORTCODE, encoding="utf-8")
        with patch.object(gist_examples.subprocess, "run"), patch.object(
            gist_examples.subprocess, "check_output", side_effect=[
                "b" * 40 + "\n", f"100644 blob {'c' * 40}\tOther.java\0".encode(),
            ]
        ):
            report = gist_examples.prepare(self.root, self.cache, refresh=True)
        self.assertEqual(report["unavailable"], [f"{OWNER}/{GIST_ID}/{HELLO}"])
        self.assertEqual(report["downloaded"], 0)
        examples = json.loads(self.cache.read_text(encoding="utf-8"))["examples"]
        entry = examples[f"{OWNER}/{GIST_ID}/{HELLO}"]
        self.assertTrue(entry["unavailable"])
        self.assertEqual(entry["revision"], "b" * 40)
        # Reuse without network keeps the recorded fact.
        with patch.object(gist_examples.subprocess, "run") as run:
            self.assertEqual(gist_examples.prepare(self.root, self.cache)["unavailable"],
                             report["unavailable"])
        run.assert_not_called()
        result = self.run_docs(
            "# Smart markers\n\nInsert images.\n\n" + SHORTCODE + "\n\nMore prose.\n"
        )
        warnings = result["normalized_document"]["warnings"]
        self.assertEqual([w["code"] for w in warnings], ["GIST_EXAMPLE_UNAVAILABLE"])
        self.assertIn(HELLO, warnings[0]["message"])
        self.assertFalse(result["page"]["code_blocks"])
        text = "\n".join(c["text"] for c in result["chunk_records"])
        self.assertIn("More prose.", text)
        self.assertNotIn("adcs:gist-unavailable", text)

    def test_cache_round_trips_characters_outside_the_windows_code_page(self):
        code = 'String s = "\ufffd \u2192 \u4e2d";'
        (self.root / "page.md").write_text(SHORTCODE, encoding="utf-8")
        with patch.object(gist_examples.subprocess, "run"), patch.object(
            gist_examples.subprocess, "check_output", side_effect=[
                "b" * 40 + "\n", f"100644 blob {'c' * 40}\t{HELLO}\0".encode(),
                code.encode("utf-8"),
            ]
        ):
            gist_examples.prepare(self.root, self.cache, refresh=True)
        self.assertIn(code, gist_examples.expand(SHORTCODE, cache_path=self.cache))

    def test_tampered_unavailable_entry_fails(self):
        data = json.loads(self.cache.read_text(encoding="utf-8"))
        data["examples"][f"{OWNER}/{GIST_ID}/{HELLO}"] = {"unavailable": True, "revision": "x"}
        self.cache.write_text(json.dumps(data), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "unavailable-entry"):
            gist_examples.expand(SHORTCODE, cache_path=self.cache)

    def test_rejects_ambiguous_reference(self):
        with self.assertRaises(ValueError):
            list(gist_examples.references('{{< gist "owner" "abcd" >}}'))


if __name__ == "__main__":
    unittest.main()
