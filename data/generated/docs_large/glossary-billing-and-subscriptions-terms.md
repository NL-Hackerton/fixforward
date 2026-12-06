# Glossary: Billing and Subscriptions Terms

The terms below describe the objects and concepts used when you bill customers repeatedly. They apply to subscriptions, invoices and the customer portal.

## Customer

A record that represents a person or business you bill. Customer identifiers begin with `cus_`, and a customer holds saved payment methods, an email address and billing details.

## Subscription

An agreement to bill a customer on a recurring schedule. Subscription identifiers begin with `sub_` and reference one or more prices.

## Price

The amount, currency and billing interval that define how much a customer pays. A product can have several prices, for example monthly and yearly.

## Invoice

A document that lists the amounts a customer owes for a billing period. Invoice identifiers begin with `in_`.

## Billing cycle

The repeating period between invoices, such as one month. The cycle anchor is the day on which each new period begins.

## Proration

The adjustment applied when a subscription changes in the middle of a cycle. The customer is credited for unused time on the old price and charged for the remaining time on the new one.

## Trial period

A span at the start of a subscription during which no payment is collected. When the trial ends, the first invoice is generated automatically.

## Dunning

The process of retrying failed subscription payments and notifying the customer. Retry timing and email templates are configurable in the dashboard.

## Credit note

A document that reduces the amount owed on an invoice after it has been finalized, for example because of a service issue.

## Usage-based billing

A pricing model in which the invoice amount depends on reported consumption during the cycle, such as the number of API calls.

## Coupon

A reusable discount that can be applied to a customer or subscription as a fixed amount or a percentage, for a limited or unlimited time.

## Cancellation

The ending of a subscription. It can take effect immediately or at the end of the current period, and the choice determines whether a final invoice is created.
