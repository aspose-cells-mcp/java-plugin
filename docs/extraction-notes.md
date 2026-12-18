# Aspose.Cells for Java extractor: notes

This package owns discovery, documentation and API Reference extraction,
normalization, semantic chunking and structured API symbol extraction for
**Aspose.Cells for Java** (`plugin_id: aspose.cells.java`, `language: java`). It
started as a copy of the TeX/Java plugin (`aspose-tex-mcp/java-plugin`
`78382fc`) and was adapted for the Cells corpus. Launcher: `python -I worker.py`;
installed package: `python -I -m adcs_cells_java.worker`.

## Source repositories

| Source | Repository | Branch | Prefix | Canonical base |
| --- | --- | --- | --- | --- |
| docs | `aspose-cells-mcp/docs` | `master` | `english/java` | `https://docs.aspose.com/cells/java` |
| apiref | `aspose-cells-mcp/reference` | `main` | `english/java` | `https://reference.aspose.com/cells/java` |

- **Docs:** revision `efcf334da` (11 December 2026, "release Aspose.Cells for
  Java v26.12"). 1,059 pages: developer guide 621, plugins (legacy
  Jython/PHP/Python/Ruby bridges, Eclipse/IntelliJ/Struts) 183, getting started
  119, UI components (GridJs 95, GridWeb 17) 113, showcases 11, FAQ 8, other 3.
- **API Reference:** revision `663d53b` (11 December 2026). The `english/java`
  tree was regenerated for Aspose.Cells for Java 26.12 on 10 December 2026
  (`a5dfd15b`). The plugin was first built against 26.11 (`0c59774`); 26.12
  needed no extraction change.

## Java API Reference model

Same model as Words/Java and TeX/Java: one page per type under
`english/java/<package>/<type>/_index.md`; one type row (kind from the leading
declaration) plus one row per constructor, method or field overload with its
own anchor (`#createCellArea-int-int-int-int-`) and signature. Chunks never span
two members. Package and root pages are namespace documents without symbols.

Corpus at `663d53b` (26.12): 3 packages, 992 pages, 988 types (964 classes,
24 interfaces), 288 constructors, 27,871 methods, 3,596 fields; 32,743 symbol
rows (26.11: 978 pages, 32,233 symbols). Enum-like constant classes (`SaveFormat`, `FileFormatType`) are final
classes whose constants are fields. 8,574 method rows are inherited
`java.lang.Object` members; they are kept, as in the other Java plugins.

| Package | Symbols |
| --- | --- |
| `com.aspose.cells` | 28,182 |
| `com.aspose.gridweb` | 3,675 (excluded at retrieval) |
| `com.aspose.gridjs` | 886 (excluded at retrieval) |

### Cells-specific handling

- **Oversized tables.** The package page `com.aspose.cells/_index.md` lists 838
  types in one table (146 KB), and several GridWeb types have member tables of
  about 33 KB. `chunking._split_oversized_table` splits a table unit larger than
  the chunk budget into row batches, repeating the header row; the section
  anchor is unchanged. The package page now yields 27 chunks instead of one
  99.5 KB chunk.
- **NUL bytes.** `togglebuttonactivexcontrol` and `radiobuttonactivexcontrol`
  contain a raw NUL in example code where the Java source has the char literal
  `'\0'` (tools treat the files as binary). The worker restores `'\0'` before
  parsing.

## Documentation

- Front-matter `url` values are product-less (`/java/...`) and resolve under the
  configured base, giving `https://docs.aspose.com/cells/java/...`.
- Theme markup is resolved before parsing (`docs_extractor.theme_markup`):
  - `{{< app/cells/assistant language="java" >}}` (741 pages) is the site's AI
    assistant widget and is dropped;
  - `{{< emoticons/tick >}}` (162) and `{{< emoticons/cross >}}` (4) become `✓`
    and `✗`;
  - `{{% alert %}}` (666) and `tabs`/`tab` are supported container shortcodes;
  - `{{< highlight <lang> >}}` (651) becomes a fenced block. `csharp` blocks that
    are evidently Java are relabelled `java`; genuine C# keeps its label.
- Examples come from Gists: 907 embeds of 888 distinct files from
  `aspose-cells-gists`; 905 embeds point to Gist
  `5876dc77e47649b66bdb5deefb4b5639` (840 `.java`, 61 `.jsp`, 4 `.kt` files),
  2 to `88c9872508ec3150c552eb5155edf06e`. Preparation clones each Gist once
  without a working tree. When a documented file name is absent from a Gist
  revision, a verified alias in `gist_examples.FILENAME_ALIASES` is used and
  recorded as `source_filename`, as in the Cells/.NET plugin; a cached
  unavailable entry is retried once an alias exists, without re-pinning the
  other examples. `scripts/find_gist_aliases.py` lists candidate spellings for
  the unavailable entries of a prepared cache; each alias was checked by
  reading the file (18 December 2026):
  - `RenderUnicodeSupplementaryCharacterToPDF-1.java` →
    `RenderUnicodeSupplimentaryCharacterToPDF-1.java` (misspelled upstream);
  - `rows_columns-HidingRowsandColumns-…` and `rows_columns-UnhidingRowsandColumns-…`
    → `rows_cloumns-…` (misspelled folder; `hideRow`/`hideColumn`,
    `unhideRow`/`unhideColumn`);
  - `AddNamedRangeWithWorksheetScope-AddNamedRangeWithWorksheetScope.java` →
    `AddNamedRangeWithWorksheetScope-AddNamedRangeWithWorkbookScope.java`
    (its code sets the worksheet-scoped name `Sheet1!local`; the comment is
    copied from the workbook-scope example, which sets `workbookScope`).

  Three references have no counterpart and stay unavailable:
  `ReadThreadedCommentCreatedTime-1.java` (no similar file),
  `Examples-java-HTML-DisableCss-1.java` (only the C# `.cs` version exists) and
  `Examples-Java-HTML-·java` (malformed name).
- Remaining `{{` in chunk text is genuine smart-marker or template syntax
  (`{{user.orders[0].price}}`), not Hugo markup.
- Documentation paths reach 220 characters below `english/java`. On Windows,
  discovery and Gist preparation use extended-length paths (`paths.py`), so
  they work without `LongPathsEnabled`.

### Upstream defects (reported, not changed)

- `UI-Components/aspose-cells-gridjs/basics` declares `url: /net/...` (the page
  is the .NET GridJs text) and
  `plugins/aspose-cells-java-for-php/.../working-with-worksheets-in-php`
  declares `url: /php/...`. They are cited where the site publishes them
  (`/cells/net/...`, `/cells/php/...`) with `FRONT_MATTER_URL_OTHER_PLATFORM`.
- `developer-guide/workbook-conversions/json` has no `url`; its URL is derived
  from the path.
- `developer-guide/workbook-conversions/html/enable-css-custom-properties-while-saving-to-html`
  references Gist file `Examples-Java-HTML-·java` (malformed name).
- `UI-Components/aspose-cells-gridjs/how-to-use-json-cache-feature` has
  `ai_search_scope: cells_net`.
- Two shapes pages end with a stray code fence (`UNCLOSED_CODE_FENCE`).
- 35 GridJs pages use nested YAML `aliases:` lists
  (`YAML_FRONT_MATTER_UNSUPPORTED_LINE`); aliases are not used for citations.
- 115 `csharp` highlight blocks on Java pages, mainly
  `migrating-from-earlier-versions-of-aspose-cells`.

## Retrieval profile (serving only)

`retrieval-profile.json` 1.0.0 excludes `com.aspose.gridweb` and
`com.aspose.gridjs` (with their child packages) at retrieval time, matching the
Cells/.NET plugin, which excludes `Aspose.Cells.GridWeb`, `Aspose.Cells.GridJs`,
`Aspose.Cells.GridDesktop` and `Aspose.Cells.LowCode`. Extraction keeps these
APIs. The Java reference has no GridDesktop or LowCode package.

It has 31 query rules covering conversion to PDF, HTML, images (PNG), CSV/text
and JSON; open/load/save/create; formulas and calculation; charts; pivot
tables; conditional formatting; smart markers; data import/export; styles and
fonts; protection and passwords; data validation; autofit and row/column
insert/delete; tables and filters. Rules fit the engine model (at least one
`all_terms` entry, at most 4 preferred symbols; checked by
`RetrievalProfileTest`). Every preferred symbol exists in the 26.12 reference
and none is excluded.

## Verification (9 December 2026)

Unit tests: 29 pass (`python -m unittest discover -s tests`) on Linux and
Windows 11 (Python 3.13). `scripts/audit_sources.py` on Windows with the real
Gist cache (888 references: 881 downloaded, 7 unavailable upstream):

| Source | Revision | Pages | Errors | Chunks | Symbols |
| --- | --- | --- | --- | --- | --- |
| docs `english/java` | `5174c384` | 1,055 | 0 | 1,796 | 0 |
| apiref `english/java` | `0c59774b` (26.11) | 978 | 0 | 32,774 | 32,233 |

Docs warnings: `YAML_FRONT_MATTER_UNSUPPORTED_LINE` 35,
`GIST_EXAMPLE_UNAVAILABLE` 7, `FRONT_MATTER_URL_OTHER_PLATFORM` 2,
`UNCLOSED_CODE_FENCE` 2. API warnings: none.

Gist files referenced by the documentation but absent from the pinned Gist
revisions (pages still extract, with a warning):

- `5876dc77…/Examples-src-AsposeCellsExamples-Worksheets-ReadThreadedCommentCreatedTime-1.java`
- `5876dc77…/Examples-src-main-java-com-aspose-cells-examples-articles-AddNamedRangeWithWorksheetScope-AddNamedRangeWithWorksheetScope.java`
- `5876dc77…/Examples-src-main-java-com-aspose-cells-examples-files-utility-RenderUnicodeSupplementaryCharacterToPDF-1.java`
- `5876dc77…/Examples-src-main-java-com-aspose-cells-examples-rows_columns-HidingRowsandColumns-HidingRowsandColumns.java`
- `5876dc77…/Examples-src-main-java-com-aspose-cells-examples-rows_columns-UnhidingRowsandColumns-UnhidingRowsandColumns.java`
- `88c98725…/Examples-Java-HTML-·java` (malformed name)
- `88c98725…/Examples-java-HTML-DisableCss-1.java`

### Re-check against 26.12 (18 December 2026)

Linux, Python 3.13, placeholder Gist cache (888 references; real cache to be
rebuilt): docs `efcf334da` 1,059 pages, 0 errors, 1,614 chunks; apiref
`663d53b` 992 pages, 0 errors, 33,293 chunks, 32,743 symbols. Warnings
unchanged (nested-YAML aliases 35, other-platform url 2, unclosed fence 2). New
pages: map-chart colour scale (`MapChartColorScale`, `MapChartColorStop`,
`MapChartColorType`, how-to page), `HeaderFooterType`, GridJs SSRM and AI chat
types and three GridJs user guides. 31 unit tests pass.

