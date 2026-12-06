# Glossary: Developer Terms

This glossary collects the technical terms that appear in the Ledgerline API reference and SDK guides.

## API key

A credential that authenticates requests. Secret keys start with `sk_live_` or `sk_test_`, and restricted keys start with `rk_live_` and carry specific scopes.

## Bearer token

The format used in the `Authorization` header. Requests send `Authorization: Bearer <key>` over HTTPS.

## Scope

A permission attached to a restricted key, such as `charges:read` or `payouts:write`. A request that needs a scope the key lacks is rejected.

## API version

A dated identifier, such as `2026-06-01`, sent in the `Ledgerline-Version` header. It fixes the shape of requests and responses so that changes do not break existing integrations.

## Idempotency key

A unique value sent in the `Idempotency-Key` header that makes a request safe to retry. Keys are stored for 24 hours.

## Webhook

An HTTP callback that Ledgerline sends to your server when an event occurs. Each delivery is signed so that you can verify its origin.

## Event

A record of something that happened in your account. Event identifiers begin with `evt_`, and each event has a type such as `charge.succeeded`.

## Signing secret

A value beginning with `whsec_` that is used to verify webhook signatures. Every webhook endpoint has its own secret.

## Rate limit

The maximum number of requests allowed per second. The limit is 100 in live mode and 25 in test mode, and excess requests receive a `429` response.

## Cursor

An object identifier used to move through list results. `starting_after` and `ending_before` are the cursor parameters.

## Request ID

A unique identifier returned in the response headers of every request. Quote it when you contact support.

## Expandable field

A response field that normally contains only an identifier but can be replaced with the full object when you request expansion.

## Test mode

A separate environment that uses `sk_test_` keys and simulated payment methods, so that no real money moves.
