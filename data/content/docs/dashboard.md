# Dashboard

The Ledgerline dashboard at `https://dashboard.ledgerline.example` is where your team manages payments, payouts, billing, and developer settings. This page describes the main areas and the roles that can use them.

## Home

The home page shows today's gross volume, successful and failed payments, the available and pending balance, the next payout date, and alerts that need attention, such as failing webhook endpoints, unverified payout destinations, or open disputes with close deadlines.

## Payments

**Payments** lists charges with filters for status, amount, customer, date, and metadata. Opening a charge shows its timeline: creation, the card network response, refunds, disputes, and the related events and API requests. From a charge you can issue a full or partial refund and copy IDs for support requests.

**Payments > Refunds** and **Payments > Disputes** list those objects with their own filters. Disputes show the response deadline and an evidence form.

## Balances and payouts

**Balances** shows the available, pending, and reserved parts of your balance. **Payouts** lists every payout with its status (`pending`, `in_transit`, `paid`, `failed`, or `canceled`), the expected arrival date, and a reconciliation view of the transactions it contains. Payout settings, including the schedule and the payout destination, are under **Settings > Payouts**.

## Billing

**Billing** contains customers, subscriptions, invoices, prices, and coupons. The subscription page shows the current plan, the billing cycle anchor, upcoming invoice preview, and the history of plan changes with their proration line items.

## Developers

- **API keys**: create, roll, and restrict keys; see last use and request counts per key.
- **Logs**: every API request for 30 days with method, path, status, key suffix, duration, idempotency key, and the request and response bodies (card data is redacted).
- **Webhooks**: endpoints, subscribed events, and every delivery attempt with the response status, response body excerpt, latency, and any TLS or connection error. Failed attempts can be resent individually or in bulk.
- **Events**: the last 30 days of events, whether or not they were delivered.
- **Rate limits**: request rate and 429 counts per endpoint.

The webhook attempt view is the quickest way to see why deliveries fail. An attempt with an HTTP status means your endpoint answered; read the response body excerpt. An attempt without a status means the connection or the TLS handshake did not complete; the error column shows the reason.

## Settings

- **Account status**: account standing, any restrictions or reserves, and verification requirements.
- **Team**: invite members and assign roles.
- **Public details**: business name, support contact, and statement descriptor.
- **Data residency**: the region where account data is stored and the API host to use.
- **Billing**: your Ledgerline plan, invoices, and billing card.

## Roles

| Role | Can |
|---|---|
| Admin | Everything, including team management and key creation |
| Developer | API keys, logs, webhooks, test mode data; view payments |
| Finance | Payouts, balances, reports, payout destination verification |
| Support | View payments and customers, issue refunds up to a configured limit |
| Viewer | Read-only access to payments and reports |

Changes to payout destinations, API keys, and team roles are recorded in **Settings > Security history** with the member, time, and IP address of the session.

## Two-factor authentication

Every member must enable two-factor authentication with an authenticator app or a security key. Admins can require security keys for roles with access to payouts.

## Exports

Most lists can be exported as CSV. Large exports run in the background and are emailed when ready. Scheduled reports are configured in **Reports**.
