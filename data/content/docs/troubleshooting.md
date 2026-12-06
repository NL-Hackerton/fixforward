# Troubleshooting

Common problems, how to recognise each one in the dashboard, and how to fix it. Each section names the evidence that tells apart problems that look alike. When contacting support, include the account ID, affected object IDs, the time range, and one `request_id` from **Developers > Logs**.

## Webhooks failing

Open **Developers > Webhooks**, select the endpoint, and read the failed attempts.

### Endpoint answers 400 with "Timestamp outside the tolerance zone"

**Evidence.** Attempts have HTTP status 400 and the response body contains `Timestamp outside the tolerance zone`, often intermittently after a host change. The signature `t` value and your endpoint's `Date` header differ by more than 300 seconds.

**Cause.** The clock on the receiving server is wrong. Signature verification rejects events whose timestamp is outside the 300-second tolerance.

**Fix.** Enable NTP synchronisation (chrony or systemd-timesyncd) on every host that receives webhooks and confirm the offset is below one second. Keep the 300-second tolerance. Resend failed events. Details: [Webhooks](webhooks.md#timestamp-tolerance-and-server-clocks).

### Every event rejected with "No signatures found matching the expected signature"

**Evidence.** All deliveries fail from 2026-11-16 onwards with HTTP 400 and a message about no matching signature. The signature header contains only `t=` and `v2=` values. Server clocks are correct.

**Cause.** The endpoint still verifies the retired `v1` signature scheme, typically because it runs a server SDK older than 5.0 or custom verification code.

**Fix.** Upgrade the server SDK to 5.0 or later, or update custom code to verify `v2`. Do not roll the signing secret. Resend failed events. Details: [Changelog](changelog.md).

### Attempts fail with no HTTP status and "certificate has expired"

**Evidence.** Attempts show no HTTP status and a TLS error such as `certificate has expired`; your application logs show no incoming requests. Failures start on the certificate's `notAfter` date.

**Cause.** The endpoint's TLS certificate expired, so Ledgerline cannot complete the handshake.

**Fix.** Renew the certificate, install it with the full intermediate chain, verify the expiry with `openssl s_client`, resend failed events, and automate renewal.

## API requests rejected with 401 or 403

Check **Developers > Logs** for the status, key suffix, and host of failing requests.

### 403 `permission_error` on some endpoints only

**Evidence.** Reads succeed but one kind of write fails, for example `POST /v1/refunds` or `POST /v1/payouts`. The failing requests use a restricted `rk_live_` key.

**Cause.** The restricted key lacks the scope for that endpoint.

**Fix.** Add the missing scope to the key in **Developers > API keys > Edit scopes**. No deployment is needed. See [API keys](api-keys.md#restricted-keys-and-scopes).

### 401 `authentication_error` from some hosts only

**Evidence.** Some servers fail on every request while others succeed. The failing requests present a key shown as **Expired** in **Developers > API keys**, usually a few days after the key was rolled.

**Cause.** The key was rolled and the overlap window ended before the replacement key reached every host.

**Fix.** Deploy the replacement key to the remaining hosts, including workers and scheduled jobs. Expired keys cannot be reactivated. See [API keys](api-keys.md#rolling-keys).

### 401 `authentication_error` on every request, key shows Active

**Evidence.** All requests fail with 401, the key is active, and creating a new key does not help. **Settings > Data residency** shows a region other than the one whose host your integration calls, often after a recent region move.

**Cause.** The account was moved to another region and the integration still calls the old API host.

**Fix.** Point the SDK base URL to the regional host shown in **Settings > Data residency** and redeploy all callers. See [Regions and data residency](regions-and-data-residency.md).

## Customer charged twice

First confirm how many succeeded charges exist for the customer in **Payments**.

### Two identical charges seconds apart

**Evidence.** Two succeeded charges with the same customer and amount were created within a few seconds. In **Developers > Logs** the first request timed out on the client side or returned a gateway timeout, and the second request carries no `Idempotency-Key` header.

**Cause.** The client retried a create request without reusing an idempotency key.

**Fix.** Refund the extra charge, then make every retry reuse the original `Idempotency-Key`. See [Charges](charges.md#idempotent-requests).

### Two invoices on the day of a plan change

**Evidence.** The customer changed plans and two paid invoices for the same subscription were created the same day: a partial proration invoice and a full invoice for the new plan. The plan-change request contains `billing_cycle_anchor=now`.

**Cause.** Restarting the billing cycle together with immediate proration invoices bills the overlapping period twice.

**Fix.** Stop sending `billing_cycle_anchor=now` for ordinary plan changes and credit or refund the overlap to affected customers. See [Invoices and billing](invoices-and-billing.md#double-invoices-after-a-plan-change).

## Payouts not arriving or smaller than expected

Open **Payouts** and **Settings > Account status**.

### Payouts paused after banking details changed

**Evidence.** No payouts since the payout destination was changed. The balance keeps growing. The destination status is `verification_required`.

**Cause.** The new bank account has not been verified with micro-deposits.

**Fix.** Have a Finance or Admin member enter the two micro-deposit amounts in **Settings > Payouts > Verify account**. The accumulated balance is paid out on the next scheduled date. See [Payouts](payouts.md#payout-destination-and-bank-verification).

### Every payout smaller by a fixed percentage

**Evidence.** Payouts are consistently lower than net sales by a fixed percentage, starting on a specific date. **Settings > Account status** shows a rolling reserve, usually after the dispute rate rose above 1.0%.

**Cause.** A rolling reserve holds part of each day's volume for the holding period.

**Fix.** Explain the reserve and its release schedule to the finance team, reduce the dispute rate, and request a review after 30 days. See [Payouts](payouts.md#rolling-reserves).
