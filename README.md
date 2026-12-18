# Aspose.Cells for Java extraction plugin

Documentation and API reference extraction for Aspose.Cells for Java, implementing the `adcs.extraction.v1` worker contract. The plugin normalizes Markdown, extracts Java examples and API symbols, produces chunks, and supplies a declarative retrieval profile for the [Aspose Context Engine](https://github.com/aspose-core-mcp/context-engine).

Extraction uses the Python standard library and has no engine or other-plugin runtime dependency. Product identity is `aspose.cells`; API identities are Java packages such as `com.aspose.cells.Workbook.save`.

## Project family

These repositories provide documentation-backed MCP services for Aspose.Cells for Java. The shared engine is maintained under **aspose-core-mcp**; the Cells/Java components are maintained under **aspose-cells-mcp**.

| Repository | Responsibility |
| --- | --- |
| [context-engine](https://github.com/aspose-core-mcp/context-engine) | Shared documentation ingestion, indexing, retrieval, and MCP infrastructure |
| [java-plugin](https://github.com/aspose-cells-mcp/java-plugin) **(this repository)** | Aspose.Cells for Java documentation/API extraction and retrieval profile |
| [java-server](https://github.com/aspose-cells-mcp/java-server) | Deployment helpers that combine pinned engine and plugin versions |

## Quick start

Requires Python 3.12 or newer. From this repository root:

```sh
python3.12 -m venv .venv
PYTHONPATH=src .venv/bin/python -m unittest discover -s tests -v
.venv/bin/python -I worker.py < examples/extract-request.json
```

The example runs offline against inline Markdown (the real `CellArea` reference page) and prints one JSON response with a normalized document, chunks, and Java API symbols. See the [worker contract](docs/worker-contract.md) for discovery and extraction requests.

Use a source checkout for deployment: the manifest, retrieval profile, and prepared Gist cache are not included in the Python wheel. An installed package exposes `adcs-cells-java-extract` and `python -I -m adcs_cells_java.worker`.

## Prepare and ingest content

1. Follow [source preparation](docs/source-preparation.md) to clone the documentation and API repositories and prepare referenced Gist examples.
2. Register the plugin with the engine using the [integration guide](docs/engine-integration.md).
3. Validate extraction, configure runtime stores, and publish indexed content explicitly.

The plugin does not launch an MCP server or publish data on its own. Source configuration is authoritative in `plugin.json`; citations use `docs.aspose.com/cells/java` and `reference.aspose.com/cells/java`.

## Java specifics

- One API page per type: one type row plus one row per constructor, method or field overload with its own anchor and signature. Chunks carry the member anchor and never span two members.
- The reference covers three packages: `com.aspose.cells` (spreadsheet API), `com.aspose.gridweb` and `com.aspose.gridjs` (web grid components). The web grid packages are extracted but excluded at retrieval time, as the Cells/.NET plugin excludes its grid and LowCode namespaces. Enum-like constant classes (`SaveFormat`) expose their constants as fields. Inherited `java.lang.Object` members are kept, as in the other Java plugins.
- Tables larger than one chunk (the 838-type package page, GridWeb member tables) are split into row batches that repeat the header.
- Two upstream pages contain a raw NUL byte where the Java source has `'\0'`; the literal is restored.
- Cells documentation theme markup is resolved: `{{< app/cells/assistant >}}` is dropped, `{{< emoticons/tick >}}` / `cross` become ✓ / ✗, and `alert`, `highlight` and `tabs` are handled.
- Front-matter URLs are product-less (`/java/...`) and resolve under the configured base. A url naming another platform (`/net/...`) is cited where the site publishes it (`/cells/net/...`) with a `FRONT_MATTER_URL_OTHER_PLATFORM` warning.
- Documentation paths exceed the Windows path limit; discovery and Gist preparation use extended-length paths.

See [extraction notes](docs/extraction-notes.md) for details and handled upstream defects.

## Validation

GitHub Actions runs the offline regression suite and extraction example on Linux and Windows with Python 3.12 and 3.13. See [CONTRIBUTING.md](CONTRIBUTING.md) for local checks.

The [extraction notes](docs/extraction-notes.md) record the full-source audits: 26.11 on Windows with the real Gist cache (1,055 documentation pages, 978 API pages, no errors) and 26.12 (1,059 documentation pages, 992 API pages, 32,743 symbols, no errors). It does not establish deployed retrieval quality. Rerun the audit against prepared sources as described in the source preparation guide.

## License and provenance

[MIT License](LICENSE). Derived from the TeX/Java extraction plugin (itself derived from the Words/Java plugin, originally the MIT-licensed ADCS pilot), with the original copyright notice preserved. Fixture origins and revisions are documented in [tests/fixtures/README.md](tests/fixtures/README.md).
