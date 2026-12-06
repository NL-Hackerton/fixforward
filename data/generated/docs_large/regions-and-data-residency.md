# Regions and data residency

Ledgerline stores and processes account data in one of three regions. The region decides where payment records, customer data, logs, and documents are kept, and which API host your integration must call.

## Regions and API hosts

| Region | Code | API host | Typical use |
|---|---|---|---|
| United States | `us` | `https://api.ledgerline.example` | Default for new accounts |
| European Union (Frankfurt) | `eu` | `https://eu.api.ledgerline.example` | Businesses that must keep personal data in the EU |
| Asia Pacific (Seoul) | `ap` | `https://ap.api.ledgerline.example` | Businesses subject to Korean data localisation requirements |

The dashboard, at `https://dashboard.ledgerline.example`, serves all regions and redirects you to the right data after sign-in. The API does not redirect: each regional host only serves accounts that reside in that region.

## Choosing a region

New accounts are created in the US region unless a region is selected during sign-up. Accounts on the Scale plan, and accounts that sign a data processing addendum requiring residency, can move to the EU or AP region.

## Moving an account to another region

A region move is scheduled with your account team and runs during a maintenance window:

1. Ledgerline copies the account data to the target region and verifies it.
2. At the cut-over time, the account starts residing in the target region. From that moment, API requests for the account are only accepted by the target region's host.
3. The original region keeps a read-only copy for 30 days and then deletes it.

Keys, webhook endpoints, signing secrets, and object IDs do not change during a move. Only the API host changes.

### Requests to the old host after a move

After the cut-over, requests sent to the previous region's host fail with HTTP 401 `authentication_error` and the message `The request could not be authorized.` The key is still valid and appears as **Active** in the dashboard, and creating a new key does not help, because the old host no longer knows the account. This often surprises teams when the region move was handled by a legal or compliance team and the engineering team was not told about the cut-over date.

To fix it:

1. Check **Settings > Data residency** for the current region and the required API host.
2. Set the API base URL in your SDK configuration to the regional host, for example:

   ```python
   import ledgerline
   ledgerline.api_base = "https://eu.api.ledgerline.example"
   ```

   ```javascript
   const client = new Ledgerline(process.env.LEDGERLINE_KEY, { host: "eu.api.ledgerline.example" });
   ```

3. Redeploy every service, batch job, and script that calls the API. Hard-coded host names in scripts are a common leftover.
4. Confirm in **Developers > Logs** that new requests reach the regional host and succeed.

## What stays global

Some data is processed globally even for accounts with data residency: card network messages needed to authorise payments, aggregated fraud signals, and the account's sign-in records. These are listed in the data processing addendum.

## Webhooks and regions

Webhook events for an account are sent from the account's region. Endpoint URLs and signing secrets are unchanged by a region move, so no webhook change is needed.

## Compliance documents

Ledgerline publishes a data processing addendum, a list of sub-processors per region, and audit reports (PCI DSS Level 1, SOC 2 Type II) in **Settings > Compliance**. Region-specific documents, such as the EU standard contractual clauses and the Korean personal information processing notice, are available there as well.

## Frequently asked questions

**Can test mode data reside in a different region from live mode?** No. Both modes reside in the account's region.

**Does a region move change fees or payout timing?** No. Pricing and payout schedules are the same in every region.

**Can one company have accounts in several regions?** Yes. Create a separate account per region and use an organisation to manage them together.
