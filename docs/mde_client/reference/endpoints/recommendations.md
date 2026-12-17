# `client.recommendations`

Access recommendation records and recommendation-related entities.

## Property

`client.recommendations`

## Methods

- `get_all(query: RecommendationQuery | None = None) -> RecommendationResults`: list recommendations.
- `get(id: str) -> RecommendationResults`: fetch one recommendation by ID.
- `software(id: str) -> PublicProductDTOResults`: fetch software related to a recommendation.
- `machineReferences(id: str) -> MachineReferencesResults`: fetch machine references for a recommendation.
- `vulnerabilities(id: str) -> VulnerabilityDTOResults`: fetch vulnerabilities related to a recommendation.
- `severitySummary() -> RecommendationSeveritySummaryResults`: fetch CVE severity summary counts across recommendations.

## Notes

- The method names `machineReferences` and `severitySummary` use camelCase because they follow the current package surface.

## API

::: mde_client.endpoints.recommendations
    options:
      heading_level: 3
      show_bases: false
      show_root_heading: false
      show_root_toc_entry: false
      members_order: source
