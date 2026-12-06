# Multi-Currency Pricing

If you sell to customers in several countries, you can show prices in their own currency and still receive funds in your preferred one. This guide explains how Ledgerline handles prices, charges and conversion across currencies.

## Presentment and settlement currency

The **presentment currency** is the currency in which the customer sees and pays the price. The **settlement currency** is the currency in which funds arrive in your balance and are paid out. When the two differ, Ledgerline converts the funds at a daily exchange rate with a conversion fee that appears in your pricing agreement. Every converted charge records the rate used so that you can reconcile it later.

## Setting prices

There are two common approaches:

1. **Converted prices.** Keep one base price and convert it at display time. This is easy to maintain, but the customer's price changes whenever exchange rates move.
2. **Fixed local prices.** Define a separate price for each currency, such as 19.99 USD, 18.49 EUR and 2,990 JPY. Customers see stable, attractive numbers, and you control the margin in each market.

For subscriptions, a price object can contain one amount per supported currency. A subscription uses the currency of its first invoice and keeps it for its lifetime, so choose carefully when the customer signs up.

## Amounts in minor units

Remember that currencies have different numbers of decimal places. US dollars and euros use two decimals, so `amount: 1999` means 19.99. Japanese yen and Korean won have none, so `amount: 1999` means 1,999 yen or won. A few currencies have three decimals. Use a currency-aware library when you format and parse amounts.

```json
{ "amount": 1850, "currency": "eur" }
```

## Refunds

A refund is always issued in the currency of the original charge. Because exchange rates change, the amount you receive back in your settlement currency may differ from the amount originally received. Ledgerline reports this difference in the transaction details.

## Reporting

Reports can be filtered and grouped by currency. The payout reconciliation report shows both the presentment amount and the settled amount for each converted transaction, along with the exchange rate.

## Recommendations

- Use the settlement currency that matches your main costs to limit conversion.
- Round local prices to attractive values and review them each quarter.
- Show the currency code on checkout pages when several currencies use the same symbol.
- Test each currency in test mode before enabling it for customers.

See also the guide on accepting cards in South Korea for notes on the won.
