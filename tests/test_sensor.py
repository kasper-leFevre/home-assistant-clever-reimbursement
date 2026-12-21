"""Exercise the actual integration sensors with lightweight HA stand-ins."""
import importlib
import sys
import unittest
from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import test_api


@dataclass(frozen=True, kw_only=True)
class Description:
    key: str
    translation_key: str
    native_unit_of_measurement: str | None = None
    options: list | None = None
    device_class: object = None
    state_class: object = None
    suggested_display_precision: int | None = None


class CoordinatorEntity:
    def __class_getitem__(cls, item):
        return cls

    def __init__(self, coordinator):
        self.coordinator = coordinator

    @property
    def available(self):
        return self.coordinator.last_update_success


def load_sensor():
    modules = {
        "homeassistant." + name: MagicMock()
        for name in (
            "components.sensor", "config_entries", "core", "const",
            "helpers.device_registry", "helpers.entity_platform", "helpers.update_coordinator",
        )
    }
    modules["homeassistant.const"].PERCENTAGE = "%"
    modules["homeassistant.components.sensor"].SensorEntityDescription = Description
    modules["homeassistant.components.sensor"].SensorEntity = object
    modules["homeassistant.helpers.update_coordinator"].CoordinatorEntity = CoordinatorEntity
    folder = Path(__file__).resolve().parents[1] / "custom_components/clever_reimbursement"
    modules["integration"] = SimpleNamespace(__path__=[str(folder)], __spec__=importlib.machinery.ModuleSpec("integration", None, is_package=True))
    modules["integration.api"] = test_api.api
    modules["integration.coordinator"] = MagicMock()
    with patch.dict(sys.modules, modules):
        return importlib.import_module("integration.sensor")


class SensorTests(unittest.IsolatedAsyncioTestCase):
    async def test_updates_and_availability(self):
        sensor = load_sensor()
        fixture = test_api.ApiTests()
        fixture.setUp()
        coordinator = SimpleNamespace(data=await fixture.get_estimate(), last_update_success=True)
        entry = SimpleNamespace(runtime_data=coordinator, entry_id="test")
        entities = []
        await sensor.async_setup_entry(None, entry, entities.extend)
        sensors = {entity.entity_description.key: entity for entity in entities}
        self.assertEqual(len(sensors), 17)
        self.assertEqual(sum(entity.available for entity in entities), 9)
        rate = sensors["energy_surcharge"]
        self.assertFalse(rate.available)
        self.assertIsNone(rate.native_value)
        self.assertEqual(rate.entity_description.native_unit_of_measurement, "DKK/kWh")
        fixture.estimate["energySurcharge"] = fixture.surcharge
        coordinator.data = await fixture.get_estimate()
        self.assertTrue(all(entity.available for entity in entities))
        self.assertEqual(rate.native_value, 0.41)
        coverage = sensors["energy_surcharge_coverage_ratio"]
        self.assertEqual(coverage.entity_description.native_unit_of_measurement, "%")
        self.assertAlmostEqual(coverage.native_value, 13.4)
        fixture.estimate.update(rateBreakdown=None, estimatedRateDkkPerKwh=None)
        fixture.estimate["includedHours"].update(total=0, actual=0, forecast=0, coverageRatio=0)
        fixture.surcharge["estimatedRateDkkPerKwh"] = 0
        coordinator.data = await fixture.get_estimate()
        self.assertTrue(rate.available)
        self.assertEqual(rate.native_value, 0)
        for key in ("spot_price_component", "total_excluding_electricity_tax_refund",
                    "total_including_electricity_tax_refund"):
            self.assertFalse(sensors[key].available)
            self.assertIsNone(sensors[key].native_value)
        coordinator.last_update_success = False
        self.assertFalse(any(entity.available for entity in entities))
