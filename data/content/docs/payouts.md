# Payouts

A payout transfers money from your Ledgerline balance to your bank account. Payouts happen automatically on a schedule, or manually when you request one.

## Balance states

Your balance has two parts:

- **Pending**: funds from recent charges that are still within the settlement period.
- **Available**: funds that can be paid out.

Charges become available after the settlement period, which is 2 business days (T+2) for most accounts. Refunds, dispute amounts, and fees are deducted from the balance as they happen.

## Payout schedule

The default schedule is **daily**: each business day Ledgerline creates a payout of the funds that became available that day. You can change the schedule to weekly or monthly in **Settings > Payouts**. With a schedule, Ledgerline creates a `po_` object and sends `payout.created`, then `payout.paid` when the bank confirms receipt, or `payout.failed` if the bank rejects it.

Arrival time depends on the destination bank and country. Most payouts in the US, the EU, the UK, and South Korea arrive within one business day of the payout date.

## Payout destination and bank verification

Payouts go to the bank account set in **Settings > Payouts > Payout destination**. Every new or changed bank account must be verified before payouts resume:

1. When you add or change the destination, Ledgerline sends two small deposits (micro-deposits) to the new account within one to two business days.
2. Someone with the **Finance** or **Admin** role enters the two amounts in **Settings > Payouts > Verify account**.
3. Payouts resume on the next scheduled date after verification.

While verification is pending, payouts are **paused** and the balance keeps growing. The dashboard shows a banner on the payout settings page, and the destination's status is `verification_required`. This is the most common reason payouts stop right after a finance team updates banking details. If the micro-deposits do not appear within three business days, check the account number and holder name, or re-send the deposits from the same page. Once the account is verified, the accumulated balance is paid out with the next scheduled payout; you can also trigger a manual payout.

## Rolling reserves

To protect against chargeback losses, Ledgerline may apply a **rolling reserve** to an account. A reserve holds a percentage of each day's charge volume for a fixed period (typically 90 days) and then releases it automatically on a rolling basis.

Reserves are applied when risk signals cross a threshold, most often when the account's dispute rate rises above 1.0% of charges in a calendar month, or after a sudden change in business volume. When a reserve is applied:

- Each payout is smaller than the net sales for the period by about the reserve percentage.
- **Settings > Account status** shows the reserve percentage, the start date, the holding period, and the release schedule.
- The amount held in reserve appears as a separate line in the balance summary and in payout reconciliation reports.

Reserved funds are not lost; they are released after the holding period. To have a reserve reviewed:

1. Bring the dispute rate below 1.0% (respond to disputes with evidence, use clear statement descriptors, and refund customers who ask before they dispute).
2. After at least 30 days at the lower rate, request a review from **Settings > Account status > Request review**. Include your dispute reduction measures.
3. Ledgerline reviews within five business days and may lower the percentage or remove the reserve.

## Manual payouts

With the `payouts:write` scope you can create a payout of any part of your available balance:

```http
POST /v1/payouts
{"amount": 250000, "currency": "usd"}
```

Manual payouts are not possible while the destination is unverified.

## Failed payouts

If the bank rejects a payout, for example because the account was closed, Ledgerline returns the funds to your balance, sends `payout.failed` with a `failure_code`, and pauses the schedule until you update the destination.

## Reconciliation

Each payout lists the balance transactions it contains: charges, refunds, fees, disputes, and reserve movements. Download the payout reconciliation report from **Reports > Payouts** to match each bank deposit with the underlying transactions.
