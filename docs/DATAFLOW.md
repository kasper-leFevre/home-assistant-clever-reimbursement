# Home Assistant Data Flow

This document defines the intended data flow for the first Home Assistant
integration version.

The integration consumes reimbursement-rate estimates from the public estimator
API. It must not reimplement Clever reimbursement calculations.

## Source Systems

### Clever Reimbursement Estimator API

Primary source for national Clever reimbursement-rate estimates.

Initial endpoint:

```text
GET /estimate/current?month=YYYY-MM
```

Expected production base URL:

```text
https://clever-reimbursement-estimator.kasper-lefevre.workers.dev
```

The API provides:

* Estimated monthly spot-price component
* Total rate excluding electricity tax refund
* Total rate including electricity tax refund
* Confidence level
* Included actual and forecast hours
* Calculation assumptions
* Data source attribution
* Optional national energy surcharge rate and its confidence/hour coverage

### Home Assistant Energy Data

Optional source for local charging usage.

The integration may later allow the user to select a Home Assistant entity that
represents home charging energy in kWh.

Examples:

* EV charger energy sensor
* Dedicated circuit meter
* Utility meter helper derived from charger energy

The integration must treat this as user-provided local data. It must not assume
that any generic household energy sensor equals EV home charging.

## Version 1 Scope

Version 1 should expose reimbursement-rate data only.

Required entities:

* Estimated spot-price component, DKK/kWh
* Total rate excluding electricity tax refund, DKK/kWh
* Total rate including electricity tax refund, DKK/kWh
* Confidence level
* Included actual hours
* Included forecast hours
* Expected included hours
* Coverage ratio
* Last update timestamp

No user kWh sensor is required for version 1.

Version 0.2 adds optional surcharge-rate sensors. The Worker calculates the
surcharge; the integration only displays the result and supporting metrics.
When the API does not provide a national surcharge estimate, these sensors
are unavailable (not zero), while the original entities remain operational.
Local cost calculations can multiply the rate by the total customer charging
energy at home and on the Clever network, independently of reimbursement.

## Future Local Usage Scope

A later version may add reimbursement amount estimates by combining:

```text
selected_home_charging_kwh * selected_reimbursement_rate
```

This must be implemented as a Home Assistant-side convenience calculation only.

The selected reimbursement rate should be explicit:

* Spot-price component only
* Total excluding electricity tax refund
* Total including electricity tax refund

The default should be total including electricity tax refund because that is
closest to Clever's published total reimbursement-rate example.

## Configuration Flow

Initial configuration fields:

* Estimator API base URL
* Month mode
  * Current month
  * Specific month, for diagnostics/testing
* Optional price areas
  * Defaults to the API default

Later configuration fields:

* Optional Home Assistant kWh entity
* Optional local reimbursement-rate selection
* Optional override values for tariff/refund components

## Update Strategy

The integration should poll the estimator API periodically.

Initial polling interval:

```text
1 hour
```

Rationale:

* The estimator is based on hourly market data.
* The current month changes slowly enough that minute-level polling is not
  useful.
* Hourly polling keeps Cloudflare/API usage low.

The integration should also refresh on Home Assistant startup and when options
are changed.

## Error Handling

If the estimator API is unavailable:

* Keep the previous valid state where Home Assistant allows it.
* Mark entities unavailable if no valid data has ever been fetched.
* Surface the error in diagnostics.

If the API response shape is invalid:

* Treat the update as failed.
* Do not publish partial or guessed values.

If a future selected kWh entity is unavailable:

* Rate sensors must keep working.
* Only local amount sensors should become unavailable.

## Repository Boundary

The Home Assistant integration owns:

* Config flow
* Options flow
* API client
* Coordinator/update scheduling
* Sensor entities
* Diagnostics
* Optional local multiplication of user-selected kWh by API-provided rates

The Home Assistant integration must not own:

* Clever reimbursement window logic
* Strømligning API integration
* Spot-price aggregation
* Forecast handling
* Clever methodology interpretation

Those responsibilities remain in `clever-reimbursement-estimator`.

## Open Questions

* Should the first implemented integration expose all rate components as
  separate sensors or only as attributes on the three rate sensors?
* Should monthly reimbursement amount estimates be included before HACS release,
  or should HACS v1 stay rate-only?
* Which Home Assistant entity class/device class combination is best for DKK/kWh
  rate sensors?
* Should tariff/refund overrides live in Home Assistant options, estimator query
  parameters, or both?

## Partial estimates and local tests

If the API reports zero reimbursement hours and both rate fields are null,
the three reimbursement price sensors are unavailable. National surcharge
sensors can still update. Coverage must agree with the hour counts within
the API's three-decimal rounding precision.

Run `python -m unittest discover -s tests` with Python 3.12 and aiohttp.
Sensor tests use stand-ins for Home Assistant classes.
