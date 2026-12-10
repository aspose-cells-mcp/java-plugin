# Source preparation

`plugin.json` defines repository URLs, branches, prefixes, and layout metadata. Source paths are relative to the ingestion workspace. Use this checkout as the workspace for the commands below. If deploying [java-server](https://github.com/aspose-cells-mcp/java-server), follow its [ingestion guide](https://github.com/aspose-cells-mcp/java-server/blob/main/docs/ingestion.md) instead: source repositories go under `engine/`, while the Gist cache stays beside the plugin under `plugins/cells-java/sources/`.

```sh
mkdir -p sources
git clone -c core.longpaths=true --filter=blob:none --sparse --branch master https://github.com/aspose-cells-mcp/docs.git sources/documentation
git -C sources/documentation sparse-checkout set english/java
git clone --filter=blob:none --sparse --branch main https://github.com/aspose-cells-mcp/reference.git sources/api-reference
git -C sources/api-reference sparse-checkout set english/java
```

For existing source checkouts, update their remotes before synchronization:

```sh
git -C sources/documentation remote set-url origin https://github.com/aspose-cells-mcp/docs.git
git -C sources/api-reference remote set-url origin https://github.com/aspose-cells-mcp/reference.git
```

A URL change does not refresh published indexes; synchronize sources and run ingestion/publication to update indexed content.

## Prepare Gist examples

After creating the virtual environment from the README:

```sh
PYTHONPATH=src .venv/bin/python -m adcs_cells_java.gist_examples --source-root sources/documentation/english/java --cache sources/gist-examples.json
```

This explicit network step fetches referenced public Gist files and records pinned revisions and checksums. Files missing upstream are recorded as `unavailable` and their pages extract with a `GIST_EXAMPLE_UNAVAILABLE` warning. Existing valid entries remain pinned unless `--refresh` is requested. Extraction is offline and fails explicitly if a required cache entry is missing or invalid. Keep the default cache location. Do not prepare the cache concurrently.

Cells/Java documentation paths reach 220 characters below `english/java`. On Windows, clone with `core.longpaths=true` (as above). Discovery and Gist preparation use extended-length paths, so the plugin itself does not need `LongPathsEnabled`; other tools may (Windows PowerShell 5.1 `Get-ChildItem` cannot list these paths). A short checkout directory (for example `C:\src\java-plugin`) still helps.

The documentation references 888 Gist files, almost all in Gist `5876dc77e47649b66bdb5deefb4b5639`; the first preparation clones it once (no working tree).

## Validate the full sources

```sh
.venv/bin/python scripts/audit_sources.py --docs-root sources/documentation --api-root sources/api-reference --output reports/source-audit.json
```

The audit checks extraction and records source revisions, counts, warnings, and errors. It does not publish data or test an MCP deployment.

## Reproducibility

Record each checkout's `git rev-parse HEAD` and verify `git status --short` is clean before ingestion. Preserve the Gist cache with ingestion records because source revisions alone do not pin external examples. Source corpora, caches, and generated output are excluded from Git.
