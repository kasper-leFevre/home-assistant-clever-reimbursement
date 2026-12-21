Home Assistant Clever Reimbursement

Home Assistant integration for Clever reimbursement estimates.

Purpose

This integration exposes Clever reimbursement estimates as Home Assistant entities.

The integration consumes data from the Clever Reimbursement Estimator API.

Planned Features

Sensors

* Estimated reimbursement rate
* Confidence level
* Month progress
* Last update

Future Features

* ROI entities from the platform API
* Reimbursement tracking
* Dashboard cards
* Plan recommendations

Design Principles

This integration should remain lightweight.

All reimbursement calculations are performed by:

clever-reimbursement-estimator

This repository should focus on:

* Home Assistant entities
* Config flows
* Diagnostics
* User experience

Current Implementation

Initial integration scaffold is implemented.

The integration provides a config flow and rate-only sensors backed by the
Clever Reimbursement Estimator API.

Custom component domain:

```text
clever_reimbursement
```

Implemented entities:

* Spot price component
* Total excluding electricity tax refund
* Total including electricity tax refund
* Confidence
* Included actual hours
* Included forecast hours
* Expected included hours
* Coverage ratio
* Last update
* Energy surcharge (DKK/kWh)
* Energy surcharge average spot price including VAT
* Energy surcharge confidence and coverage ratio
* Energy surcharge actual, forecast, missing and expected hours

The surcharge sensors require the estimator's optional `energySurcharge`
response object. Older Workers remain compatible: existing sensors work and
the new sensors are unavailable until the Worker is upgraded. Coverage and
confidence indicate input availability, not a statistically calibrated error bound.
The official rate is only available from Clever after the month ends.

Local kWh usage and personal reimbursement amount calculations are intentionally
not part of the first implementation.

Home Assistant Marketplace
--------------------------

[Open Clever Reimbursement in Marketplace](https://my.home-assistant.io/redirect/marketplace_repository/?owner=kasper-leFevre&repository=home-assistant-clever-reimbursement&category=integration)

If prompted, connect GitHub and add this repository as an integration.
Install it, restart Home Assistant, then add Clever Reimbursement under
Settings → Devices & services if it is not already configured.

Development Installation

Copy or symlink this directory into a Home Assistant configuration directory:

```text
custom_components/clever_reimbursement
```

Restart Home Assistant, then add the integration from Settings -> Devices &
services.

The default API base URL is:

```text
https://clever-reimbursement-estimator.kasper-lefevre.workers.dev
```

Documentation

Shared platform documentation lives in:

EV-Plan-Advisor

See:

* EV-Plan-Advisor/PROJECT_CONTEXT.md
* EV-Plan-Advisor/ARCHITECTURE.md
* EV-Plan-Advisor/ROADMAP.md

Home Assistant-specific documentation:

* docs/DATAFLOW.md

The data flow document defines the initial entity scope, source systems and
repository boundary for the integration.

Disclaimer

This project is not affiliated with Clever.
