from __future__ import annotations

from typing import TYPE_CHECKING

from ..models.enums import PUBLIC_RECOMMENDATION_EXCEPTION_STATUS
from ..schemas import (
    PUBLIC_RECOMMENDATION_SEVERITY_SUMMARY_DTO_SCHEMA,
    RECOMMENDATION_SCHEMA,
)
from .base import BaseEndpoint, BaseQuery, BaseResults

if TYPE_CHECKING:
    from .machines import MachineReferencesResults
    from .misc import PublicProductDTOResults
    from .vulnerabilities import VulnerabilityDTOResults


class RecommendationQuery(BaseQuery):
    """Query parameters for the /api/recommendations endpoint."""

    id: str | list[str] | None
    productName: str | list[str] | None
    vendor: str | list[str] | None
    recommendedVersion: str | list[str] | None
    recommendationCategory: str | list[str] | None
    subCategory: str | list[str] | None
    severityScore: int | list[int] | None
    remediationType: str | list[str] | None
    recommendedProgram: str | list[str] | None
    recommendedVendor: str | list[str] | None
    status: (
        PUBLIC_RECOMMENDATION_EXCEPTION_STATUS
        | list[PUBLIC_RECOMMENDATION_EXCEPTION_STATUS]
        | None
    )


class RecommendationResults(BaseResults):
    """Results from the /api/recommendations endpoint."""

    SCHEMA = RECOMMENDATION_SCHEMA


class RecommendationSeveritySummaryResults(BaseResults):
    """Results from the /api/recommendations/severitySummary endpoint."""

    SCHEMA = PUBLIC_RECOMMENDATION_SEVERITY_SUMMARY_DTO_SCHEMA


class RecommendationsEndpoint(BaseEndpoint):
    """Endpoint for /api/recommendations."""

    _PATH = "/api/recommendations"

    def get_all(
        self, query: RecommendationQuery | None = None
    ) -> RecommendationResults:
        """Get all recommendations matching the query parameters.

        **Docs:** https://learn.microsoft.com/en-us/defender-endpoint/api/get-all-recommendations
        """
        params = query.to_odata_filters if query else {}
        return RecommendationResults(self, params)

    def get(self, id: str) -> RecommendationResults:
        """Get a single recommendation by ID.

        **Docs:** https://learn.microsoft.com/en-us/defender-endpoint/api/get-recommendation-by-id
        """
        path = f"{self._PATH}/{id}"
        return RecommendationResults(self, {}, path=path)

    def software(self, id: str) -> PublicProductDTOResults:
        """Get software details for a recommendation by ID.

        **Docs:** https://learn.microsoft.com/en-us/defender-endpoint/api/list-recommendation-software
        """
        from .misc import PublicProductDTOResults

        path = f"{self._PATH}/{id}/software"
        return PublicProductDTOResults(self, {}, path=path)

    def machineReferences(self, id: str) -> MachineReferencesResults:
        """Get machine references for a recommendation by ID.

        **Docs:** https://learn.microsoft.com/en-us/defender-endpoint/api/list-recommendation-machine-references
        """
        from .machines import MachineReferencesResults

        path = f"{self._PATH}/{id}/machinereferences"
        return MachineReferencesResults(self, {}, path=path)

    def vulnerabilities(self, id: str) -> VulnerabilityDTOResults:
        """Get vulnerability details for a recommendation by ID.

        **Docs:** https://learn.microsoft.com/en-us/defender-endpoint/api/list-recommendation-vulnerabilities
        """
        from .vulnerabilities import VulnerabilityDTOResults

        path = f"{self._PATH}/{id}/vulnerabilities"
        return VulnerabilityDTOResults(self, {}, path=path)

    def severitySummary(self) -> RecommendationSeveritySummaryResults:
        """Get CVE severity summary counts across security recommendations.

        Returns a lazy `RecommendationSeveritySummaryResults` wrapper for
        `/api/recommendations/severitySummary`.

        **Docs:** Null (undocumented endpoint)
        """
        path = f"{self._PATH}/severitySummary"
        return RecommendationSeveritySummaryResults(self, {}, path=path)
