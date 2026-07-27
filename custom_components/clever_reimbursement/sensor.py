"""Sensors for Clever Reimbursement."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import PERCENTAGE
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .api import EstimateData
from .const import (
    ATTR_ASSUMPTIONS,
    ATTR_DATA_SOURCES,
    ATTR_GENERATED_AT,
    ATTR_MONTH,
    DOMAIN,
)
from .coordinator import CleverReimbursementCoordinator

UNIT_DKK_PER_KWH = "DKK/kWh"
UNIT_HOURS = "h"


@dataclass(frozen=True, kw_only=True)
class CleverReimbursementSensorEntityDescription(SensorEntityDescription):
    """Describe a Clever Reimbursement sensor."""

    value_fn: Callable[[EstimateData], int | float | str | datetime | None]


SENSOR_DESCRIPTIONS: tuple[CleverReimbursementSensorEntityDescription, ...] = (
    CleverReimbursementSensorEntityDescription(
        key="spot_price_component",
        translation_key="spot_price_component",
        native_unit_of_measurement=UNIT_DKK_PER_KWH,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=4,
        value_fn=lambda data: data.rate_breakdown.spot_price_dkk_per_kwh,
    ),
    CleverReimbursementSensorEntityDescription(
        key="total_excluding_electricity_tax_refund",
        translation_key="total_excluding_electricity_tax_refund",
        native_unit_of_measurement=UNIT_DKK_PER_KWH,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=4,
        value_fn=lambda data: data.rate_breakdown.total_excluding_electricity_tax_refund_dkk_per_kwh,
    ),
    CleverReimbursementSensorEntityDescription(
        key="total_including_electricity_tax_refund",
        translation_key="total_including_electricity_tax_refund",
        native_unit_of_measurement=UNIT_DKK_PER_KWH,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=4,
        value_fn=lambda data: data.rate_breakdown.total_including_electricity_tax_refund_dkk_per_kwh,
    ),
    CleverReimbursementSensorEntityDescription(
        key="confidence",
        translation_key="confidence",
        device_class=SensorDeviceClass.ENUM,
        options=["low", "medium", "high"],
        value_fn=lambda data: data.confidence,
    ),
    CleverReimbursementSensorEntityDescription(
        key="included_actual_hours",
        translation_key="included_actual_hours",
        native_unit_of_measurement=UNIT_HOURS,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        value_fn=lambda data: data.included_hours.actual,
    ),
    CleverReimbursementSensorEntityDescription(
        key="included_forecast_hours",
        translation_key="included_forecast_hours",
        native_unit_of_measurement=UNIT_HOURS,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        value_fn=lambda data: data.included_hours.forecast,
    ),
    CleverReimbursementSensorEntityDescription(
        key="expected_included_hours",
        translation_key="expected_included_hours",
        native_unit_of_measurement=UNIT_HOURS,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        value_fn=lambda data: data.included_hours.expected,
    ),
    CleverReimbursementSensorEntityDescription(
        key="coverage_ratio",
        translation_key="coverage_ratio",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=lambda data: data.included_hours.coverage_ratio * 100,
    ),
    CleverReimbursementSensorEntityDescription(
        key="last_update",
        translation_key="last_update",
        device_class=SensorDeviceClass.TIMESTAMP,
        value_fn=lambda data: data.generated_at,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Clever Reimbursement sensors."""
    coordinator: CleverReimbursementCoordinator = entry.runtime_data

    async_add_entities(
        CleverReimbursementSensor(coordinator, entry, description)
        for description in SENSOR_DESCRIPTIONS
    )


class CleverReimbursementSensor(
    CoordinatorEntity[CleverReimbursementCoordinator],
    SensorEntity,
):
    """Clever Reimbursement sensor."""

    entity_description: CleverReimbursementSensorEntityDescription
    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: CleverReimbursementCoordinator,
        entry: ConfigEntry,
        description: CleverReimbursementSensorEntityDescription,
    ) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_unique_id = f"{entry.entry_id}_{description.key}"
        self._attr_device_info = DeviceInfo(
            entry_type=DeviceEntryType.SERVICE,
            identifiers={(DOMAIN, entry.entry_id)},
            manufacturer="EV Plan Advisor",
            name="Clever Reimbursement",
        )

    @property
    def native_value(self) -> int | float | str | datetime | None:
        """Return the sensor state."""
        if self.coordinator.data is None:
            return None

        return self.entity_description.value_fn(self.coordinator.data)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return shared estimate attributes."""
        data = self.coordinator.data

        if data is None:
            return {}

        return {
            ATTR_MONTH: data.month,
            ATTR_GENERATED_AT: data.generated_at.isoformat(),
            ATTR_ASSUMPTIONS: data.assumptions,
            ATTR_DATA_SOURCES: data.data_sources,
        }
