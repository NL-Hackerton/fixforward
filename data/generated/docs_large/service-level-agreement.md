# Service Level Agreement

This document describes the availability that Ledgerline commits to for the production API and the remedies that apply when we fall short. It applies to live mode only. Test mode is provided without an availability commitment.

## Scope

The commitment covers the following services, all measured at the public endpoints `https://api.ledgerline.example` and `https://eu.api.ledgerline.example`:

- Creating and retrieving charges, refunds, customers, subscriptions and invoices.
- Creating payouts and retrieving their status.
- Delivery of webhook events.

The dashboard at `https://dashboard.ledgerline.example` is operated on a reasonable-efforts basis and is not included in the calculation.

## Availability commitment

Ledgerline commits to a monthly uptime percentage of 99.95 percent for the covered services. Uptime is calculated as the number of minutes in the month minus the minutes of downtime, divided by the total number of minutes. A minute counts as downtime if more than 5 percent of valid API requests return a server error or time out during that minute.

## Exclusions

The following are not counted as downtime:

- Scheduled maintenance announced at least 5 days in advance, limited to 4 hours per month.
- Requests that are rejected because of your own rate limit, invalid credentials or malformed input.
- Failures caused by your network, your systems or third-party services you depend on.
- Outages of card networks or banks that are outside our control.
- Suspension of your account under the acceptable use policy.

## Service credits

If the monthly uptime percentage falls below the commitment, you may claim a credit against future processing fees.

| Monthly uptime | Credit |
| --- | --- |
| Below 99.95 percent but at least 99.9 percent | 10 percent of the month's fees |
| Below 99.9 percent but at least 99.0 percent | 25 percent of the month's fees |
| Below 99.0 percent | 50 percent of the month's fees |

Credits must be requested through the dashboard within 30 days of the end of the month in which the incident occurred, and the request should include the affected times and request identifiers. Credits are the sole remedy for failure to meet the commitment.

## Status and communication

Current and past incidents are published on the status page. During an incident we post an initial acknowledgement within 30 minutes and provide updates at least every hour until it is resolved, followed by a written summary within 5 business days for major incidents.

## Support response targets

Critical issues that block payment processing receive a first response within 1 hour, 24 hours a day. Other requests are answered within one business day.
