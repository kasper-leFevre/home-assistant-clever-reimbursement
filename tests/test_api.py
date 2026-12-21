"""API compatibility tests without requiring a running Home Assistant."""
import importlib.util
import sys
import unittest
from pathlib import Path
from unittest.mock import AsyncMock

# Import the API module directly rather than running the HA package's __init__.
spec = importlib.util.spec_from_file_location(
    "clever_api",
    Path(__file__).resolve().parents[1]
    / "custom_components/clever_reimbursement/api.py",
)
api = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = api
spec.loader.exec_module(api)


class ApiTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.client = api.CleverReimbursementApiClient(None, "https://example.test")
        self.estimate = {
            "month": "2026-12",
            "generatedAt": "2026-12-09T23:06:37Z",
            "estimatedRateDkkPerKwh": 1.3,
            "rateBreakdown": {
                "spotPriceDkkPerKwh": 1.3,
                "totalExcludingElectricityTaxRefundDkkPerKwh": 1.9,
                "totalIncludingElectricityTaxRefundDkkPerKwh": 1.904,
            },
            "confidence": "low",
            "includedHours": {
                "total": 96, "expected": 186, "coverageRatio": 0.516,
                "actual": 60, "forecast": 36,
            },
        }
        self.surcharge = {
            "estimatedRateDkkPerKwh": 0.41,
            "averageSpotPriceIncludingVatDkkPerKwh": 1.3,
            "thresholdDkkPerKwh": 0.89,
            "confidence": "low",
            "hours": {
                "total": 100, "expected": 744, "coverageRatio": 0.134,
                "actual": 60, "forecast": 40, "missing": 644,
            },
        }

    async def get_estimate(self):
        self.client._async_get_json = AsyncMock(return_value={"estimate": self.estimate})
        return await self.client.async_get_current_estimate()

    async def test_old_api(self):
        data = await self.get_estimate()
        self.assertIsNone(data.energy_surcharge)
        self.assertEqual(data.rate_breakdown.total_including_electricity_tax_refund_dkk_per_kwh, 1.904)

    async def test_null_surcharge(self):
        self.estimate["energySurcharge"] = None
        self.assertIsNone((await self.get_estimate()).energy_surcharge)

    async def test_new_api(self):
        self.estimate["energySurcharge"] = self.surcharge
        data = await self.get_estimate()
        self.assertEqual(data.energy_surcharge.estimated_rate_dkk_per_kwh, 0.41)
        self.assertEqual(data.energy_surcharge.missing_hours, 644)
        self.assertEqual(data.energy_surcharge.hours.expected, 744)

    async def test_zero_rate_is_valid(self):
        self.surcharge["estimatedRateDkkPerKwh"] = 0
        self.estimate["energySurcharge"] = self.surcharge
        self.assertEqual((await self.get_estimate()).energy_surcharge.estimated_rate_dkk_per_kwh, 0)

    async def test_invalid_coverage_is_rejected(self):
        self.surcharge["hours"]["missing"] = 0
        self.estimate["energySurcharge"] = self.surcharge
        with self.assertRaises(api.InvalidApiResponse):
            await self.get_estimate()

    async def test_inconsistent_ratios(self):
        self.estimate["energySurcharge"] = self.surcharge
        for hours in (self.estimate["includedHours"], self.surcharge["hours"]):
            with self.subTest(hours=hours), self.assertRaises(api.InvalidApiResponse):
                original = hours["coverageRatio"]
                hours["coverageRatio"] = 1
                await self.get_estimate()
            hours["coverageRatio"] = original

    async def test_timeout_during_body_read(self):
        import asyncio
        from unittest.mock import MagicMock, patch

        session = MagicMock()
        response = session.get.return_value.__aenter__.return_value
        response.status = 200
        response.json = AsyncMock(side_effect=asyncio.Event().wait)
        client = api.CleverReimbursementApiClient(session, "https://example.test")
        async with asyncio.timeout(1):
            with patch.object(api.asyncio, "timeout", return_value=asyncio.timeout(0)):
                with self.assertRaises(api.CannotConnect):
                    await client.async_health_check()
        response.json.assert_awaited_once()
        session.get.return_value.__aexit__.assert_awaited_once()
