# Migrating from API Version 2025-01-01

This guide helps you move an integration from API version `2025-01-01` to the current version `2026-06-01`. API versions are selected with the `Ledgerline-Version` header. Your account's default version does not change when new versions are released, so you upgrade when you are ready.

## Migration approach

1. Read the list of changes below and note which ones affect your code.
2. Upgrade the SDK to major version 5, which targets the new version and verifies the `v2` webhook signature scheme.
3. Send the header `Ledgerline-Version: 2026-06-01` in test mode and run your test suite.
4. Update your webhook handlers and deploy them before changing the version in live mode.
5. Roll out the new version gradually, for example one service at a time.

You can send different versions on different requests, which allows a staged migration without a single cutover.

## Notable changes

**Webhook signatures.** The legacy `v1` signature scheme was retired on 2026-11-16. Endpoints must verify the `Ledgerline-Signature` header in the form `t=<unix>,v2=<hex>`, an HMAC-SHA256 of the timestamp and payload using the endpoint's `whsec_` secret. Reject requests whose timestamp differs from the current time by more than 300 seconds. SDKs from version 5.0 do this for you.

**Amounts as integers only.** Amount fields no longer accept decimal strings. Send integers in minor units, for example `1999` for 19.99 USD.

**List responses.** Lists always return an object with `data` and `has_more`. The older `total_count` field is no longer included, because computing it was slow on large accounts. Use cursors to traverse results.

**Expandable fields.** The `customer` field on a charge returns an identifier by default. Use the `expand` parameter to receive the full customer object.

**Renamed fields.** The refund field `reason_code` is now `reason`, and the subscription field `plan` has been replaced by `items`, which supports several prices on one subscription.

**Error format.** Errors now include a stable `code` string and a `request_id`. Match on the code instead of the message text.

## Testing the migration

Replay representative requests in test mode with the new version, compare the responses with the old ones and check each field your code reads. Create test events and make sure your webhook endpoint accepts the new signature format.

## Rolling back

If you find a problem after deploying, set the version header back to `2025-01-01` for the affected requests. Older versions remain available for the period announced in the changelog, so complete the migration before that time ends.
