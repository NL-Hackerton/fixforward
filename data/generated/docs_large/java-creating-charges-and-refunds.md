# Java SDK: Creating Charges and Refunds

This guide shows how to create a charge and issue a refund with the Java library. It assumes you have already installed the package and configured a client as described in the installation guide. Object identifiers follow the usual Ledgerline prefixes: charges begin with `ch_`, refunds with `re_` and customers with `cus_`.

## Creating a charge

A charge requires an amount in the currency's minor unit, a three-letter currency code and a payment method. An `amount` of `1999` with the currency `usd` represents 19.99 US dollars. Currencies without a minor unit, such as the Korean won, use the whole-number value directly, so `amount: 1999` in `krw` is 1,999 won.

```java
ChargeCreateParams params = ChargeCreateParams.builder()
    .setAmount(1999L)
    .setCurrency("usd")
    .setCustomer("cus_8f2a91")
    .setPaymentMethod("pm_test_visa")
    .build();
RequestOptions options = RequestOptions.builder()
    .setIdempotencyKey("order-8841-attempt-1")
    .build();
Charge charge = client.charges().create(params, options);
```

Always pass an idempotency key when you create a charge. The key is sent in the `Idempotency-Key` header, and the API stores it for 24 hours. If your process crashes or the network drops after the request was sent, retrying with the same key returns the original result instead of creating a second charge. Derive the key from something stable in your own system, such as an order identifier and an attempt counter, rather than from a random value generated on every call.

## Issuing a refund

A refund references the original charge. Leave out the amount to refund the full remaining balance of the charge, or pass an amount in minor units for a partial refund. Several partial refunds are allowed as long as their total does not exceed the charge amount.

```java
RefundCreateParams refundParams = RefundCreateParams.builder()
    .setCharge(charge.getId())
    .setAmount(500L)
    .build();
Refund refund = client.refunds().create(refundParams);
```

Refunds require the `refunds:write` scope when you use a restricted key. The refund object is returned immediately with a status that moves from `pending` to `succeeded` once the card network accepts it.

## Handling errors

Wrap calls so that you can distinguish transient problems from permanent ones. Rate limit errors should be retried after the delay given in `Retry-After`. Card declines and validation errors will not succeed if you repeat them unchanged, so surface them to the customer or to your support tooling.

```java
try {
    client.charges().create(params);
} catch (RateLimitException e) {
    Thread.sleep(e.getRetryAfter().toMillis());
} catch (LedgerlineException e) {
    logger.error("{} (request {})", e.getMessage(), e.getRequestId());
}
```

Log the request identifier that every error carries. Support can use it to find the exact request on the Ledgerline side.

## Next steps

Do not rely on the synchronous response alone to fulfill an order. Subscribe to webhook events such as `charge.succeeded` and `refund.updated` so that your system learns about later status changes. If something looks wrong, read `troubleshooting.md` before contacting support.
