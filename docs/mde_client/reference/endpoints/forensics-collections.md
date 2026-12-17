# `client.forensics_collections`

List and retrieve forensics collection (v2) jobs and their collected artifact summaries.

## Property

`client.forensics_collections`

## Methods

- `get_all(query: ForensicsCollectionsQuery | None = None) -> ForensicsCollectionResults`: list forensics collections with optional OData filtering.
- `get(collection_id: str) -> ForensicsCollectionResults`: fetch a single forensics collection by `jobId`.

## Notes

- Targets the top-level `/api/ForensicsCollectionsV2` OData entity set, which is modeled separately from `/api/machineactions`.
- `get()` uses `single=True` and normalizes the single-object response to a one-row table/list when materialized.
- Results bind `FORENSICS_COLLECTION_SCHEMA`, including nested `artifacts` (`FORENSICS_ARTIFACT_TYPE`).

## API

::: mde_client.endpoints.forensics_collections
    options:
      heading_level: 3
      show_bases: false
      show_root_heading: false
      show_root_toc_entry: false
      members_order: source
