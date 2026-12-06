# Ledgerline platform overview

Ledgerline is a payments API for business software. Companies use it to accept card payments, refund customers, bill subscriptions with invoices, and receive the collected funds in their own bank accounts through payouts. Every capability is available through a REST API, the official server SDKs, and the web dashboard.

This page explains the main building blocks and links to the detailed guides. If something is not working as expected, start with [Troubleshooting](troubleshooting.md).

## Core objects

| Object | Prefix | Purpose |
|---|---|---|
| Charge | `ch_` | A single card payment from one of your customers |
| Refund | `re_` | Money returned to the customer for all or part of a charge |
| Customer | `cus_` | A stored payer with cards and billing details |
| Subscription | `sub_` | A recurring plan that produces invoices on a billing cycle |
| Invoice | `in_` | An itemised bill, paid automatically or by the customer |
| Payout | `po_` | A transfer of your available balance to your bank account |
| Event | `evt_` | A record of something that happened, delivered by webhook |

Every object has a stable ID, a `created` timestamp, a `livemode` flag, and an optional `metadata` map where you can store up to 50 key-value pairs of your own.

## Test mode and live mode

Each account has two fully separate environments. Test mode uses `sk_test_` keys, never moves real money, and accepts the test card numbers listed in the SDK guides. Live mode uses `sk_live_` or restricted `rk_live_` keys and processes real payments. Objects created in one mode are not visible in the other, so a charge ID from test mode returns `resource_missing` when requested with a live key.

## Making requests

All requests go to the API host of the region where your account data resides. For most accounts this is `https://api.ledgerline.example`. Accounts that use data residency call a regional host instead; see [Regions and data residency](regions-and-data-residency.md).

```http
POST /v1/charges HTTP/1.1
Host: api.ledgerline.example
Authorization: Bearer sk_live_...
Ledgerline-Version: 2026-06-01
Idempotency-Key: 6f1c2a4e-order-10432
Content-Type: application/json

{"amount": 4900, "currency": "usd", "customer": "cus_8Qw2", "description": "Order 10432"}
```

- **Authentication** uses a bearer API key. See [API keys](api-keys.md) for key types, scopes, and rolling keys.
- **Versioning** is pinned with the `Ledgerline-Version` header. Requests without the header use the version set on the account.
- **Amounts** are integers in the smallest currency unit. `4900` in USD is 49.00 USD; KRW and JPY have no minor unit.
- **Idempotency** keys make retries safe. Always send one on requests that create objects. See [Charges](charges.md).
- **Rate limits** are described in [Rate limits](rate-limits.md).

## Errors

Errors return a JSON body with `type`, `code`, and `message`, plus a `request_id` you can quote to support.

| HTTP status | Type | Typical meaning |
|---|---|---|
| 400 | `invalid_request_error` | Missing or malformed parameter |
| 401 | `authentication_error` | The key is missing, unknown, expired, or not valid for this host |
| 402 | `card_error` | The card was declined |
| 403 | `permission_error` | The key is valid but lacks a required scope |
| 404 | `invalid_request_error` (`resource_missing`) | Object not found in this mode or account |
| 409 | `idempotency_error` | The same idempotency key was reused with different parameters |
| 429 | `rate_limit_error` | Too many requests |
| 5xx | `api_error` | A problem on the Ledgerline side; retry with the same idempotency key |

## Webhooks

Ledgerline sends events such as `charge.succeeded`, `refund.succeeded`, `invoice.paid`, and `payout.paid` to HTTPS endpoints you register. Each delivery is signed so you can verify it came from Ledgerline. Endpoints must present a valid certificate and verify signatures with the current scheme. See [Webhooks](webhooks.md).

## Money movement

Funds from successful charges become available after the settlement period and are paid out on your payout schedule. Refunds and fees are deducted from your balance. See [Payouts](payouts.md) and [Refunds](refunds.md).

## Billing

Subscriptions, invoices, proration, and plan changes are covered in [Invoices and billing](invoices-and-billing.md). The same page explains how your own Ledgerline plan is billed.

## Dashboard

The dashboard at `https://dashboard.ledgerline.example` shows payments, payouts, webhook delivery attempts, API request logs, and team settings. See [Dashboard](dashboard.md).

## Staying current

Product and API changes, including deprecations with fixed retirement dates, are announced in the [Changelog](changelog.md) and by email to the technical contacts on the account. Review the changelog when you upgrade an SDK or when behaviour changes without a deployment on your side.
