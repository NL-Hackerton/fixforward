# Changelog

This page lists product and API changes in reverse chronological order. Breaking changes and retirements are also announced by email to the technical contacts on each account at least 60 days in advance.

## 2026-11-16 — Webhook signature scheme v1 retired

As announced on 2026-09-01, Ledgerline no longer computes or sends `v1` webhook signatures. Every delivery now carries only the `v2` scheme:

```text
Ledgerline-Signature: t=1763251200,v2=3f9a1c...e07b
```

**Impact.** Endpoints that still verify the `v1=` value find no matching signature and reject every event, usually with HTTP 400 and an error such as `No signatures found matching the expected signature for payload`. The failure affects 100% of deliveries from the retirement date and is not related to clocks or secrets. Server SDK versions earlier than 5.0 verify only `v1`, as do custom verification functions written against the old documentation.

**Action required.**

1. Upgrade the server SDK to version 5.0 or later (`ledgerline` 5.x for Python and Ruby, `@ledgerline/node` 5.x, `ledgerline-go` v5, `ledgerline-java` 5.x, `ledgerline-php` 5.x). Version 5 verifies `v2` with the same `construct_event` call.
2. If you verify signatures with your own code, compute HMAC-SHA256 over `{t}.{raw_body}` with the endpoint signing secret and compare it with the `v2` value in constant time.
3. The signing secret does not change; do not roll it to fix this error.
4. After deploying, resend the failed events from **Developers > Webhooks > Failed attempts**.

## 2026-10-20 — `invoices:write` scope for restricted keys

Restricted keys can now be granted `invoices:write`. Previously, creating and finalising invoices required a secret key.

## 2026-10-01 — Asia Pacific region (Seoul)

Accounts can now reside in the AP region with the API host `https://ap.api.ledgerline.example`. See [Regions and data residency](regions-and-data-residency.md).

## 2026-09-01 — Announcement: v1 webhook signatures will be retired on 2026-11-16

Server SDK 5.0 is available for all languages and verifies `v2` signatures by default. Until 2026-11-16, deliveries carry both `v1` and `v2` values, so you can upgrade at any time before the retirement date without failures.

## 2026-08-12 — Configurable overlap when rolling API keys

When rolling a key you can now choose an overlap window from 1 hour to 7 days. The default remains 24 hours. The old key's expiry time is shown in **Developers > API keys**.

## 2026-07-01 — Plan change previews

`GET /v1/invoices/upcoming` accepts `subscription_items` and `billing_cycle_anchor` so you can preview the invoices a plan change will create before applying it. We recommend previewing plan changes that use `billing_cycle_anchor=now`.

## 2026-06-01 — API version 2026-06-01

- Charges return `balance_transaction` expanded by default.
- `payout.failed` events include a `failure_code`.
- Error responses include `request_id` in the body as well as in the header.

Set `Ledgerline-Version: 2026-06-01` to adopt this version, or upgrade the account default in **Developers > API version**.

## 2026-04-15 — Reserve details on Account status

**Settings > Account status** now shows reserve percentage, start date, holding period, and the release schedule for accounts with a rolling reserve.

## 2026-03-02 — Idempotency key retention extended to 24 hours

Idempotency keys are now stored for 24 hours instead of 12, so retries after longer outages still return the original result.

## 2026-01-20 — Micro-deposit verification for payout destinations in the EU and UK

Changing a payout destination in the EU or UK now requires micro-deposit verification, as in the US and South Korea. Payouts pause until the new destination is verified.
