# Charges

A charge moves money from a customer's card to your Ledgerline balance. You create charges from your backend with a secret or restricted key that has the `charges:write` scope.

## Creating a charge

```http
POST /v1/charges
Authorization: Bearer sk_live_...
Idempotency-Key: checkout-7f3a9b21
Content-Type: application/json

{
  "amount": 12900,
  "currency": "usd",
  "customer": "cus_N4k2",
  "payment_method": "pm_1Qa9",
  "description": "Order 48113",
  "metadata": {"order_id": "48113"}
}
```

A successful response has `status: "succeeded"` and a `balance_transaction` describing the fee and the net amount added to your balance. If the card is declined, the API returns HTTP 402 with a `card_error` and a `decline_code`.

### Amounts and currencies

Amounts are integers in the smallest unit of the currency: cents for USD and EUR, pence for GBP, and whole won for KRW (`"amount": 59000` is 59,000 KRW). Ledgerline supports more than 130 presentment currencies; your balance is kept in your settlement currency.

### Metadata

Use `metadata` to store your own identifiers, such as an order number. Metadata is returned on every read and is searchable in the dashboard. It is the easiest way to match a Ledgerline charge with a record in your system.

## Idempotent requests

Network problems can leave your system unsure whether a request succeeded. For example, your HTTP client may time out after 30 seconds while Ledgerline has already created the charge. If your code then retries the request, the retry is a new request and creates a second charge, and the customer is billed twice.

Send an `Idempotency-Key` header with every request that creates an object. Ledgerline stores the result of the first request with a given key for 24 hours. A retry with the same key and the same parameters returns the stored result instead of creating a new charge. A retry with the same key but different parameters fails with HTTP 409 `idempotency_error`.

Guidelines:

1. Generate the key once per logical operation, for example from your order ID and attempt number (`order-48113-pay`), and store it before sending the request.
2. Reuse exactly the same key when you retry that operation after a timeout, a connection error, or a `5xx` response.
3. Never generate a fresh key inside the retry loop. This is the most common cause of duplicate charges.
4. The official SDKs add an idempotency key automatically to `POST` requests and reuse it on their own retries. If you wrap the SDK in your own retry logic, pass an explicit `idempotency_key` so that your retries reuse it too.

### Recognising duplicate charges from retries

Duplicate charges caused by retries have the same customer, amount, and description, and were created within a few seconds of each other. In **Developers > Logs**, the first request usually shows a long duration or a gateway timeout returned to the client, and the follow-up request has no `Idempotency-Key` header or a different one. To resolve an affected order:

1. Refund the extra charge in full (see [Refunds](refunds.md)). Refund the later charge so that your order records keep pointing to the first one.
2. Fix the retry code so that every retry reuses the original idempotency key.
3. Search for other pairs: filter charges by customer and amount within a short window, or export them as CSV.

## Listing and searching charges

`GET /v1/charges` returns charges in reverse chronological order, 10 per page by default and up to 100 with `limit`. Use `starting_after` with the last ID to fetch the next page. Filter with `customer`, `created[gte]`, and `created[lte]`. The search endpoint `GET /v1/charges/search?query=metadata['order_id']:'48113'` finds charges by metadata.

## Statement descriptors

The statement descriptor is the text your customer sees on their card statement. Set a default in **Settings > Public details** and override the dynamic suffix per charge with `statement_descriptor_suffix`. Clear descriptors reduce disputes because customers recognise the payment.

## Disputes

If a customer disputes a charge with their bank, Ledgerline creates a dispute object, deducts the disputed amount and a dispute fee from your balance, and notifies you with the `charge.dispute.created` event. Respond with evidence within the deadline shown in the dashboard. A high dispute rate can lead to a rolling reserve on payouts; see [Payouts](payouts.md).

## Related

- [Refunds](refunds.md)
- [Webhooks](webhooks.md) for `charge.succeeded` and `charge.failed` events
- [Rate limits](rate-limits.md) for retry timing on HTTP 429
