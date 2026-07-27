"""Client for the Clever Reimbursement Estimator API."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from aiohttp import ClientError, ClientSession


class CleverReimbursementApiError(Exception):
    """Base API error."""


class CannotConnect(CleverReimbursementApiError):
    """Raised when the estimator API cannot be reached."""


class InvalidApiResponse(CleverReimbursementApiError):
    """Raised when the estimator API returns an unexpected response."""


@dataclass(frozen=True)
class IncludedHours:
    """Included Clever reimbursement hours."""

    total: int
    expected: int
    coverage_ratio: float
    actual: int
    forecast: int


@dataclass(frozen=True)
class RateBreakdown:
    """Estimator rate breakdown."""

    spot_price_dkk_per_kwh: float
    total_excluding_electricity_tax_refund_dkk_per_kwh: float
    total_including_electricity_tax_refund_dkk_per_kwh: float


@dataclass(frozen=True)
class EstimateData:
    """Parsed reimbursement estimate."""

    month: str
    generated_at: datetime
    estimated_rate_dkk_per_kwh: float
    rate_breakdown: RateBreakdown
    confidence: str
    included_hours: IncludedHours
    assumptions: list[str]
    data_sources: list[str]


class CleverReimbursementApiClient:
    """Small async client for the estimator API."""

    def __init__(self, session: ClientSession, base_url: str) -> None:
        """Initialize the API client."""
        self._session = session
        self._base_url = base_url.rstrip("/")

    async def async_health_check(self) -> None:
        """Validate that the estimator API is reachable."""
        payload = await self._async_get_json("/health")

        if payload.get("status") != "ok":
            raise InvalidApiResponse("Estimator API health response was invalid.")

    async def async_get_current_estimate(self) -> EstimateData:
        """Fetch the current reimbursement estimate."""
        payload = await self._async_get_json("/estimate/current")

        try:
            estimate = payload["estimate"]
            rate_breakdown = estimate["rateBreakdown"]
            included_hours = estimate["includedHours"]
        except (KeyError, TypeError) as error:
            raise InvalidApiResponse("Estimator API response did not include required fields.") from error

        return EstimateData(
            month=_require_str(estimate, "month"),
            generated_at=_parse_datetime(_require_str(estimate, "generatedAt")),
            estimated_rate_dkk_per_kwh=_require_number(estimate, "estimatedRateDkkPerKwh"),
            rate_breakdown=RateBreakdown(
                spot_price_dkk_per_kwh=_require_number(rate_breakdown, "spotPriceDkkPerKwh"),
                total_excluding_electricity_tax_refund_dkk_per_kwh=_require_number(
                    rate_breakdown,
                    "totalExcludingElectricityTaxRefundDkkPerKwh",
                ),
                total_including_electricity_tax_refund_dkk_per_kwh=_require_number(
                    rate_breakdown,
                    "totalIncludingElectricityTaxRefundDkkPerKwh",
                ),
            ),
            confidence=_require_str(estimate, "confidence"),
            included_hours=IncludedHours(
                total=_require_int(included_hours, "total"),
                expected=_require_int(included_hours, "expected"),
                coverage_ratio=_require_number(included_hours, "coverageRatio"),
                actual=_require_int(included_hours, "actual"),
                forecast=_require_int(included_hours, "forecast"),
            ),
            assumptions=_optional_str_list(estimate, "assumptions"),
            data_sources=_optional_str_list(estimate, "dataSources"),
        )

    async def _async_get_json(self, path: str) -> dict[str, Any]:
        """Fetch JSON from the estimator API."""
        url = f"{self._base_url}{path}"

        try:
            async with asyncio.timeout(20):
                response = await self._session.get(url)
        except (TimeoutError, ClientError) as error:
            raise CannotConnect(f"Unable to connect to estimator API at {url}.") from error

        async with response:
            if response.status >= 400:
                raise CannotConnect(f"Estimator API returned HTTP {response.status}.")

            try:
                payload = await response.json()
            except (ClientError, ValueError) as error:
                raise InvalidApiResponse("Estimator API response was not valid JSON.") from error

        if not isinstance(payload, dict):
            raise InvalidApiResponse("Estimator API response must be a JSON object.")

        return payload


def _require_str(data: dict[str, Any], key: str) -> str:
    value = data.get(key)

    if not isinstance(value, str) or value == "":
        raise InvalidApiResponse(f"Missing or invalid string field: {key}.")

    return value


def _require_number(data: dict[str, Any], key: str) -> float:
    value = data.get(key)

    if not isinstance(value, int | float):
        raise InvalidApiResponse(f"Missing or invalid number field: {key}.")

    return float(value)


def _require_int(data: dict[str, Any], key: str) -> int:
    value = data.get(key)

    if not isinstance(value, int):
        raise InvalidApiResponse(f"Missing or invalid integer field: {key}.")

    return value


def _optional_str_list(data: dict[str, Any], key: str) -> list[str]:
    value = data.get(key, [])

    if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
        raise InvalidApiResponse(f"Invalid string list field: {key}.")

    return value


def _parse_datetime(value: str) -> datetime:
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as error:
        raise InvalidApiResponse("generatedAt must be a valid ISO 8601 datetime.") from error
