"""Microsoft Defender for Endpoint forensics collections (v2) endpoint.

This module defines:
- `ForensicsCollectionsQuery`: OData query parameters for filtering
  `/api/ForensicsCollectionsV2` listings.
- `ForensicsCollectionResults`: lazy results wrapper bound to
  `FORENSICS_COLLECTION_SCHEMA`.
- `ForensicsCollectionsEndpoint`: endpoint methods for listing forensics
  collections and fetching a single collection by job ID.

Endpoint methods return lazy `BaseResults` subclasses and defer HTTP requests
until a terminal materialization method is called.
"""

from __future__ import annotations

from datetime import datetime

from ..schemas import FORENSICS_COLLECTION_SCHEMA
from .base import BaseEndpoint, BaseQuery, BaseResults


class ForensicsCollectionsQuery(BaseQuery):
    """Query parameters for the /api/ForensicsCollectionsV2 endpoint.

    All fields are optional — omitted fields are not sent.
    """

    jobId: str | list[str] | None = None
    deviceId: str | list[str] | None = None
    profileId: str | list[str] | None = None
    profileName: str | list[str] | None = None
    incidentId: str | list[str] | None = None
    status: str | list[str] | None = None
    triggeredBy: str | list[str] | None = None
    triggerType: str | list[str] | None = None
    createdAt: datetime | None = None
    completedAt: datetime | None = None


class ForensicsCollectionResults(BaseResults):
    """Results from the /api/ForensicsCollectionsV2 endpoint."""

    SCHEMA = FORENSICS_COLLECTION_SCHEMA


class ForensicsCollectionsEndpoint(BaseEndpoint):
    """Endpoint for `/api/ForensicsCollectionsV2`."""

    _PATH = "/api/ForensicsCollectionsV2"

    def get_all(
        self, query: ForensicsCollectionsQuery | None = None
    ) -> ForensicsCollectionResults:
        """Get all forensics collections matching the optional query parameters.

        Args:
            query: Optional OData filter and pagination parameters.

        Returns:
            Lazy `ForensicsCollectionResults` handle for `/api/ForensicsCollectionsV2`.

        **Docs:** Null (undocumented endpoint)
        """
        params = query.to_odata_filters if query else {}
        return ForensicsCollectionResults(self, params)

    def get(self, collection_id: str) -> ForensicsCollectionResults:
        """Get a single forensics collection by job ID.

        Args:
            collection_id: Forensics collection `jobId` identifier.

        Returns:
            Lazy single-record `ForensicsCollectionResults` handle.

        **Docs:** Null (undocumented endpoint)
        """
        path = f"{self._PATH}/{collection_id}"
        return ForensicsCollectionResults(self, {}, path=path, single=True)
