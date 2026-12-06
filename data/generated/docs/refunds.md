# Refunds

A refund returns all or part of a successful charge to the customer's original payment method. Refunds are created with a key that has the `refunds:write` scope, or from the dashboard.

## Creating a refund

```http
POST /v1/refunds
Authorization: Bearer sk_live_...
Idempotency-Key: refund-order-48113-1

{"charge": "ch_3PqL2", "amount": 4900, "reason": "requested_by_customer"}
```

Omit `amount` to refund the full remaining amount. You can create several partial refunds until the charge is fully refunded. Valid `reason` values are `duplicate`, `fraudulent`, and `requested_by_customer`; the reason is shown to your team and used in reporting, not sent to the customer.

As with charges, always send an `Idempotency-Key`. A retried refund without the same key can return money twice.

## Refund lifecycle

| Status | Meaning |
|---|---|
| `pending` | Accepted by Ledgerline and sent to the card network |
| `succeeded` | Processed by the network; the customer's bank will post it |
| `failed` | The card was closed or the bank rejected the refund; funds return to your balance |
| `canceled` | Canceled before it was sent (possible only for a few minutes) |

Most refunds move to `succeeded` within minutes. The customer usually sees the money on their statement within 5 to 10 business days, depending on their bank. Ledgerline cannot speed up the bank's posting time. If a customer asks, share the refund's acquirer reference number (ARN), shown on the refund in the dashboard, so their bank can trace it.

## Effect on your balance

The refunded amount is deducted from your available balance when the refund is created. The original processing fee is not returned. Refunds appear as separate lines in payout reconciliation reports.

## Refunding duplicates

If a customer was charged twice for the same order, refund the extra charge with `reason: "duplicate"`. Before refunding, confirm in the dashboard that there really are two succeeded charges. Duplicates caused by client retries are explained in [Charges](charges.md); duplicates caused by subscription plan changes are explained in [Invoices and billing](invoices-and-billing.md), where a credit or a partial refund of the overlapping period is usually the right fix.

## Refund policy exceptions

Your own refund policy (for example 30 days for physical goods) is enforced by your application, not by Ledgerline. Ledgerline accepts refunds for up to 180 days after the charge. After that, use a separate payout to the customer outside Ledgerline or contact support with the charge ID.

Some businesses agree special refund terms with individual customers, such as extended windows for enterprise contracts. Record those exceptions in your own system or in charge metadata so that agents can find them when a request arrives.

## Webhook events

| Event | When |
|---|---|
| `refund.created` | A refund was created |
| `refund.succeeded` | The network processed the refund |
| `refund.failed` | The refund failed; funds were returned to your balance |
| `charge.refunded` | A charge became fully refunded |

## Reporting

**Payments > Refunds** lists refunds with filters for status, reason, and date. Exports include the original charge, the refund amount, the fee that was kept, and the ARN.
