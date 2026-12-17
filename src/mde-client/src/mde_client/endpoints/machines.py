"""Microsoft Defender for Endpoint machines endpoint models and client surface.

This module defines:
- `MachinesQuery`: an OData-style query model for filtering machine listings.
- `*Results` wrappers: lazy result containers bound to Arrow schemas.
- `MachinesEndpoint`: endpoint methods for machine retrieval and related resources,
  including logon users, alerts, software, vulnerabilities, recommendations,
  missing KBs, and lookup helpers (`findbyip`, `tag`).

Endpoint methods return lazy `BaseResults` subclasses and do not issue HTTP
requests until a terminal materialization method is called.

**Docs:** https://learn.microsoft.com/en-us/defender-endpoint/api/machine
"""

from __future__ import annotations

import logging
from datetime import UTC, datetime
from typing import TYPE_CHECKING

from pydantic import Field

from ..models.action_payloads import (
    AddOrRemoveTagForMultipleMachinesPayload,
    CollectForensicsV2Payload,
    CollectInvestigationPackagePayload,
    InitiateInvestigationPayload,
    IsolatePayload,
    LogsCollectionPayload,
    OffBoardPayload,
    RestrictCodeExecutionPayload,
    RunAntiVirusScanPayload,
    RunCustomPlaybookPayload,
    RunLiveResponsePayload,
    SetDeviceValuePayload,
    SetExclusionPayload,
    StartInvestigationPayload,
    StopAndQuarantineFilePayload,
    TagsPayload,
    UnisolatePayload,
    UnrestrictCodeExecutionPayload,
)
from ..models.enums import (
    DEVICE_VALUE,
    EXPOSURE_LEVEL,
    MACHINE_HEALTH_STATUS,
    ONBOARDING_STATUS,
    RISK_SCORE,
)
from ..schemas import (
    ASSET_BASELINE_ASSESSMENT_SCHEMA,
    DLP_MACHINE_SCHEMA,
    MACHINE_SCHEMA,
    PUBLIC_ASSET_DTO_SCHEMA,
)
from .alerts import AlertsResults
from .base import BaseEndpoint, BaseQuery, BaseResults

if TYPE_CHECKING:
    from httpx import Response

    from .browserExtension import BrowserExtensionResults
    from .certificateInventory import CertificateInventoryResults
    from .deviceAvHealth import DeviceAVHealthResults
    from .firmware import AssetHardwareFirmwareResults, FirmwareResults
    from .forensics_collections import ForensicsCollectionResults
    from .investigations import InvestigationResults
    from .machineActions import ActionAvailabilityStatusResults, MachineActionsResults
    from .misc import ProductDTOResults
    from .recommendations import RecommendationResults
    from .securityBaseline import AssetConfigurationResults
    from .software import (
        AssetNonCPESoftwareResults,
        AssetSoftwareResults,
        SoftwareResults,
    )
    from .users import UserResults
    from .vulnerabilities import (
        AssetVulnerabilityResults,
        DeltaAssetVulnerabilityResults,
        VulnerabilityDTOResults,
    )

log = logging.getLogger(__name__)


class MachinesQuery(BaseQuery):
    """Query parameters for the /api/machines endpoint.

    All fields are optional — omitted fields are simply not sent.
    Pydantic enforces the constraints (ge/le) at construction time,
    so invalid values are caught before hitting the wire.

    Example:
    ```python
    query = MachinesQuery(healthStatus="Active", pageSize=500)
    query = MachinesQuery(exposureLevel=["Medium", "High"], pageSize=500)
    ```
    """

    computerDnsName: str | list[str] | None = None
    id: str | list[str] | None = None
    version: str | list[str] | None = None
    deviceValue: DEVICE_VALUE | list[DEVICE_VALUE] | None = None
    aadDeviceId: str | list[str] | None = None
    machineTags: str | list[str] | None = None
    lastSeen: datetime | None = None
    exposureLevel: EXPOSURE_LEVEL | list[EXPOSURE_LEVEL] | None = None
    onboardingStatus: ONBOARDING_STATUS | list[ONBOARDING_STATUS] | None = None
    lastIpAddress: str | list[str] | None = None
    healthStatus: MACHINE_HEALTH_STATUS | list[MACHINE_HEALTH_STATUS] | None = None
    osPlatform: str | list[str] | None = None
    riskScore: RISK_SCORE | list[RISK_SCORE] | None = None
    rbacGroupId: str | list[str] | None = None


class MachinesExportQuery(BaseQuery):
    """Query parameters for machines export endpoints.

    See `MachinesEndpoint._baselineComplianceAssessmentExport` for an example of usage.
    """

    page_size: int | None = Field(default=50_000, ge=1, le=200_000)


class AssetBaselineAssessmentResults(BaseResults):
    """Results from the /api/machines/{id}/BaselineComplianceAssessmentByMachine endpoint."""

    SCHEMA = ASSET_BASELINE_ASSESSMENT_SCHEMA


class MachineReferencesResults(BaseResults):
    """Results from the /api/recommendations/{id}/machinereferences endpoint."""

    SCHEMA = PUBLIC_ASSET_DTO_SCHEMA


class MachineResults(BaseResults):
    """Results from the /api/machines endpoint."""

    SCHEMA = MACHINE_SCHEMA


class DlpMachineResults(BaseResults):
    """Results from the /api/machines/dlp endpoint."""

    SCHEMA = DLP_MACHINE_SCHEMA


class MachinesEndpoint(BaseEndpoint):
    """Client for the /api/machines endpoint.
    This is not intended to be used directly. Instead, used through MDEClient.machines.

    Returns a lazy ``MachineResults`` handle, no HTTP request is issued
        until a terminal method is called::

            results = client.machines.get_all(query)
            records = results.to_json()      # list[dict]
            table   = results.to_arrow()     # pa.Table  (requires [arrow])
            df      = results.to_polars()    # DataFrame (requires [polars])

        **Call ``results.refresh()`` to discard cached data and re-fetch.**
    """

    _PATH = "/api/machines"

    def get_all(self, query: MachinesQuery | None = None) -> MachineResults:
        """Get all machines, with optional filtering.

        **Docs:** https://learn.microsoft.com/en-us/defender-endpoint/api/get-machines
        """
        params = query.to_odata_filters if query else {}
        return MachineResults(self, params)

    def bigPageSize(self) -> MachineResults:
        """Get all machines with a big page size, with optional filtering.

        This method is identical to `get_all` but sets the page size to 200,000 (the maximum allowed) to reduce the number of requests needed for larger data sets.

        **Docs:** https://learn.microsoft.com/en-us/defender-endpoint/api/get-machines
        """
        path = f"{self._PATH}/bigPageSize"
        return MachineResults(self, {}, path=path)

    def get(self, id: str) -> MachineResults:
        """Get machine by ID

        **Docs:** https://learn.microsoft.com/en-us/defender-endpoint/api/get-machine-by-id
        """
        path = f"{self._PATH}/{id}"
        return MachineResults(self, {}, path=path, single=True)

    def logonusers(self, id: str) -> UserResults:
        """Get machine logon users for a machine

        **Docs:** https://learn.microsoft.com/en-us/defender-endpoint/api/get-machine-log-on-users
        """
        from .users import UserResults

        path = f"{self._PATH}/{id}/logonusers"
        return UserResults(self, {}, path=path)

    def alerts(self, id: str) -> AlertsResults:
        """Get machine related alerts

        **Docs:** https://learn.microsoft.com/en-us/defender-endpoint/api/get-machine-related-alerts
        """
        from .alerts import AlertsResults

        path = f"{self._PATH}/{id}/alerts"
        return AlertsResults(self, {}, path=path)

    def software(self, id: str) -> SoftwareResults:
        """Get installed software

        **Docs:** https://learn.microsoft.com/en-us/defender-endpoint/api/get-installed-software
        """
        from .software import SoftwareResults

        path = f"{self._PATH}/{id}/software"
        return SoftwareResults(self, {}, path=path)

    def vulnerabilities(self, id: str) -> VulnerabilityDTOResults:
        """Get discovered vulnerabilities for a machine.

        **Docs:** https://learn.microsoft.com/en-us/defender-endpoint/api/get-discovered-vulnerabilities
        """
        from .vulnerabilities import VulnerabilityDTOResults

        path = f"{self._PATH}/{id}/vulnerabilities"
        return VulnerabilityDTOResults(self, {}, path=path)

    def recommendations(self, id: str) -> RecommendationResults:
        """Get security recommendations for a machine.

        **Docs:** https://learn.microsoft.com/en-us/defender-endpoint/api/get-security-recommendations
        """
        from .recommendations import RecommendationResults

        path = f"{self._PATH}/{id}/recommendations"
        return RecommendationResults(self, {}, path=path)

    def getmissingkbs(self, id: str) -> ProductDTOResults:
        """Get missing KBs by device ID

        **Docs:** https://learn.microsoft.com/en-us/defender-endpoint/api/get-missing-kbs-machine
        """
        from .misc import ProductDTOResults

        path = f"{self._PATH}/{id}/getmissingkbs"
        return ProductDTOResults(self, {}, path=path)

    def findbyip(self, ip: str, timestamp: datetime | str) -> MachineResults:
        """Find devices by internal IP

        **Docs:** https://learn.microsoft.com/en-us/defender-endpoint/api/find-machines-by-ip

        Args:
            ip(str): The internal IP address to search for.
            timestamp(datetime | str): UTC ISO 8601 timestamp to search for.
        """
        timestamp_value = (
            datetime.fromisoformat(timestamp)
            if isinstance(timestamp, str)
            else timestamp
        )
        timestamp_utc = (
            timestamp_value.astimezone(UTC)
            if timestamp_value.tzinfo is not None
            else timestamp_value.replace(tzinfo=UTC)
        )
        timestamp_iso = timestamp_utc.isoformat().replace("+00:00", "Z")
        payload = f"(ip='{ip}',timestamp={timestamp_iso})"
        path = f"{self._PATH}/findbyip"
        path = path + payload
        return MachineResults(self, {}, path=path)

    def tags(self, id: str, payload: TagsPayload) -> Response:
        """Get tags for a machine

        **Note:** Unknown results for this endpoint and will return httpx.Response object directly.
        If you figure out what schema it returns, please log an issue or submit a PR to update the return type and parse the response accordingly.
        You also need to have this enabled on your tenant for it to work

        **Docs:** Null (undocumented endpoint)
        """
        path = f"{self._PATH}/{id}/tags"
        return self._request(
            method="POST",
            path=path,
            request_kwargs={"json": payload.model_dump()},
        )

    def findbytag(self, tag: str, useStartsWithFilter: bool = False) -> MachineResults:
        """Find devices by tag API

        **Docs:** https://learn.microsoft.com/en-us/defender-endpoint/api/find-machines-by-tag

        Args:
            tag(str): The tag to search for. Can be a full tag or a prefix if useStartsWithFilter is true.
            useStartsWithFilter(bool): Whether to use startswith filter or exact match. Default is false (exact match).
        """
        path = f"{self._PATH}/findbytag"
        params = {
            "tag": tag,
            "useStartsWithFilter": str(useStartsWithFilter).lower(),
        }
        return MachineResults(self, params, path=path)

    def unTaggedMachines(self) -> MachineResults:
        """Get untagged machines

        **Docs:** Null (undocumented endpoint)
        """
        path = f"{self._PATH}/unTaggedMachines"
        return MachineResults(self, {}, path=path)

    def addOrRemoveTagForMultipleMachines(
        self, payload: AddOrRemoveTagForMultipleMachinesPayload
    ) -> MachineResults:
        """Add or remove a tag for multiple machines

        **Docs:** Null (undocumented endpoint)
        """
        path = f"{self._PATH}/addOrRemoveTagForMultipleMachines"
        return MachineResults(
            self,
            {},
            path=path,
            method="POST",
            request_kwargs={"json": payload.model_dump()},
        )

    def dlp(self) -> DlpMachineResults:
        """Get Data Loss Prevention (DLP) events for a machine.

        **Docs:** Null (undocumented endpoint)
        """
        path = f"{self._PATH}/dlp"
        return DlpMachineResults(self, {}, path=path)

    def logsCollection(self, id: str, payload: LogsCollectionPayload) -> Response:
        """Get logs collection for a machine.

        **Note:** Unknown results for this endpoint and will return httpx.Response object directly.
        If you figure out what schema it returns, please log an issue or submit a PR to update the return type and parse the response accordingly.
        You also need to have this enabled on your tenant for it to work

        **Docs:** Null (undocumented endpoint)
        """
        path = f"{self._PATH}/{id}/logsCollection"
        return self._request(
            method="POST",
            path=path,
            request_kwargs={"json": payload.model_dump()},
        )

    def runCustomPlaybook(self, id: str, payload: RunCustomPlaybookPayload) -> Response:
        """Run a custom playbook on a machine.

        Note: The response schema for this endpoint is currently unknown. This method will return the raw httpx.Response object.
        If you have information on the response schema, please log an issue or submit a PR to update the return type and parse the response accordingly.

        **Docs:** Null (undocumented endpoint)
        """
        path = f"{self._PATH}/{id}/runCustomPlaybook"
        return self._request(
            method="POST",
            path=path,
            request_kwargs={"json": payload.model_dump()},
        )

    def setDeviceValue(self, id: str, payload: SetDeviceValuePayload) -> Response:
        """Set device value for a machine.

        Note: The response schema for this endpoint is currently unknown. This method will return the raw httpx.Response object.
        If you have information on the response schema, please log an issue or submit a PR to update the return type and parse the response accordingly.

        **Docs:** Null (undocumented endpoint)
        """
        path = f"{self._PATH}/{id}/setDeviceValue"
        return self._request(
            method="POST",
            path=path,
            request_kwargs={"json": payload.model_dump()},
        )

    def setExclusion(self, id: str, payload: SetExclusionPayload) -> Response:
        """Set exclusion for a machine.

        Note: The response schema for this endpoint is currently unknown. This method will return the raw httpx.Response object.
        If you have information on the response schema, please log an issue or submit a PR to update the return type and parse the response accordingly.

        **Docs:** Null (undocumented endpoint)
        """
        path = f"{self._PATH}/{id}/setExclusion"
        return self._request(
            method="POST",
            path=path,
            request_kwargs={"json": payload.model_dump()},
        )

    def collect_forensics_v2(
        self, machine_id: str, payload: CollectForensicsV2Payload
    ) -> ForensicsCollectionResults:
        """Start a forensics collection (v2) job on a machine.

        Args:
            machine_id: Defender machine ID.
            payload: Request body specifying the collection comment.

        Returns:
            Lazy single-record `ForensicsCollectionResults` handle for the
            created `ForensicsCollection` job.

        **Docs:** Null (undocumented endpoint)
        """
        from .forensics_collections import ForensicsCollectionResults

        path = f"{self._PATH}/{machine_id}/CollectForensicsV2"
        return ForensicsCollectionResults(
            self,
            {},
            path=path,
            single=True,
            method="POST",
            request_kwargs={"json": payload.model_dump(exclude_none=True)},
        )

    # === Browser Extension related endpoints ===
    # Browser Extension endpoints are on the MachinesEndpoint, intended to use the browserExtensions() method to access, but we can also expose them here if needed.
    def _browserExtensionsInventoryByMachine(self) -> BrowserExtensionResults:
        """Get browser extensions for a machine.

        **Docs:**
            - https://learn.microsoft.com/en-us/defender-endpoint/api/get-assessment-browser-extensions
            - https://learn.microsoft.com/en-us/defender-endpoint/api/get-assessment-browser-extensions#1-export-browser-extensions-assessment-json-response
        """
        from .browserExtension import BrowserExtensionResults

        path = f"{self._PATH}/BrowserExtensionsInventoryByMachine"
        return BrowserExtensionResults(self, {}, path=path)

    def _browserextensionsinventoryExport(self) -> BrowserExtensionResults:
        """Get browser extensions for a machine.

        Same Results as `_browserExtensionsInventoryByMachine` but exported as a file instead of in the response body.
        Recommended for larger data sets, as it returns zipped files with the data instead of returning it in the response body.

        **Docs:**
            - https://learn.microsoft.com/en-us/defender-endpoint/api/get-assessment-browser-extensions
            - https://learn.microsoft.com/en-us/defender-endpoint/api/get-assessment-browser-extensions#2-export-browser-extension-assessment-via-files
        """
        from .browserExtension import BrowserExtensionResults

        path = f"{self._PATH}/browserextensionsinventoryExport"
        return BrowserExtensionResults(self, {}, path=path, files=True)

    # === Certificate Inventory related endpoints ===
    def _certificateAssessmentByMachine(self) -> CertificateInventoryResults:
        """Get the certificate inventory for a machine.

        **Docs:**
            - https://learn.microsoft.com/en-us/defender-endpoint/api/export-certificate-inventory-assessment
            - https://learn.microsoft.com/en-us/defender-endpoint/api/export-certificate-inventory-assessment#1-export-certificate-assessment-json-response
        """
        from .certificateInventory import CertificateInventoryResults

        path = f"{self._PATH}/certificateAssessmentByMachine"
        return CertificateInventoryResults(self, {}, path=path)

    def _certificateAssessmentExport(self) -> CertificateInventoryResults:
        """Get the certificate inventory for a machine as a file.

        Same Results as `_certificateAssessmentByMachine` but exported as a file instead of in the response body.
        Recommended for larger data sets, as it returns zipped files with the data instead of returning it in the response body.

        **Docs:**
            - https://learn.microsoft.com/en-us/defender-endpoint/api/export-certificate-inventory-assessment
            - https://learn.microsoft.com/en-us/defender-endpoint/api/export-certificate-inventory-assessment#2-export-certificate-assessment-via-files
        """
        from .certificateInventory import CertificateInventoryResults

        path = f"{self._PATH}/certificateAssessmentExport"
        return CertificateInventoryResults(self, {}, path=path, files=True)

    # === Device AV Health related endpoints ===
    def _infoGatheringExport(self) -> DeviceAVHealthResults:
        """Get device AV health report as a file.

        Same Results as `DeviceAVHealthEndpoint.get_all()` but exported as a file instead of in the response body.
        Recommended for larger data sets, as it returns zipped files with the data instead of returning it in the response body.

        **Docs:**
            - https://learn.microsoft.com/en-us/defender-endpoint/api/device-health-export-antivirus-health-report-api
            - https://learn.microsoft.com/en-us/defender-endpoint/api/device-health-export-antivirus-health-report-api#2-export-health-reporting-via-files
        """
        from .deviceAvHealth import DeviceAVHealthResults

        path = f"{self._PATH}/InfoGatheringExport"
        return DeviceAVHealthResults(self, {}, path=path, files=True)

    # === Firmware related endpoints ===
    def _deviceFirmware(self, id: str) -> FirmwareResults:
        """Get device firmware information for a machine.

        **Docs:** Null (undocumented endpoint)
        """
        from .firmware import FirmwareResults

        path = f"{self._PATH}/{id}/firmware"
        return FirmwareResults(self, {}, path=path)

    def _firmwareInventoryByMachine(self) -> AssetHardwareFirmwareResults:
        """Get the firmware inventory for machines.

        **Docs:** Null (undocumented endpoint)
        """
        from .firmware import AssetHardwareFirmwareResults

        path = f"{self._PATH}/hardwareFirmwareInventoryByMachine"
        return AssetHardwareFirmwareResults(self, {}, path=path)

    def _firmwareInventoryByMachineFiles(self) -> AssetHardwareFirmwareResults:
        """Get the firmware inventory for machines as a file.

        Same Results as `_firmwareInventoryByMachine` but exported as a file instead of in the response body.
        Recommended for larger data sets, as it returns zipped files with the data instead of returning it in the response body.

        **Docs:** Null (undocumented endpoint)
        """
        from .firmware import AssetHardwareFirmwareResults

        path = f"{self._PATH}/hardwareFirmwareInventoryExport"
        return AssetHardwareFirmwareResults(self, {}, path=path, files=True)

    # === Investigations related endpoints ===
    def _availableMachineActions(self, id: str) -> ActionAvailabilityStatusResults:
        """Get available machine actions for a machine

        **Docs:** Null (undocumented endpoint)
        """
        from .machineActions import ActionAvailabilityStatusResults

        path = f"{self._PATH}/{id}/availableMachineActions"
        return ActionAvailabilityStatusResults(self, {}, path=path)

    def _startInvestigation(
        self, id: str, payload: StartInvestigationPayload
    ) -> InvestigationResults:
        """Start Investigation

        **Docs:** https://learn.microsoft.com/en-us/defender-endpoint/api/initiate-autoir-investigation
        """
        from .investigations import InvestigationResults

        path = f"{self._PATH}/{id}/startInvestigation"
        return InvestigationResults(
            self,
            {},
            path=path,
            method="POST",
            request_kwargs={"json": payload.model_dump()},
        )

    def _initiateInvestigation(
        self, id: str, payload: InitiateInvestigationPayload
    ) -> InvestigationResults:
        """Start Investigation

        **Docs:** Null (undocumented endpoint)
        """
        from .investigations import InvestigationResults

        path = f"{self._PATH}/{id}/initiateInvestigation"
        return InvestigationResults(
            self,
            {},
            path=path,
            method="POST",
            request_kwargs={"json": payload.model_dump()},
        )

    # === Machine Action related endpoints ===
    def _getMachineActions(self, id: str) -> MachineActionsResults:
        """Get machine actions for a machine

        **Docs:** Null (undocumented endpoint)
        """
        from .machineActions import MachineActionsResults

        path = f"{self._PATH}/{id}/machineActions"
        return MachineActionsResults(self, {}, path=path)

    def _latestMachineActions(self, id: str) -> MachineActionsResults:
        """Get the latest machine actions for a machine

        **Docs:** Null (undocumented endpoint)
        """
        from .machineActions import MachineActionsResults

        path = f"{self._PATH}/{id}/latestMachineActions"
        return MachineActionsResults(self, {}, path=path)

    def _collectInvestigationPackage(
        self, id: str, payload: CollectInvestigationPackagePayload
    ) -> MachineActionsResults:
        """Collect investigation package for a machine

        If successful, this method returns 201 - Created response code and Machine Action in the response body. If a collection is already running, this returns 400 Bad Request.

        **Docs:** https://learn.microsoft.com/en-us/defender-endpoint/api/collect-investigation-package
        """
        from .machineActions import MachineActionsResults

        path = f"{self._PATH}/{id}/collectInvestigationPackage"
        return MachineActionsResults(
            self,
            {},
            path=path,
            method="POST",
            request_kwargs={"json": payload.model_dump()},
        )

    def _isolate(self, id: str, payload: IsolatePayload) -> MachineActionsResults:
        """Isolate a machine

        If successful, this method returns 201 - Created response code and Machine Action in the response body.

        **Docs:** https://learn.microsoft.com/en-us/defender-endpoint/api/isolate-machine
        """
        from .machineActions import MachineActionsResults

        path = f"{self._PATH}/{id}/isolate"
        return MachineActionsResults(
            self,
            {},
            path=path,
            method="POST",
            request_kwargs={"json": payload.model_dump()},
        )

    def _unisolate(self, id: str, payload: UnisolatePayload) -> MachineActionsResults:
        """Unisolate a machine

        If successful, this method returns 201 - Created response code and Machine Action in the response body.

        **Docs:** https://learn.microsoft.com/en-us/defender-endpoint/api/unisolate-machine
        """
        from .machineActions import MachineActionsResults

        path = f"{self._PATH}/{id}/unisolate"
        return MachineActionsResults(
            self,
            {},
            path=path,
            method="POST",
            request_kwargs={"json": payload.model_dump()},
        )

    def _restrictCodeExecution(
        self, id: str, payload: RestrictCodeExecutionPayload
    ) -> MachineActionsResults:
        """Restrict code execution on a machine

        If successful, this method returns 201 - Created response code and Machine Action in the response body.\n
        If you send multiple API calls to restrict app execution for the same device, it returns "pending machine action" or HTTP 400 with the message "Action is already in progress".

        **Docs:** https://learn.microsoft.com/en-us/defender-endpoint/api/restrict-code-execution
        """
        from .machineActions import MachineActionsResults

        path = f"{self._PATH}/{id}/restrictCodeExecution"
        return MachineActionsResults(
            self,
            {},
            path=path,
            method="POST",
            request_kwargs={"json": payload.model_dump()},
        )

    def _unrestrictCodeExecution(
        self, id: str, payload: UnrestrictCodeExecutionPayload
    ) -> MachineActionsResults:
        """Unrestrict code execution on a machine

        If successful, this method returns 201 - Created response code and Machine Action in the response body.\n
        If you send multiple API calls to remove app restrictions for the same device, it returns "pending machine action" or HTTP 400 with the message "Action is already in progress".

        **Docs:** https://learn.microsoft.com/en-us/defender-endpoint/api/unrestrict-code-execution
        """
        from .machineActions import MachineActionsResults

        path = f"{self._PATH}/{id}/unrestrictCodeExecution"
        return MachineActionsResults(
            self,
            {},
            path=path,
            method="POST",
            request_kwargs={"json": payload.model_dump()},
        )

    def _runAntiVirusScan(
        self, id: str, payload: RunAntiVirusScanPayload
    ) -> MachineActionsResults:
        """Run antivirus scan on a machine

        If successful, this method returns 201, Created response code and MachineAction object in the response body.\n
        If you send multiple API calls to run an antivirus scan for the same device, it returns "pending machine action" or HTTP 400 with the message "Action is already in progress".

        **Docs:** https://learn.microsoft.com/en-us/defender-endpoint/api/run-av-scan
        """
        from .machineActions import MachineActionsResults

        path = f"{self._PATH}/{id}/runAntiVirusScan"
        return MachineActionsResults(
            self,
            {},
            path=path,
            method="POST",
            request_kwargs={"json": payload.model_dump()},
        )

    def _runLiveResponse(
        self, id: str, payload: RunLiveResponsePayload
    ) -> MachineActionsResults:
        """Run live response on a machine

        If successful, this method returns 201, Created response code and MachineAction object in the response body.\n
        If you send multiple API calls to run live response for the same device, it returns "pending machine action" or HTTP 400 with the message "Action is already in progress".

        **Docs:** https://learn.microsoft.com/en-us/defender-endpoint/api/run-live-response
        """
        from .machineActions import MachineActionsResults

        path = f"{self._PATH}/{id}/runliveresponse"
        return MachineActionsResults(
            self,
            {},
            path=path,
            method="POST",
            request_kwargs={"json": payload.model_dump()},
        )

    def _offBoard(self, id: str, payload: OffBoardPayload) -> MachineActionsResults:
        """Offboard a machine

        If successful, this method returns 200 - Created response code and Machine Action in the response body.

        **Docs:** https://learn.microsoft.com/en-us/defender-endpoint/api/offboard-machine-api
        """
        from .machineActions import MachineActionsResults

        path = f"{self._PATH}/{id}/offboard"
        return MachineActionsResults(
            self,
            {},
            path=path,
            method="POST",
            request_kwargs={"json": payload.model_dump()},
        )

    def _stopAndQuarantineFile(
        self, id: str, payload: StopAndQuarantineFilePayload
    ) -> MachineActionsResults:
        """Stop and quarantine a file on a machine

        If successful, this method returns 201, Created response code and MachineAction object in the response body.\n
        If you send multiple API calls to stop and quarantine the same file for the same device, it returns "pending machine action" or HTTP 400 with the message "Action is already in progress".

        **Docs:** https://learn.microsoft.com/en-us/defender-endpoint/api/stop-and-quarantine-file
        """
        from .machineActions import MachineActionsResults

        path = f"{self._PATH}/{id}/StopAndQuarantineFile"
        return MachineActionsResults(
            self,
            {},
            path=path,
            method="POST",
            request_kwargs={"json": payload.model_dump()},
        )

    # === Security Baseline related endpoints ===
    def _baselineComplianceAssessmentByMachine(self) -> AssetBaselineAssessmentResults:
        """Get the security baseline compliance assessment for a machine.

        Returns all security baselines assessments for all devices, on a per-device basis.\n
        It returns a table with a separate entry for every unique combination of DeviceId, ProfileId, ConfigurationId.

        **Docs:**
            - https://learn.microsoft.com/en-us/defender-endpoint/api/export-security-baseline-assessment
            - https://learn.microsoft.com/en-us/defender-endpoint/api/export-security-baseline-assessment#1-export-security-baselines-assessment-json-response
        """
        path = f"{self._PATH}/baselineComplianceAssessmentByMachine"
        return AssetBaselineAssessmentResults(self, {}, path=path)

    def _baselineComplianceAssessmentExport(self) -> AssetBaselineAssessmentResults:
        """Get the security baseline compliance assessment for a machine as a file.

        Same Results as `_baselineComplianceAssessmentByMachine` but exported as a file instead of in the response body.
        Recommended for larger data sets, as it returns zipped files with the data instead of returning it in the response body.

        **Docs:**
            - https://learn.microsoft.com/en-us/defender-endpoint/api/export-security-baseline-assessment
            - https://learn.microsoft.com/en-us/defender-endpoint/api/export-security-baseline-assessment#2-export-security-baselines-assessment-via-files
        """
        path = f"{self._PATH}/BaselineComplianceAssessmentExport"
        return AssetBaselineAssessmentResults(self, {}, path=path, files=True)

    def _secureConfigurationsAssessmentByMachine(self) -> AssetConfigurationResults:
        """Get the secure configuration assessment for a machine.

        This response contains the Secure Configuration Assessment on your exposed devices,
        and returns an entry for every unique combination of DeviceId, ConfigurationId.

        **Docs:**
            - https://learn.microsoft.com/en-us/defender-endpoint/api/get-assessment-secure-config
            - https://learn.microsoft.com/en-us/defender-endpoint/api/get-assessment-secure-config#1-export-secure-configuration-assessment-json-response
        """
        from .securityBaseline import AssetConfigurationResults

        path = f"{self._PATH}/SecureConfigurationsAssessmentByMachine"
        return AssetConfigurationResults(self, {}, path=path)

    def _secureConfigurationsAssessmentExport(self) -> AssetConfigurationResults:
        """Get the secure configuration assessment for a machine as a file.

        Same Results as `_secureConfigurationsAssessmentByMachine` but exported as a file instead of in the response body.
        Recommended for larger data sets, as it returns zipped files with the data instead of returning it in the response body.

        **Docs:**
            - https://learn.microsoft.com/en-us/defender-endpoint/api/get-assessment-secure-config
            - https://learn.microsoft.com/en-us/defender-endpoint/api/get-assessment-secure-config#2-export-secure-configuration-assessment-via-files
        """
        from .securityBaseline import AssetConfigurationResults

        path = f"{self._PATH}/SecureConfigurationsAssessmentExport"
        return AssetConfigurationResults(self, {}, path=path, files=True)

    # === Software Related endpoints ===
    def _softwareInventoryByMachine(
        self, page_size: int = 50000, since: datetime | int | None = None
    ) -> AssetSoftwareResults:
        """Get software inventory records for a specific machine.

        **Docs:**
            - https://learn.microsoft.com/en-us/defender-endpoint/api/get-assessment-software-inventory
            - https://learn.microsoft.com/en-us/defender-endpoint/api/get-assessment-software-inventory#1-export-software-inventory-assessment-json-response
        """
        from .software import AssetSoftwareResults

        if isinstance(since, int):
            since = datetime.fromtimestamp(since, tz=UTC)

        params = (
            MachinesExportQuery(page_size=page_size, sinceTime=since)
            .to_datetime_format(regex=r"^\d{4}-(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01])$")
            .to_odata_filters
        )
        path = f"{self._PATH}/SoftwareInventoryByMachine"
        return AssetSoftwareResults(self, params, path=path)

    def _softwareInventoryExport(self) -> AssetSoftwareResults:
        """Get software inventory records for a specific machine as a file.

        Same Results as `_softwareInventoryByMachine` but exported as a file instead of in the response body.
        Recommended for larger data sets, as it returns zipped files with the data instead of returning it in the response body.

        **Docs:**
            - https://learn.microsoft.com/en-us/defender-endpoint/api/get-assessment-software-inventory
            - https://learn.microsoft.com/en-us/defender-endpoint/api/get-assessment-software-inventory#1-export-software-inventory-assessment-json-response
        """
        from .software import AssetSoftwareResults

        path = f"{self._PATH}/SoftwareInventoryExport"
        return AssetSoftwareResults(self, {}, path=path, files=True)

    def _softwareInventoryNoProductCodeByMachine(
        self, page_size: int = 50000, since: datetime | int | str | None = None
    ) -> AssetNonCPESoftwareResults:
        """Get software inventory records that do not have a product code for a specific machine.

        Args:
            page_size(int): Pagination size for the results. Default is 50k, Max is 200k.
            since(datetime | int | str | None):
                - datetime: The datetime object representing the that date and forward
                - int: Number of days to look back from now (e.g. since=30 returns records seen in the last 30 days)
                - str: Needs to look like "2024-01-01" - Year-Month-Day format, representing that date and forward
                - None: No time-based filtering, return all records regardless of when they were seen.

        **Docs:**
            - https://learn.microsoft.com/en-us/defender-endpoint/api/get-assessment-non-cpe-software-inventory
            - https://learn.microsoft.com/en-us/defender-endpoint/api/get-assessment-non-cpe-software-inventory#1-export-non-product-code-software-inventory-assessment-json-response
        """
        from .software import AssetNonCPESoftwareResults

        params = (
            MachinesExportQuery(page_size=page_size, sinceTime=since)
            .to_datetime_format(regex=r"^\d{4}-(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01])$")
            .to_odata_filters
        )
        path = f"{self._PATH}/SoftwareInventoryNoProductCodeByMachine"
        return AssetNonCPESoftwareResults(self, params, path=path)

    def _softwareInventoryNonCpeExport(self) -> AssetNonCPESoftwareResults:
        """Get software inventory records that do not have a product code for a specific machine exported from files.

        Same Results as `_softwareInventoryNoProductCodeByMachine` but exported as a file instead of in the response body.
        Recommended for larger data sets, as it returns zipped files with the data instead of returning it in the response body.

        **Docs:**
            - https://learn.microsoft.com/en-us/defender-endpoint/api/get-assessment-non-cpe-software-inventory
            - https://learn.microsoft.com/en-us/defender-endpoint/api/get-assessment-non-cpe-software-inventory#2-export-non-product-code-software-inventory-assessment-via-files
        """
        from .software import AssetNonCPESoftwareResults

        path = f"{self._PATH}/SoftwareInventoryNonCpeExport"
        return AssetNonCPESoftwareResults(self, {}, path=path, files=True)

    # === Vulnerabilities Related Endpoints ===
    def _softwareVulnerabilitiesByMachine(
        self, page_size: int = 50000
    ) -> AssetVulnerabilityResults:
        """Get vulnerabilities for a machine with software references.

        **Docs:**
            - https://learn.microsoft.com/en-us/defender-endpoint/api/get-assessment-software-vulnerabilities
            - https://learn.microsoft.com/en-us/defender-endpoint/api/get-assessment-software-vulnerabilities#1-export-software-vulnerabilities-assessment-json-response
        """
        from .vulnerabilities import AssetVulnerabilityResults

        params = MachinesExportQuery(page_size=page_size).to_odata_filters
        path = f"{self._PATH}/SoftwareVulnerabilitiesByMachine"
        return AssetVulnerabilityResults(self, params, path=path)

    def _softwareVulnerabilitiesExport(self) -> AssetVulnerabilityResults:
        """Get vulnerabilities for a machine with software references.

        Same Results as `softwareVulnerabilitiesByMachine` but exported as a file instead of in the response body.
        Recommended for larger data sets, as it returns zipped files with the data instead of returning it in the response body.

        **Docs:**
            - https://learn.microsoft.com/en-us/defender-endpoint/api/get-assessment-software-vulnerabilities
            - https://learn.microsoft.com/en-us/defender-endpoint/api/get-assessment-software-vulnerabilities#2-export-software-vulnerabilities-assessment-via-files
        """
        from .vulnerabilities import AssetVulnerabilityResults

        path = f"{self._PATH}/SoftwareVulnerabilitiesExport"
        return AssetVulnerabilityResults(self, {}, path=path, files=True)

    def _softwareVulnerabilityChangesByMachine(
        self, page_size: int = 50000, since: datetime | int | str | None = None
    ) -> DeltaAssetVulnerabilityResults:
        """Get vulnerabilities for a machine with software references.

        **Docs:**
            - https://learn.microsoft.com/en-us/defender-endpoint/api/get-assessment-software-vulnerabilities
            - https://learn.microsoft.com/en-us/defender-endpoint/api/get-assessment-software-vulnerabilities#3-delta-export-software-vulnerabilities-assessment-json-response
        """
        from .vulnerabilities import DeltaAssetVulnerabilityResults

        # Since is mandatory, so default to 24hours if not provided.
        since = 1 if since is None else since

        params = MachinesExportQuery(
            page_size=page_size, sinceTime=since
        ).to_odata_filters
        path = f"{self._PATH}/SoftwareVulnerabilityChangesByMachine"
        return DeltaAssetVulnerabilityResults(self, params, path=path)


class MachineNotFoundError(Exception):
    def __init__(self, machine_id: str) -> None:
        super().__init__(f"Machine '{machine_id}' not found.")
        self.machine_id = machine_id
