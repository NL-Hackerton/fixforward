# API keys

API keys authenticate every request to the Ledgerline API. Send the key as a bearer token:

```http
Authorization: Bearer sk_live_51Hx...
```

Keys are bound to one account, one mode (test or live), and one data residency region. Treat secret and restricted keys like passwords: keep them in a secret manager, never in source control or client-side code.

## Key types

| Prefix | Type | Use |
|---|---|---|
| `sk_test_` | Secret, test mode | Development and automated tests |
| `sk_live_` | Secret, live mode | Full access to every live endpoint |
| `rk_live_` | Restricted, live mode | Only the scopes selected when the key was created |
| `pk_live_` / `pk_test_` | Publishable | Card tokenisation in browsers and mobile apps; cannot read data |

Secret keys can call every endpoint. Use them only on systems that need broad access, such as your main backend.

## Restricted keys and scopes

A restricted key carries an explicit list of scopes. Each scope grants one action on one resource family:

| Scope | Allows |
|---|---|
| `charges:read` / `charges:write` | Read charges / create and update charges |
| `refunds:read` / `refunds:write` | Read refunds / create refunds |
| `payouts:read` / `payouts:write` | Read payouts / create manual payouts and change payout settings |
| `customers:read` / `customers:write` | Read customers / create and update customers |
| `invoices:read` / `invoices:write` | Read invoices / create, finalise, and void invoices |
| `webhooks:write` | Manage webhook endpoints |

A request made with a restricted key that lacks the scope for the endpoint fails with HTTP 403 and `permission_error`. The key itself is still valid, so other calls with the same key keep working. This pattern, where reads succeed and one kind of write fails, almost always means a missing scope.

To add a scope:

1. Open **Developers > API keys** in the dashboard.
2. Select the restricted key and choose **Edit scopes**.
3. Add the scope the failing endpoint needs (for example `refunds:write` for `POST /v1/refunds`) and save.

Scope changes take effect within one minute. You do not need to deploy a new key. Avoid replacing a restricted key with a secret key to work around a missing scope; that grants far more access than the service needs.

## Rolling keys

Rolling replaces a key with a new one without downtime. When you choose **Roll key**, Ledgerline creates a replacement and keeps the old key working for an overlap window. The default overlap is 24 hours; you can choose from 1 hour up to 7 days. When the window ends, the old key expires and every request that still uses it fails with HTTP 401 and `authentication_error`.

A typical failure looks like this: a key was rolled, the new key was deployed to some hosts but not to others (for example a worker pool, a cron server, or a second region), and everything kept working during the overlap. When the overlap ends, only the hosts with the old key start failing. The dashboard shows the old key as **Expired** with its expiry time.

Recommended rollout:

1. Roll the key with an overlap that is longer than your slowest deployment.
2. Update the secret in your secret manager and redeploy every service that uses it, including batch jobs and secondary regions.
3. In **Developers > API keys**, check **Last used** for the old key. When it has not been used for several hours, the rollout is complete.
4. If the overlap ended before the rollout finished, deploy the replacement key to the remaining hosts. An expired key cannot be reactivated.

## Expired, revoked, and unknown keys

| State | Result | What to do |
|---|---|---|
| Expired after a roll | 401 `authentication_error` | Deploy the replacement key to every host |
| Revoked manually | 401 `authentication_error` | Create or roll a new key |
| Key from another mode | 401 or `resource_missing` | Use the key for the correct mode |
| Key used on the wrong regional host | 401 `authentication_error` | Call the host of the account's region; see [Regions and data residency](regions-and-data-residency.md) |

Creating a brand-new key does not help when the problem is the host: keys are only accepted by the API host of the region where the account resides.

## Auditing key usage

**Developers > API keys** lists each key with its creation time, scopes, last use, and the number of requests in the past 24 hours. **Developers > Logs** shows individual requests, the key suffix used, and the response status, which helps identify which hosts still send an expired key.

## Security recommendations

- Use one restricted key per service so a leak affects only one integration.
- Roll keys at least every 12 months and immediately after staff with access leave.
- Keep test and live keys in separate secret stores.
- Never log full keys; Ledgerline shows only the last four characters in the dashboard and in support tools.
