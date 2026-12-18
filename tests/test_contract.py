"""Run with stdlib unittest; no engine installation needed."""

import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

from helpers import FIXTURES, MANIFEST, PLUGIN, extract_api, request, run_worker

sys.path.insert(0, str(PLUGIN / "src"))
from adcs_cells_java.paths import os_path  # noqa: E402

BASE = "https://reference.aspose.com/cells/java"


def by_fqn(symbols, fqn):
    return [s for s in symbols if s["member_fqn"] == fqn]


class JavaTypePageTest(unittest.TestCase):
    def test_type_row_uses_java_identity_and_declaration(self):
        output = extract_api("cellarea-real.md", "cellarea")
        document = output["normalized_document"]["document"]
        self.assertEqual(document["symbol_fqn"], "com.aspose.cells.CellArea")
        self.assertEqual(document["symbol_kind"], "class")
        self.assertEqual(document["canonical_url"], BASE + "/com.aspose.cells/cellarea/")
        (type_row,) = by_fqn(output["symbols"], "com.aspose.cells.CellArea")
        self.assertEqual(type_row["kind"], "class")
        self.assertEqual(type_row["parent_fqn"], "com.aspose.cells")
        self.assertEqual(type_row["signature"], "public final class CellArea implements Comparable")
        self.assertEqual(type_row["payload"]["section_anchor"], "#")
        self.assertEqual(type_row["language"], "java")

    def test_constructors_fields_and_overloads_keep_anchor_signature_and_parent(self):
        output = extract_api("cellarea-real.md", "cellarea")
        (constructor,) = by_fqn(output["symbols"], "com.aspose.cells.CellArea.CellArea")
        self.assertEqual(constructor["kind"], "constructor")
        self.assertEqual(constructor["signature"], "public CellArea()")
        self.assertEqual(constructor["payload"]["section_anchor"], "#CellArea--")
        fields = [s for s in output["symbols"] if s["kind"] == "field"]
        self.assertEqual(
            sorted(s["member_fqn"].rsplit(".", 1)[-1] for s in fields),
            ["EndColumn", "EndRow", "StartColumn", "StartRow"],
        )
        (end_row,) = by_fqn(output["symbols"], "com.aspose.cells.CellArea.EndRow")
        self.assertEqual(end_row["signature"], "public int EndRow")
        self.assertEqual(end_row["payload"]["section_anchor"], "#EndRow")
        rows = by_fqn(output["symbols"], "com.aspose.cells.CellArea.createCellArea")
        self.assertEqual(
            {r["payload"]["section_anchor"] for r in rows},
            {"#createCellArea-int-int-int-int-", "#createCellArea-java.lang.String-java.lang.String-"},
        )
        for row in output["symbols"][1:]:
            self.assertEqual(row["parent_fqn"], "com.aspose.cells.CellArea")
            self.assertEqual(row["canonical_url"], BASE + "/com.aspose.cells/cellarea/")

    def test_inherited_object_methods_are_kept_as_in_other_java_plugins(self):
        output = extract_api("cellarea-real.md", "cellarea")
        self.assertEqual(len(by_fqn(output["symbols"], "com.aspose.cells.CellArea.wait")), 3)

    def test_enum_like_constant_class_exposes_fields(self):
        output = extract_api("saveformat-real.md", "saveformat")
        (pdf,) = by_fqn(output["symbols"], "com.aspose.cells.SaveFormat.PDF")
        self.assertEqual(pdf["kind"], "field")
        self.assertEqual(pdf["signature"], "public static final int PDF")
        self.assertEqual(pdf["parent_fqn"], "com.aspose.cells.SaveFormat")
        self.assertGreater(sum(s["kind"] == "field" for s in output["symbols"]), 40)

    def test_interface(self):
        output = extract_api("iwarningcallback-real.md", "iwarningcallback")
        self.assertEqual(output["normalized_document"]["document"]["symbol_kind"], "interface")
        (method,) = by_fqn(output["symbols"], "com.aspose.cells.IWarningCallback.warning")
        self.assertEqual(method["signature"], "public abstract void warning(WarningInfo warningInfo)")

    def test_gridjs_package_keeps_its_own_identity(self):
        output = extract_api("coworkuserprovider-real.md", "coworkuserprovider", "com.aspose.gridjs")
        document = output["normalized_document"]["document"]
        self.assertEqual(document["symbol_fqn"], "com.aspose.gridjs.CoWorkUserProvider")
        self.assertEqual(document["canonical_url"], BASE + "/com.aspose.gridjs/coworkuserprovider/")
        self.assertTrue(by_fqn(output["symbols"], "com.aspose.gridjs.CoWorkUserProvider.getCurrentUserId"))

    def test_raw_nul_in_upstream_example_is_restored_as_char_literal(self):
        raw = (FIXTURES / "togglebuttonactivexcontrol-real.md").read_text(encoding="utf-8")
        self.assertIn("\x00", raw)  # upstream defect this test guards
        output = extract_api("togglebuttonactivexcontrol-real.md", "togglebuttonactivexcontrol")
        text = "\n".join(c["text"] for c in output["chunk_records"])
        self.assertNotIn("\x00", text)
        self.assertIn("'\\0' != activeXControl.getAccelerator()", text)
        self.assertTrue(
            by_fqn(output["symbols"], "com.aspose.cells.ToggleButtonActiveXControl.getAccelerator")
        )


class JavaChunkTest(unittest.TestCase):
    def test_chunks_cite_their_member_and_never_span_two(self):
        output = extract_api("cellarea-real.md", "cellarea")
        chunks = output["chunk_records"]
        anchors = [c["section_anchor"] for c in chunks]
        self.assertEqual(anchors[0], "#")
        self.assertIn("#EndRow", anchors)
        for chunk in chunks:
            self.assertEqual(chunk["symbol_fqn"], "com.aspose.cells.CellArea")
            self.assertLessEqual(len(chunk["section_path"]), 3)
            if chunk["section_anchor"] == "#EndRow":
                self.assertNotIn("StartColumn", chunk["text"])

    def test_declarations_are_signatures_not_executable_snippets(self):
        output = extract_api("cellarea-real.md", "cellarea")
        for chunk in output["chunk_records"]:
            for snippet in chunk["executable_snippets"]:
                self.assertFalse(snippet["code"].startswith("public "), snippet["code"])
        self.assertTrue(any(c["chunk_type"] == "api_signature" for c in output["chunk_records"]))
        self.assertTrue(any("| Method | Description |" in c["text"] for c in output["chunk_records"]))

    def test_oversized_package_table_is_split_with_header_repeated(self):
        rows = "".join(
            f"| [Type{i}](../com.aspose.cells/type{i}) | Represents spreadsheet feature number {i} "
            "with a long enough description to make the table large. |\n"
            for i in range(600)
        )
        raw = (
            "---\ntitle: com.aspose.cells\nurl: /java/com.aspose.cells/\n---\n"
            "Provides core apis.\n## Classes\n| Class | Description |\n| --- | --- |\n" + rows
        )
        result = run_worker(request("apiref", raw, "english/java/com.aspose.cells/_index.md"))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        chunks = json.loads(result.stdout)["result"]["chunk_records"]
        tables = [c for c in chunks if "| --- | --- |" in c["text"]]
        self.assertGreater(len(tables), 5)
        for chunk in tables:
            self.assertIn("| Class | Description |", chunk["text"])
            self.assertLess(len(chunk["text"]), 8000)
        text = "\n".join(c["text"] for c in tables)
        for i in (0, 299, 599):
            self.assertEqual(text.count(f"[Type{i}]"), 1)


class ScopeAndUrlTest(unittest.TestCase):
    def test_package_and_root_pages_are_namespaces_without_symbols(self):
        for relative, raw in (
            ("english/java/_index.md", "---\ntitle: Aspose.Cells for Java\nurl: /java/\n---\n"
             "## Packages\n| Package | Description |\n| --- | --- |\n"),
            ("english/java/com.aspose.gridweb/_index.md",
             "---\ntitle: com.aspose.gridweb\nurl: /java/com.aspose.gridweb/\n---\n## Classes\n"),
        ):
            with self.subTest(relative=relative):
                result = run_worker(request("apiref", raw, relative))
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                output = json.loads(result.stdout)["result"]
                self.assertEqual(output["symbols"], [])
                self.assertIsNone(output["normalized_document"]["document"]["symbol_fqn"])

    def test_other_platforms_and_products_are_rejected(self):
        relative = "english/java/com.aspose.cells/cellarea/_index.md"
        raw = (FIXTURES / "cellarea-real.md").read_text(encoding="utf-8")
        for override in ({"product_id": "aspose.words"}, {"language": "net"},
                         {"plugin_id": "aspose.cells.net"}):
            with self.subTest(override=override):
                result = run_worker(request("apiref", raw, relative, **override))
                self.assertNotEqual(result.returncode, 0)
        result = run_worker(request("apiref", raw, "english/net/aspose.cells/cellarea/_index.md"))
        self.assertNotEqual(result.returncode, 0)

    def test_canonical_urls(self):
        for kind in ("docs", "apiref"):
            source = MANIFEST["sources"][kind]
            base = source["canonical_base_url"]
            product_root = base.removesuffix("/java")
            cases = [
                ("_index.md", None, base + "/"),
                ("_index.md", "/java/", base + "/"),
                ("_index.md", "/java", base + "/"),
                ("guide/_index.md", "/java/guide/", base + "/guide/"),
                ("guide/_index.md", "/java/guide/?view=x#example", base + "/guide/?view=x#example"),
                # Another platform's root-relative url is mounted under the product site.
                ("guide/_index.md", "/net/guide/", product_root + "/net/guide/"),
                ("guide/_index.md", "/javascript/guide/", product_root + "/javascript/guide/"),
                ("guide/details.md", None, base + "/guide/details/"),
                ("guide/_index.md", "/cells/java/guide/", base + "/guide/"),
                ("guide/_index.md", "guide/#example", base + "/guide/#example"),
                ("guide/_index.md", "https://example.com/x/", "https://example.com/x/"),
                ("guide/_index.md", "//example.com/guide/", None),
                ("guide/_index.md", "javascript:alert(1)", None),
            ]
            for path, override, expected in cases:
                with self.subTest(kind=kind, path=path, override=override):
                    relative = source["prefix"] + "/" + path
                    frontmatter = "title: Guide\n"
                    if override is not None:
                        frontmatter += "url: " + json.dumps(override) + "\n"
                    raw = "---\n" + frontmatter + "---\n# Guide\nUseful content.\n"
                    result = run_worker(request(kind, raw, relative))
                    if expected is None:
                        self.assertNotEqual(result.returncode, 0)
                        self.assertIn("Canonical URL overrides", result.stdout)
                        continue
                    self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                    response = json.loads(result.stdout)["result"]
                    self.assertEqual(
                        response["normalized_document"]["document"]["canonical_url"], expected
                    )
                    for chunk in response["chunk_records"]:
                        self.assertEqual(chunk["canonical_url"], expected)

    def test_minimal_docs_fixture_used_by_deployment_check(self):
        raw = (FIXTURES / "docs.md").read_text(encoding="utf-8")
        result = run_worker(request("docs", raw, MANIFEST["sources"]["docs"]["prefix"] + "/_index.md"))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        output = json.loads(result.stdout)["result"]
        self.assertEqual(
            output["normalized_document"]["document"]["canonical_url"],
            "https://docs.aspose.com/cells/java/guide/",
        )
        self.assertEqual([b["language"] for b in output["page"]["code_blocks"]], ["java"])
        self.assertTrue(output["chunk_records"])


class DiscoveryTest(unittest.TestCase):
    def test_discovery_finds_pages_below_deep_documentation_paths(self):
        # Cells/Java documentation paths reach 220 characters below english/java.
        directory = tempfile.mkdtemp()
        # shutil.rmtree on a plain path fails on Windows beyond MAX_PATH; remove
        # the tree through its extended-length path instead.
        self.addCleanup(shutil.rmtree, os_path(Path(directory)), True)
        if True:
            root = Path(directory)
            deep = "english/java/" + "/".join(
                ["working-with-cells-rows-and-columns-in-apache-poi-and-aspose-cells"] * 3
            )
            target = root / deep
            try:
                # Extended-length paths let the test create the tree on Windows
                # even without LongPathsEnabled; discovery must then find it.
                os.makedirs(os_path(target))
                with open(os_path(target / "_index.md"), "w", encoding="utf-8") as handle:
                    handle.write("# Deep\n")
            except OSError as exc:
                self.skipTest(f"cannot create the long test path here: {exc}")
            (root / "english/java/_index.md").write_text("# Root\n", encoding="utf-8")
            (root / "english/net").mkdir(parents=True)
            (root / "english/net/_index.md").write_text("# Other\n", encoding="utf-8")
            result = run_worker({
                **request("docs", "", "english/java/_index.md"),
                "operation": "discover", "repo_root": str(root), "source_prefix": "english/java",
            })
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            files = json.loads(result.stdout)["result"]["files"]
            self.assertEqual(files, sorted(["english/java/_index.md", deep + "/_index.md"]))


if __name__ == "__main__":
    unittest.main()


class RetrievalProfileTest(unittest.TestCase):
    """Mirrors the engine's RetrievalProfile/RetrievalRule limits (adcs.retrieval.profiles)."""

    def test_profile_fits_engine_model(self):
        import re

        def words(value):
            value = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", value)
            return set(re.findall(r"[a-z0-9]+", value.casefold()))

        profile = json.loads((PLUGIN / "retrieval-profile.json").read_text(encoding="utf-8"))
        self.assertEqual(set(profile), {"schema_version", "profile_id", "version", "product_id",
                                        "language", "rules", "excluded_namespaces"})
        self.assertEqual((profile["product_id"], profile["language"]),
                         (MANIFEST["product_id"], MANIFEST["language"]))
        rules = profile["rules"]
        self.assertLessEqual(len(rules), 32)
        self.assertEqual(len({r["rule_id"] for r in rules}), len(rules))
        allowed = {"rule_id", "all_terms", "any_terms", "any_phrases", "exclude_terms",
                   "preferred_symbols"}
        for rule in rules:
            with self.subTest(rule=rule["rule_id"]):
                self.assertLessEqual(set(rule), allowed)
                self.assertTrue(1 <= len(rule["all_terms"]) <= 12)
                self.assertLessEqual(len(rule.get("any_terms", [])), 12)
                self.assertLessEqual(len(rule.get("exclude_terms", [])), 30)
                self.assertTrue(1 <= len(rule["preferred_symbols"]) <= 4)
                for term in [*rule["all_terms"], *rule.get("any_terms", []),
                             *rule.get("exclude_terms", [])]:
                    self.assertTrue(words(term), term)
                for symbol in rule["preferred_symbols"]:
                    self.assertTrue(symbol.startswith("com.aspose.cells."), symbol)

    def test_web_grid_packages_are_excluded_at_retrieval_as_in_cells_net(self):
        profile = json.loads((PLUGIN / "retrieval-profile.json").read_text(encoding="utf-8"))
        excluded = profile["excluded_namespaces"]
        self.assertEqual(excluded, ["com.aspose.gridweb", "com.aspose.gridjs"])

        def allows(fqn):
            return not any(fqn.casefold() == ns.casefold()
                           or fqn.casefold().startswith(ns.casefold() + ".") for ns in excluded)

        self.assertTrue(allows("com.aspose.cells.Workbook.save"))
        self.assertFalse(allows("com.aspose.gridweb.GridWeb"))
        self.assertFalse(allows("com.aspose.gridjs.Config.setLang"))
        for rule in profile["rules"]:
            for symbol in rule["preferred_symbols"]:
                self.assertTrue(allows(symbol), symbol)

