"""Tests for ForensicsCollectionsEndpoint request construction and materialization."""

from __future__ import annotations

from datetime import UTC, datetime

from mde_client.endpoints.forensics_collections import (
    ForensicsCollectionResults,
    ForensicsCollectionsEndpoint,
    ForensicsCollectionsQuery,
)
from mde_client.schemas import FORENSICS_COLLECTION_SCHEMA


class TestGetAll:
    def test_default_path_and_type(self, make_endpoint) -> None:
        result = make_endpoint(ForensicsCollectionsEndpoint).get_all()
        assert isinstance(result, ForensicsCollectionResults)
        assert result.SCHEMA is FORENSICS_COLLECTION_SCHEMA
        assert result._path == "/api/ForensicsCollectionsV2"
        assert result._method == "GET"
        assert result._params == {}
        assert result._single is False

    def test_query_filters_and_sanitization(self, make_endpoint) -> None:
        query = ForensicsCollectionsQuery(
            deviceId="dev-1",
            status=["Running", "Completed"],
            profileName="O'Malley Profile",
            page_size=250,
        )
        result = make_endpoint(ForensicsCollectionsEndpoint).get_all(query)
        assert result._params["pageSize"] == "250"
        odata_filter = result._params["$filter"]
        assert "deviceId eq 'dev-1'" in odata_filter
        assert "status in ('Running', 'Completed')" in odata_filter
        assert "profileName eq 'O''Malley Profile'" in odata_filter

    def test_materializes_collection_with_nested_artifacts(
        self, make_endpoint, fake_response, monkeypatch
    ) -> None:
        endpoint = make_endpoint(ForensicsCollectionsEndpoint)
        result = endpoint.get_all()
        record = {
            "jobId": "job-123",
            "deviceId": "dev-1",
            "profileId": "prof-1",
            "profileName": "Default Forensics",
            "incidentId": "inc-9",
            "status": "Completed",
            "cancellationReason": None,
            "triggeredBy": "analyst@contoso.com",
            "triggerType": "Manual",
            "createdAt": "2026-12-17T01:00:00Z",
            "completedAt": "2026-12-17T01:15:00Z",
            "artifacts": [
                {
                    "artifactId": "art-1",
                    "artifactTypeId": "registry",
                    "status": "Succeeded",
                    "sizeBytes": 4096,
                    "recordCount": 12,
                    "errorDetails": None,
                }
            ],
        }

        async def fake_arequest(method: str, path: str, **kwargs):
            assert method == "GET"
            assert path == "/api/ForensicsCollectionsV2"
            return fake_response(method, path, {"value": [record]})

        monkeypatch.setattr(endpoint, "_arequest", fake_arequest)

        rows = result.to_dicts()
        assert len(rows) == 1
        assert rows[0]["jobId"] == "job-123"
        assert rows[0]["createdAt"] == datetime(2026, 12, 17, 1, 0, tzinfo=UTC)
        assert rows[0]["artifacts"][0]["sizeBytes"] == 4096
        table = result.to_arrow()
        assert table.schema == FORENSICS_COLLECTION_SCHEMA


class TestGet:
    def test_path_and_single_flag(self, make_endpoint) -> None:
        result = make_endpoint(ForensicsCollectionsEndpoint).get("job-456")
        assert isinstance(result, ForensicsCollectionResults)
        assert result._path == "/api/ForensicsCollectionsV2/job-456"
        assert result._method == "GET"
        assert result._single is True

    def test_materializes_single_record(
        self, make_endpoint, fake_response, monkeypatch
    ) -> None:
        endpoint = make_endpoint(ForensicsCollectionsEndpoint)
        result = endpoint.get("job-456")
        record = {
            "jobId": "job-456",
            "deviceId": "dev-2",
            "status": "Running",
            "createdAt": "2026-12-17T02:00:00Z",
            "artifacts": [],
        }

        def fake_request(method: str, path: str, **kwargs):
            assert method == "GET"
            assert path == "/api/ForensicsCollectionsV2/job-456"
            return fake_response(method, path, record)

        monkeypatch.setattr(endpoint, "_request", fake_request)

        rows = result.to_dicts()
        assert len(rows) == 1
        assert rows[0]["jobId"] == "job-456"
        assert rows[0]["deviceId"] == "dev-2"
        assert rows[0]["artifacts"] == []
