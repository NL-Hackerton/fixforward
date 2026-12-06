# Webhooks

Webhooks notify your systems when something happens in your Ledgerline account, for example when a charge succeeds, a refund completes, an invoice is paid, or a payout arrives. Ledgerline sends each event as an HTTPS `POST` with a JSON body to every endpoint subscribed to that event type.

## Registering an endpoint

1. Open **Developers > Webhooks** in the dashboard and choose **Add endpoint**.
2. Enter a public HTTPS URL, for example `https://api.example.com/webhooks/ledgerline`.
3. Select the event types you need. Subscribing only to what you process keeps traffic low.
4. Copy the signing secret (`whsec_...`). It is shown in full only once; you can roll it later.

## Endpoint requirements

- **HTTPS with a valid certificate.** The endpoint must present a certificate issued by a publicly trusted certificate authority, valid for the endpoint host name, not expired, and served with the full intermediate chain. Ledgerline negotiates TLS 1.2 or later. Self-signed certificates are rejected.
- **Fast response.** Return a `2xx` status within 10 seconds. Do slow work asynchronously after responding.
- **No redirects.** Register the final URL.

When the TLS handshake fails, Ledgerline records the attempt as failed with no HTTP status and a handshake error such as `certificate has expired` or `unable to get local issuer certificate`. Your application logs show no incoming request in that case, because the connection never reaches your web server. Renew the certificate, deploy it with the full chain, and confirm the expiry date with `openssl s_client -connect host:443 -servername host`. Then resend the failed events (see below).

## Retries

Ledgerline retries failed deliveries with exponential backoff for up to 3 days. A delivery counts as failed when the endpoint returns a non-`2xx` status, the TLS handshake fails, the connection cannot be established, or no response arrives within 10 seconds. After repeated failures the dashboard marks the endpoint as **Failing** and the technical contacts receive an email. Events that are still undelivered after 3 days are dropped from the retry queue but stay available in **Developers > Events** for 30 days.

To resend events after fixing a problem, open the endpoint, filter attempts by **Failed**, and choose **Resend**. You can also call `POST /v1/events/{id}/resend`.

## Verifying signatures

Every delivery includes a `Ledgerline-Signature` header:

```text
Ledgerline-Signature: t=1763251200,v2=3f9a1c...e07b
```

- `t` is the Unix time at which Ledgerline signed the payload.
- `v2` is an HMAC-SHA256 of the string `{t}.{raw_body}` computed with your endpoint's signing secret.

The legacy `v1` scheme was retired on 2026-11-16; see the [Changelog](changelog.md). Official SDKs from version 5.0 verify `v2`:

```python
import ledgerline

event = ledgerline.Webhook.construct_event(
    payload=request.body,            # raw bytes, not parsed JSON
    sig_header=request.headers["Ledgerline-Signature"],
    secret=os.environ["LEDGERLINE_WEBHOOK_SECRET"],
    tolerance=300,
)
```

Verification fails when the payload was modified (for example by a framework that re-serialises JSON), when the wrong secret is used (each endpoint has its own), when the signature scheme does not match, or when the timestamp is outside the tolerance.

### Timestamp tolerance and server clocks

To prevent replay attacks, the SDKs reject events whose timestamp `t` differs from the receiving server's clock by more than the tolerance, 300 seconds by default. The error message is `Timestamp outside the tolerance zone`, and your endpoint usually answers `400`.

This error is almost always caused by a wrong system clock on the receiving host, not by Ledgerline. It often appears after moving the handler to a new virtual machine or container host where time synchronisation is not configured, and it can be intermittent when only some hosts behind a load balancer drift. To fix it:

1. Check the clock offset on every host that receives webhooks, for example with `chronyc tracking` or `timedatectl`.
2. Enable NTP synchronisation (chrony or systemd-timesyncd) and confirm the offset is below one second.
3. Keep the tolerance at 300 seconds. Do not disable timestamp checks or raise the tolerance to hide the drift.
4. Resend the failed events from the dashboard.

## Rolling the signing secret

Choose **Roll secret** on the endpoint. Both the old and new secrets sign deliveries for up to 24 hours so you can deploy the new secret without failures.

## Best practices

- Store the event ID and ignore duplicates; deliveries can arrive more than once.
- Do not rely on event order; fetch the latest object state if order matters.
- Respond `200` before running long jobs.
- Monitor the **Failing** status and the endpoint email alerts.
