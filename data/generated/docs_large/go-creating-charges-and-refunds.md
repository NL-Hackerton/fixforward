# Go SDK: Creating Charges and Refunds

This guide shows how to create a charge and issue a refund with the Go library. It assumes you have already installed the package and configured a client as described in the installation guide. Object identifiers follow the usual Ledgerline prefixes: charges begin with `ch_`, refunds with `re_` and customers with `cus_`.

## Creating a charge

A charge requires an amount in the currency's minor unit, a three-letter currency code and a payment method. An `amount` of `1999` with the currency `usd` represents 19.99 US dollars. Currencies without a minor unit, such as the Korean won, use the whole-number value directly, so `amount: 1999` in `krw` is 1,999 won.

```go
params := &ledgerline.ChargeParams{
    Amount:        ledgerline.Int64(1999),
    Currency:      ledgerline.String("usd"),
    Customer:      ledgerline.String("cus_8f2a91"),
    PaymentMethod: ledgerline.String("pm_test_visa"),
}
params.SetIdempotencyKey("order-8841-attempt-1")
charge, err := client.Charges.New(ctx, params)
if err != nil {
    return err
}
fmt.Println(charge.ID, charge.Status)
```

Always pass an idempotency key when you create a charge. The key is sent in the `Idempotency-Key` header, and the API stores it for 24 hours. If your process crashes or the network drops after the request was sent, retrying with the same key returns the original result instead of creating a second charge. Derive the key from something stable in your own system, such as an order identifier and an attempt counter, rather than from a random value generated on every call.

## Issuing a refund

A refund references the original charge. Leave out the amount to refund the full remaining balance of the charge, or pass an amount in minor units for a partial refund. Several partial refunds are allowed as long as their total does not exceed the charge amount.

```go
refund, err := client.Refunds.New(ctx, &ledgerline.RefundParams{
    Charge: ledgerline.String(charge.ID),
    Amount: ledgerline.Int64(500),
})
```

Refunds require the `refunds:write` scope when you use a restricted key. The refund object is returned immediately with a status that moves from `pending` to `succeeded` once the card network accepts it.

## Handling errors

Wrap calls so that you can distinguish transient problems from permanent ones. Rate limit errors should be retried after the delay given in `Retry-After`. Card declines and validation errors will not succeed if you repeat them unchanged, so surface them to the customer or to your support tooling.

```go
var rlErr *ledgerline.RateLimitError
if errors.As(err, &rlErr) {
    time.Sleep(rlErr.RetryAfter)
} else if err != nil {
    log.Printf("charge failed: %v", err)
}
```

Log the request identifier that every error carries. Support can use it to find the exact request on the Ledgerline side.

## Next steps

Do not rely on the synchronous response alone to fulfill an order. Subscribe to webhook events such as `charge.succeeded` and `refund.updated` so that your system learns about later status changes. If something looks wrong, read `troubleshooting.md` before contacting support.
