"""Config flow for Clever Reimbursement."""

from __future__ import annotations

from typing import Any
from urllib.parse import urlparse

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.const import CONF_URL
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import CannotConnect, CleverReimbursementApiClient, InvalidApiResponse
from .const import DEFAULT_API_BASE_URL, DOMAIN


class CleverReimbursementConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Clever Reimbursement."""

    VERSION = 1

    async def async_step_user(
        self,
        user_input: dict[str, Any] | None = None,
    ) -> config_entries.ConfigFlowResult:
        """Handle the initial step."""
        errors: dict[str, str] = {}

        if user_input is not None:
            base_url = _normalize_base_url(user_input[CONF_URL])

            if base_url is None:
                errors[CONF_URL] = "invalid_url"
            else:
                try:
                    await _validate_api(self.hass, base_url)
                except CannotConnect:
                    errors["base"] = "cannot_connect"
                except InvalidApiResponse:
                    errors["base"] = "invalid_response"
                else:
                    await self.async_set_unique_id(DOMAIN)
                    self._abort_if_unique_id_configured()

                    return self.async_create_entry(
                        title="Clever Reimbursement",
                        data={CONF_URL: base_url},
                    )

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_URL, default=DEFAULT_API_BASE_URL): str,
                }
            ),
            errors=errors,
        )


async def _validate_api(hass: HomeAssistant, base_url: str) -> None:
    client = CleverReimbursementApiClient(async_get_clientsession(hass), base_url)
    await client.async_health_check()


def _normalize_base_url(value: str) -> str | None:
    parsed = urlparse(value.strip())

    if parsed.scheme not in {"http", "https"} or parsed.netloc == "":
        return None

    return value.strip().rstrip("/")
