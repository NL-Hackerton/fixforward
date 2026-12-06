# Go SDK: Testing with Test Mode

Test mode lets you exercise your Go integration against the real Ledgerline API without moving money. This guide describes how test mode behaves and shows a minimal automated test written for the standard `testing` package.

## What test mode is

Every account has a live environment and a test environment. The two are completely separate: they have their own keys, customers, charges, subscriptions and webhook endpoints. Objects created with a test key never appear in live mode, and no real card networks or banks are involved. You select the environment simply by choosing which secret key you configure. Keys that start with `sk_test_` use test mode, while keys that start with `sk_live_` use live mode. The dashboard also has a toggle that switches the view between the two.

## Test payment methods

In test mode you pay with special payment method tokens and card numbers. The token `pm_test_visa` always succeeds. Other tokens simulate declines, insufficient funds and expired cards so that you can check how your application reacts. You can also enter the card number 4242 4242 4242 4242 with any future expiry date and any three-digit security code in a hosted form. A full list of test values is available in the dashboard developer section.

## Writing an automated test

```go
func TestChargeSucceeds(t *testing.T) {
    client := ledgerline.NewClient("sk_test_example", nil)
    charge, err := client.Charges.New(context.Background(), &ledgerline.ChargeParams{
        Amount:        ledgerline.Int64(2500),
        Currency:      ledgerline.String("usd"),
        PaymentMethod: ledgerline.String("pm_test_visa"),
    })
    if err != nil || charge.Status != "succeeded" {
        t.Fatalf("unexpected result: %v %v", charge, err)
    }
}
```

Keep the test key out of the repository. Read it from your continuous integration secret store and fail the build clearly when it is missing.

## Limits and behavior to expect

- Test mode is rate limited to 25 requests per second, lower than the 100 requests per second allowed in live mode. Run large test suites with some concurrency control, and let the library retry `429` responses.
- Idempotency keys behave exactly as in live mode and are remembered for 24 hours, so reuse of a fixed key across test runs returns the earlier result. Generate a fresh key per test run.
- Payouts in test mode are simulated and no funds are transferred.
- Webhook events are delivered to test endpoints and are signed with the test signing secret, which starts with `whsec_`.

## Keeping tests clean

Create the customers and charges a test needs inside the test itself, and avoid depending on data left by earlier runs. If your sandbox becomes cluttered, you can reset it from the dashboard as described in the sandbox reset guide. Before going live, switch the key, confirm the API host, and run a small real transaction that you refund afterwards.
