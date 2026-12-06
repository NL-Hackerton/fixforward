# Rate limits

Rate limits protect the stability of the Ledgerline API for every account. Most integrations never reach them, but batch jobs, data migrations, and bursts of traffic can.

## Limits

| Mode | Default limit |
|---|---|
| Live mode | 100 read and write requests per second per account |
| Test mode | 25 requests per second per account |
| Search endpoints | 20 requests per second |
| Files upload | 10 requests per second |

Limits are applied per account, across all keys. Some endpoints that perform heavy work, such as report generation, have lower individual limits that are listed in their reference pages.

Accounts on the Scale plan can request higher limits. Send the expected peak rate, the endpoints involved, and the time window from **Settings > Account > Limits**.

## When you exceed a limit

The API responds with HTTP 429, error type `rate_limit_error`, and a `Retry-After` header with the number of seconds to wait. Requests rejected with 429 are not processed, so they are always safe to retry, with the same idempotency key for requests that create objects.

```http
HTTP/1.1 429 Too Many Requests
Retry-After: 2
Content-Type: application/json

{"error": {"type": "rate_limit_error", "message": "Too many requests. Retry after 2 seconds.", "request_id": "req_9Lp2..."}}
```

## Handling 429 responses

1. Honour `Retry-After`. Wait at least that long before retrying.
2. Use exponential backoff with jitter for repeated 429 responses, for example 1, 2, 4, and 8 seconds plus a random delay.
3. Limit concurrency in batch jobs. A worker pool of 10 to 20 concurrent requests is usually enough for large backfills.
4. Reuse the same `Idempotency-Key` on retries of `POST` requests.

The official SDKs retry 429 and connection errors up to two times by default with backoff. You can raise `max_network_retries` in the client configuration.

## Reducing request volume

- **Use webhooks instead of polling.** Polling `GET /v1/charges` every few seconds consumes most of the limit for busy accounts.
- **Expand related objects.** `expand[]=customer` returns the customer inside the charge and saves a second request.
- **List with larger pages.** `limit=100` reduces the number of list requests by a factor of ten.
- **Cache reference data** such as prices and products.

## Monitoring usage

**Developers > Rate limits** shows requests per second for the last 24 hours, the peak rate per endpoint, and the number of 429 responses. A healthy integration stays below 70% of the limit at peak. The `Ledgerline-RateLimit-Remaining` response header shows how many requests are left in the current one-second window.

## Concurrency limits

In addition to the per-second limit, Ledgerline limits the number of simultaneous in-flight requests to 50 per account. Long-running requests, such as large list exports, count against this limit until they finish. Exceeding it also returns 429.

## Load testing

Do not load test against live mode. Test mode limits are lower, so contact support if you need a temporary higher test mode limit for a planned load test.
