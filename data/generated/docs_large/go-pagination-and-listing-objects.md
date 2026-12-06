# Go SDK: Pagination and Listing Objects

Every list endpoint in the Ledgerline API returns a bounded page of results. The Go library exposes these pages directly and also offers a helper that walks through all pages for you. This guide explains how cursor-based pagination works and how to use each style from Go.

## How list responses are shaped

A list request returns an object with three fields: `object`, which is always `list`, a `data` array holding the results, and a boolean `has_more` that tells you whether additional results exist. Results are ordered by creation time with the newest first. You can list charges, refunds, payouts, customers, subscriptions, invoices and events in the same way.

## Page size and cursors

The `limit` parameter controls the page size. It accepts values from 1 to 100 and defaults to 10. To move forward, pass `starting_after` with the identifier of the last object you received. To move backward, pass `ending_before` with the identifier of the first object. Cursors are object identifiers, never page numbers, so inserting new objects while you paginate does not cause you to skip or repeat items.

## Fetching a single page

```go
list, err := client.Charges.List(ctx, &ledgerline.ChargeListParams{
    Limit:    ledgerline.Int64(50),
    Customer: ledgerline.String("cus_8f2a91"),
})
for _, c := range list.Data {
    fmt.Println(c.ID, c.Amount)
}
if list.HasMore {
    last := list.Data[len(list.Data)-1].ID
    // pass last as StartingAfter on the next request
    _ = last
}
```

Filters such as `customer`, `status` and the `created` range can be combined with pagination. When you add a filter, keep it identical across every page of one traversal.

## Automatic pagination

If you want every matching object, use the auto-pagination helper. It requests pages lazily, so memory use stays flat even for very large result sets.

```go
iter := client.Charges.Iter(ctx, &ledgerline.ChargeListParams{
    Limit: ledgerline.Int64(100),
})
for iter.Next() {
    process(iter.Charge())
}
if err := iter.Err(); err != nil {
    return err
}
```

Auto-pagination issues one HTTP request per page. A traversal of a large account can therefore consume a meaningful share of your rate limit, which is 100 requests per second in live mode and 25 in test mode. Use the maximum page size of 100 to keep the number of requests low, and stop iterating as soon as you have what you need.

## Practical advice

- Prefer filters over client-side filtering. Narrowing by `customer` or `created` is faster and cheaper than downloading everything.
- For recurring exports, store the identifier of the newest object you processed and resume from there on the next run.
- For large data sets that you analyze offline, the CSV exports in the dashboard are often a better fit than the API.
- If a request returns a `429` response, wait for the number of seconds in `Retry-After` before continuing. The library does this automatically when retries are enabled.
