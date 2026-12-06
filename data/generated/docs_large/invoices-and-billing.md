# Invoices and billing

Ledgerline Billing lets you charge customers on a recurring basis with subscriptions and itemised invoices. This page also explains how your own Ledgerline plan is billed.

## Subscriptions

A subscription links a customer to one or more prices and creates an invoice at the start of each billing cycle. The cycle is set by the **billing cycle anchor**, the date from which monthly or yearly periods are counted.

```http
POST /v1/subscriptions
{"customer": "cus_N4k2", "items": [{"price": "price_growth_monthly"}]}
```

When the invoice is finalised, Ledgerline charges the customer's default payment method automatically and sends `invoice.paid` or `invoice.payment_failed`.

## Changing plans and proration

Customers often upgrade or downgrade in the middle of a billing period. Two parameters on `POST /v1/subscriptions/{id}` decide what happens:

| Parameter | Values | Effect |
|---|---|---|
| `proration_behavior` | `create_prorations` (default), `always_invoice`, `none` | Whether unused time on the old plan is credited and remaining time on the new plan is charged |
| `billing_cycle_anchor` | `unchanged` (default), `now` | Whether the billing period continues or restarts on the day of the change |

With the defaults (`create_prorations` and `unchanged`), the credit for unused time and the charge for the remaining time are added as proration line items to the **next** regular invoice. The customer pays one invoice per period.

### Double invoices after a plan change

If an integration sends `billing_cycle_anchor=now` together with `proration_behavior=always_invoice` (or `create_prorations`), Ledgerline does two things on the day of the change:

1. It issues a proration invoice for the partial period on the new plan, and
2. it restarts the billing cycle and immediately issues a full invoice for the new plan.

Both invoices are paid the same day, so the customer sees two charges and usually reports being billed twice. The amounts differ: one is a partial amount and one is the full new plan price. **Invoices** in the dashboard shows both, linked to the same subscription and created within seconds of each other.

To fix the integration and the affected customers:

1. Change the plan-change call to omit `billing_cycle_anchor` (or send `unchanged`) and keep `proration_behavior=create_prorations`, so the proration goes on the next regular invoice.
2. For each affected customer, credit or refund the overlapping amount. The simplest way is a partial refund of the proration invoice's charge, or a customer balance credit applied to the next invoice.
3. Tell the customer the next invoice date, which is now the date of the plan change.

Use `billing_cycle_anchor=now` only when you deliberately want a new cycle to start, for example when moving from monthly to yearly billing, and set `proration_behavior=none` in that case if the full invoice already covers the period.

## Invoices

Invoices move through `draft`, `open`, `paid`, `void`, and `uncollectible`. You can add one-off invoice items before an invoice is finalised. Customers can pay open invoices through the hosted invoice page. Credit notes reduce the amount of a finalised invoice and can refund or credit the customer.

## Failed subscription payments

When an automatic payment fails, Ledgerline retries according to the schedule in **Settings > Billing > Retries** (by default after 3, 5, and 7 days) and emails the customer with a link to update their card. After the final retry, the subscription is canceled or marked unpaid, depending on your settings.

## Taxes

Enable tax calculation in **Settings > Tax** to add sales tax or VAT based on the customer's address. Tax amounts appear as separate lines on invoices.

## Your Ledgerline plan

Ledgerline itself bills your account monthly:

| Plan | Monthly fee | Card rate | Included |
|---|---|---|---|
| Starter | 0 USD | 2.9% + 0.30 USD | Payments, refunds, payouts |
| Growth | 499 USD | 2.6% + 0.25 USD | Billing, reports, two regions |
| Scale | 1,999 USD | Custom | Data residency, dedicated support, custom reserves review |

The monthly fee is invoiced on the first day of each month and paid from your Ledgerline balance or the billing card on file. Processing fees are deducted per transaction. **Settings > Billing > Invoices** lists your Ledgerline invoices with downloadable PDFs.
