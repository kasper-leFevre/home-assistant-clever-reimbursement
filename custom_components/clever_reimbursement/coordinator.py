"""Coordinator for Clever Reimbursement data."""

from __future__ import annotations

from datetime import timedelta
import logging

from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import CleverReimbursementApiClient, CleverReimbursementApiError, EstimateData
from .const import DOMAIN

LOGGER = logging.getLogger(__name__)

UPDATE_INTERVAL = timedelta(hours=1)


class CleverReimbursementCoordinator(DataUpdateCoordinator[EstimateData]):
    """Coordinate estimator API polling."""

    def __init__(self, hass: HomeAssistant, client: CleverReimbursementApiClient) -> None:
        """Initialize the coordinator."""
        super().__init__(
            hass,
            LOGGER,
            name=DOMAIN,
            update_interval=UPDATE_INTERVAL,
            always_update=False,
        )
        self.client = client

    async def _async_update_data(self) -> EstimateData:
        """Fetch data from the estimator API."""
        try:
            return await self.client.async_get_current_estimate()
        except CleverReimbursementApiError as error:
            raise UpdateFailed(str(error)) from error
