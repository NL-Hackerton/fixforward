"""Root causes, diagnostic tools and observation templates for the Ledgerline scenario.

Observation templates are ``str.format_map`` templates filled with a per-ticket context built in
``data/generate.py``. Literal braces are doubled.
"""

from __future__ import annotations

DRIFT_DATE = "2026-11-16"  # webhook signature v1 retired; learn seq 33 is the first ticket on/after it
DRIFT_SEQ = 33

TOOLS: list[dict[str, str]] = [
    {"name": "account_status",
     "description": "Account standing, plan, balance, payout schedule, reserves and restrictions."},
    {"name": "api_key_scopes",
     "description": "API keys on the account with type, status, scopes, expiry and restrictions, and which key failing requests used."},
    {"name": "webhook_delivery_logs",
     "description": "Recent webhook delivery attempts per endpoint with HTTP status, response excerpt, TLS or connection errors."},
    {"name": "recent_api_errors",
     "description": "API requests that returned errors recently, grouped by status and error type, with request header details."},
    {"name": "invoice_history",
     "description": "Invoices, subscription and proration line items, Ledgerline plan invoices and balance adjustments."},
    {"name": "payment_method_status",
     "description": "Billing card, payout destination bank accounts and the state of customer cards on recent charges."},
    {"name": "rate_limit_usage",
     "description": "Request rate against the account's rate limits over the last 24 hours, with 429 counts per endpoint."},
    {"name": "region_settings",
     "description": "Data residency region, required API host, region moves and webhook delivery network settings."},
]
TOOL_NAMES = [t["name"] for t in TOOLS]

CLUSTERS = {
    "webhook_failures": "Webhook deliveries fail and events do not reach the customer's system.",
    "auth_rejected": "API requests are rejected with 401 or 403 authorization errors.",
    "duplicate_charge": "An end customer appears to be charged twice.",
    "payout_missing": "A payout does not arrive or is smaller than expected.",
}

# --- Known root causes (12) + post-drift cause -------------------------------------------------

ROOT_CAUSES: list[dict] = [
    # ---- api / webhook_failures
    {
        "id": "webhook_clock_skew",
        "team": "api",
        "cluster": "webhook_failures",
        "title": "Webhook signature timestamp rejected because the receiving server's clock drifted beyond the 300 s tolerance.",
        "symptoms": "Endpoint answers HTTP 400 to many deliveries, often intermittently; signature verification fails although the secret is correct.",
        "signature_tool": "webhook_delivery_logs",
        "signature_template": (
            "Endpoint {endpoint}: {fail_count} of the last {att_count} delivery attempts since {since} failed with HTTP 400; "
            "response body excerpt: 'Timestamp outside the tolerance zone'. Example attempt {evt}: signature header t={ts} "
            "(signed {date} {time}:07 UTC), endpoint Date header {date} {endpoint_time} UTC, a difference of {skew_human}. "
            "Failing attempts were answered by {skew_hosts} of {host_count} endpoint hosts behind the load balancer; the other "
            "hosts accepted the same events. Signature values sent: v1 and v2."
        ),
        "fix_summary": "Synchronise the clock of every webhook-receiving host with NTP, keep the 300 s tolerance, and resend failed events.",
        "fix_steps": [
            "Check the clock offset on every host that receives webhooks (chronyc tracking or timedatectl).",
            "Enable NTP synchronisation (chrony or systemd-timesyncd) and confirm the offset is below one second.",
            "Keep the signature tolerance at 300 seconds; do not disable the timestamp check.",
            "Resend the failed events from Developers > Webhooks > Failed attempts.",
        ],
        "documented": True,
    },
    {
        "id": "webhook_tls_cert_expired",
        "team": "api",
        "cluster": "webhook_failures",
        "title": "Webhook endpoint's TLS certificate expired, so deliveries fail during the handshake.",
        "symptoms": "Dashboard marks the endpoint as failing; the customer's application receives no requests at all.",
        "signature_tool": "webhook_delivery_logs",
        "signature_template": (
            "Endpoint {endpoint}: {fail_count} of the last {att_count} attempts since {since} failed before any HTTP response "
            "with TLS error 'certificate has expired'. Presented leaf certificate: CN={endpoint_host}, notAfter={since} 00:00:00 UTC, "
            "issuer 'Example Public CA R3'. Attempts before {since} succeeded with HTTP 200. Retry queue: {queued} events; "
            "the oldest will be dropped on {drop_date}."
        ),
        "fix_summary": "Renew the endpoint certificate, install it with the full chain, and resend the failed events.",
        "fix_steps": [
            "Renew the TLS certificate for the endpoint host with a publicly trusted CA.",
            "Install it with the full intermediate chain and verify the new notAfter date with openssl s_client.",
            "Resend the failed events before they leave the 3-day retry queue.",
            "Automate certificate renewal and expiry monitoring.",
        ],
        "documented": True,
    },
    {
        "id": "webhook_ip_allowlist_stale",
        "team": "api",
        "cluster": "webhook_failures",
        "title": "Customer network only admits Ledgerline's previous webhook delivery range, so deliveries from the new range time out.",
        "symptoms": "Deliveries time out with no HTTP status; the endpoint is healthy and reachable from the customer's own monitoring.",
        "signature_tool": "region_settings",
        "signature_template": (
            "Data residency region: {region_name} ({region_code}). API host: {api_host}; API traffic normal. Webhook deliveries "
            "for this account moved from 198.51.100.0/24 to 203.0.113.64/26 on {since} 00:00 UTC (range change notice sent by "
            "email on 2026-10-14). Every attempt from 203.0.113.64/26 to {endpoint_host} received no TCP response; a test delivery "
            "from the previous range 198.51.100.0/24 succeeded on {date} {time} UTC. The endpoint network appears to accept "
            "only the previous range."
        ),
        "fix_summary": "Add Ledgerline's new webhook delivery range 203.0.113.64/26 to the customer's inbound network rules and resend failed events.",
        "fix_steps": [
            "Add 203.0.113.64/26 next to 198.51.100.0/24 in the inbound rules in front of the webhook endpoint.",
            "Send a test event from Developers > Webhooks and confirm HTTP 200.",
            "Resend the failed events before they leave the 3-day retry queue.",
            "Subscribe the network team to Ledgerline technical notices so future range changes are applied in time.",
        ],
        "documented": False,
    },
    # ---- api / auth_rejected
    {
        "id": "api_key_missing_scope",
        "team": "api",
        "cluster": "auth_rejected",
        "title": "Restricted API key lacks the scope required by one endpoint, so those writes fail with 403.",
        "symptoms": "One kind of write request fails with 403 permission_error while reads with the same key succeed.",
        "signature_tool": "api_key_scopes",
        "signature_template": (
            "Keys: sk_live_...{key4} (secret, active, last used {date}); rk_live_...{key4b} (restricted, active, created {since} "
            "for '{key_purpose}', scopes: {granted_scopes}). Scope {scope_missing} is not granted. All {err_count} failing "
            "requests used rk_live_...{key4b} on {scope_path}; its read requests succeeded."
        ),
        "fix_summary": "Add the missing scope to the restricted key in Developers > API keys; no redeploy needed.",
        "fix_steps": [
            "Identify the restricted key and the failing endpoint from the request logs.",
            "Open Developers > API keys > Edit scopes and add the scope the endpoint needs.",
            "Retry one failing request and confirm it succeeds (scope changes apply within a minute).",
            "Do not replace the restricted key with a full secret key.",
        ],
        "documented": True,
    },
    {
        "id": "api_key_roll_expired",
        "team": "api",
        "cluster": "auth_rejected",
        "title": "A rolled API key expired after its overlap window while some hosts still use it, so their requests fail with 401.",
        "symptoms": "Some servers fail every request with 401 authentication_error while others succeed.",
        "signature_tool": "api_key_scopes",
        "signature_template": (
            "Keys: sk_live_...{key4} (secret) status expired at {since} {roll_time} UTC, rolled on {roll_date} with a 24 h overlap; "
            "replacement sk_live_...{key4b} active since {roll_date}. Last 24h: {err_count} requests presented the expired key "
            "sk_live_...{key4} from {stale_hosts} hosts ({stale_host_names}); {ok_count} requests used the replacement and succeeded."
        ),
        "fix_summary": "Deploy the replacement key to every host still using the expired rolled key.",
        "fix_steps": [
            "Find the hosts still sending the expired key from the key's last-use data and request logs.",
            "Update the secret on those hosts (workers, cron jobs, secondary regions) to the replacement key and redeploy.",
            "Confirm the expired key shows no new requests and the 401 errors stop.",
            "Next time, choose an overlap window longer than the slowest deployment.",
        ],
        "documented": True,
    },
    {
        "id": "api_region_host_mismatch",
        "team": "api",
        "cluster": "auth_rejected",
        "title": "Account moved to another data residency region but the integration still calls the old API host, so every request fails with 401.",
        "symptoms": "Every API request fails with 401 although the key is active; creating a new key does not help.",
        "signature_tool": "region_settings",
        "signature_template": (
            "Data residency region: {target_region_name} ({target_region_code}); account moved from United States (us) at the "
            "cut-over on {since} 02:00 UTC. Required API host: {target_host}. Last 24h: {req_count} requests reached "
            "api.ledgerline.example and were rejected with 401 because the account no longer resides in us; 0 requests reached "
            "{target_host}. Webhook settings unchanged."
        ),
        "fix_summary": "Point the SDK base URL to the account's regional API host and redeploy all callers.",
        "fix_steps": [
            "Read the current region and required API host in Settings > Data residency.",
            "Set the SDK api_base/host to the regional host in every service, job and script.",
            "Redeploy and confirm in Developers > Logs that requests reach the regional host and succeed.",
        ],
        "documented": True,
    },
    # ---- billing / duplicate_charge
    {
        "id": "charge_retry_no_idempotency",
        "team": "billing",
        "cluster": "duplicate_charge",
        "title": "Client retried a timed-out charge request without reusing an Idempotency-Key, creating a second charge.",
        "symptoms": "Two identical succeeded charges for one order, created seconds apart.",
        "signature_tool": "recent_api_errors",
        "signature_template": (
            "Last 7 days: {dup_pairs} cases where POST /v1/charges returned 504 gateway_timeout to the client after {timeout_s} s "
            "although the charge was created, followed within 2 s by a second POST /v1/charges with the same customer and amount "
            "and no Idempotency-Key header. Example on {date} {time} UTC: ch_{ch1} and ch_{ch2}, both {amount} {cur}, customer "
            "cus_{cus}, both succeeded. No other errors above background level."
        ),
        "fix_summary": "Refund the duplicate charge and make every retry reuse the original Idempotency-Key.",
        "fix_steps": [
            "Refund the later of the two charges in full with reason 'duplicate'.",
            "Generate one Idempotency-Key per logical payment and reuse it on every retry.",
            "Search for other duplicate pairs (same customer and amount within seconds) and refund them.",
        ],
        "documented": True,
    },
    {
        "id": "subscription_proration_overlap",
        "team": "billing",
        "cluster": "duplicate_charge",
        "title": "Plan change sent billing_cycle_anchor=now with immediate proration, so a proration invoice and a full invoice were both charged.",
        "symptoms": "Customer billed twice on the day of a plan change; one partial and one full amount.",
        "signature_tool": "invoice_history",
        "signature_template": (
            "Subscription sub_{sub} (customer cus_{cus}): plan changed from {plan_a} to {plan_b} on {date} {time} UTC via "
            "POST /v1/subscriptions/sub_{sub} with proration_behavior=always_invoice and billing_cycle_anchor=now. Invoices "
            "created: in_{in1} for {prorate_amt} {cur} (proration, remaining period on {plan_b}) and in_{in2} for {full_amt} {cur} "
            "(new billing cycle started immediately), both paid on {date}. {affected_subs} other subscriptions show the same "
            "pattern this month."
        ),
        "fix_summary": "Stop restarting the billing cycle on plan changes and credit or refund the overlapping amount.",
        "fix_steps": [
            "Change the plan-change call to omit billing_cycle_anchor (unchanged) and keep proration_behavior=create_prorations.",
            "Partially refund the proration invoice charge or credit the overlap to the customer balance.",
            "Tell the customer the new next invoice date.",
        ],
        "documented": True,
    },
    {
        "id": "card_authorization_hold",
        "team": "billing",
        "cluster": "duplicate_charge",
        "title": "Checkout card verification left an un-voided authorization for the full amount that the bank shows next to the real charge.",
        "symptoms": "Customer sees two entries on the card but the dashboard has only one succeeded charge.",
        "signature_tool": "payment_method_status",
        "signature_template": (
            "Customer cus_{cus}, card {card_brand} ****{card4_c}: charge ch_{ch1} for {amount} {cur} succeeded on {date} {time} UTC. "
            "A separate card verification at checkout 40 s earlier created an authorization for the same amount that was never "
            "captured or voided; the issuer lists it as pending until it lapses around {lapse_date}. No second charge or capture "
            "exists for this customer. {hold_others} other customers have open checkout verifications of the full order amount "
            "this week."
        ),
        "fix_summary": "Void the open checkout authorization, tell the customer the pending line disappears, and verify cards with a zero amount.",
        "fix_steps": [
            "Void the open authorization from the checkout verification so the issuer drops the pending line.",
            "Tell the customer only one charge was taken and the pending entry disappears within about 7 days.",
            "Change checkout card verification to a zero-amount verification instead of the full order amount.",
            "Do not refund the real charge.",
        ],
        "documented": False,
    },
    # ---- billing / payout_missing
    {
        "id": "payout_bank_verification",
        "team": "billing",
        "cluster": "payout_missing",
        "title": "Payout destination bank account was changed and is not yet verified with micro-deposits, so payouts are paused.",
        "symptoms": "No payouts since banking details changed; the balance keeps growing.",
        "signature_tool": "payment_method_status",
        "signature_template": (
            "Billing card {card_brand} ****{card4}, valid. Payout destination changed on {since} to bank account ****{bank4b} at "
            "{bank_name} ({cur}); status verification_required: two micro-deposits sent on {since}, not confirmed yet. Payouts "
            "paused until verification completes; {held_amt} {cur} waiting for payout. Previous destination ****{bank4} removed "
            "on {since}."
        ),
        "fix_summary": "Confirm the two micro-deposit amounts for the new payout bank account; payouts resume on the next date.",
        "fix_steps": [
            "Have a Finance or Admin member find the two micro-deposits on the new bank account statement.",
            "Enter the amounts in Settings > Payouts > Verify account.",
            "Confirm the held balance is paid out on the next scheduled date or trigger a manual payout.",
        ],
        "documented": True,
    },
    {
        "id": "payout_rolling_reserve",
        "team": "billing",
        "cluster": "payout_missing",
        "title": "A rolling reserve applied after an elevated dispute rate withholds a fixed percentage of each payout.",
        "symptoms": "Every payout is smaller than net sales by a fixed percentage since a specific date.",
        "signature_tool": "account_status",
        "signature_template": (
            "Account {acct} ({customer}): status active, plan {plan}. Rolling reserve: {reserve_pct}% of daily charge volume held "
            "for 90 days, applied on {since} after the 30-day dispute rate reached {dispute_high}% (threshold 1.0%). Last payout "
            "{payout_id} on {date}: gross {payout_gross} {cur}, reserve withheld {reserve_amt} {cur}, fees {fees} {cur}, paid "
            "{payout_paid} {cur}. Reserved so far: {reserved_total} {cur}; first release on {release_date}."
        ),
        "fix_summary": "Explain the rolling reserve and release schedule, lower the dispute rate, and request a review after 30 days.",
        "fix_steps": [
            "Show the customer the reserve percentage, start date and release schedule in Settings > Account status.",
            "Reduce disputes: answer open disputes with evidence, use clear statement descriptors, refund before disputes.",
            "After 30 days below 1.0%, request a reserve review in Settings > Account status.",
        ],
        "documented": True,
    },
    {
        "id": "payout_negative_balance",
        "team": "billing",
        "cluster": "payout_missing",
        "title": "A refund batch larger than the available balance left a deficit that new charges must cover before payouts resume.",
        "symptoms": "No payout is created although charges continue; bank details are unchanged.",
        "signature_tool": "invoice_history",
        "signature_template": (
            "Balance adjustments: {refund_count} refunds totalling {refund_total} {cur} created on {refund_date} (batch via "
            "POST /v1/refunds) exceeded the available balance of {bal_before} {cur}; the account balance stood at -{neg_amt} {cur} "
            "afterwards. New charge volume is applied to this deficit before any payout is created; current deficit -{neg_now} "
            "{cur}, expected to clear around {clear_date} at the current volume. Ledgerline plan invoices: paid, no open items."
        ),
        "fix_summary": "Explain the refund-batch deficit; payouts resume once charges cover it, or top up the balance to resume now.",
        "fix_steps": [
            "Show the refund batch and the resulting deficit from the balance adjustments.",
            "Give the expected clearing date at current volume, or top up the balance by bank transfer to resume payouts immediately.",
            "Spread future large refund batches over several days or fund them in advance.",
        ],
        "documented": False,
    },
]

POST_DRIFT_CAUSE: dict = {
    "id": "webhook_sig_v2_required",
    "team": "api",
    "cluster": "webhook_failures",
    "title": "Endpoint still verifies the retired v1 webhook signature; since 2026-11-16 only v2 signatures are sent.",
    "symptoms": "All deliveries since 2026-11-16 are rejected with HTTP 400 for a signature mismatch; clocks and secret are correct.",
    "signature_tool": "webhook_delivery_logs",
    "signature_template": (
        "Endpoint {endpoint}: {fail_count} of the last {att_count} attempts since 2026-11-16 00:00 UTC failed with HTTP 400; "
        "response body excerpt: 'No signatures found matching the expected signature for payload'. The signature header now "
        "carries only t={ts},v2=... because v1 signatures were retired on 2026-11-16; deliveries before that date carried v1 "
        "and v2 and succeeded. Endpoint clock offset at delivery: {small_offset} s (within tolerance)."
    ),
    "fix_summary": "Upgrade the server SDK to 5.0+ (or update custom code) to verify v2 signatures, then resend failed events.",
    "fix_steps": [
        "Upgrade the Ledgerline server SDK to version 5.0 or later, or change custom verification to HMAC-SHA256 over '{t}.{raw_body}' compared with v2.",
        "Keep the existing signing secret; do not roll it.",
        "Deploy and resend the failed events from Developers > Webhooks > Failed attempts.",
    ],
    "documented": True,
}

# --- Unknown root causes (not in the taxonomy) -------------------------------------------------

UNKNOWN_CAUSES: list[dict] = [
    {
        "id": "unknown_webhook_payload_too_large",
        "team": "api",
        "cluster": "webhook_failures",
        "title": "Endpoint proxy rejects large invoice event payloads with HTTP 413.",
        "symptoms": "Only some webhook events fail; invoice events are affected.",
        "signature_tool": "webhook_delivery_logs",
        "signature_template": (
            "Endpoint {endpoint}: {fail_count} of the last {att_count} attempts since {since} failed with HTTP 413 'Request Entity "
            "Too Large' (response from nginx). All failing events are invoice.finalized and invoice.paid with payloads of "
            "1.1-1.7 MB (invoices with more than 400 line items); all smaller events succeed with HTTP 200. The endpoint appears "
            "to limit request bodies to 1 MB."
        ),
        "fix_summary": "Raise the request body limit on the endpoint proxy above 2 MB and resend the failed invoice events.",
        "fix_steps": ["Raise client_max_body_size (or equivalent) on the endpoint proxy to at least 2 MB.",
                      "Resend the failed invoice events."],
        "documented": False,
    },
    {
        "id": "unknown_webhook_redirect",
        "team": "api",
        "cluster": "webhook_failures",
        "title": "Endpoint URL now answers with a permanent redirect, which webhook delivery does not follow.",
        "symptoms": "All deliveries marked failed after a domain change; the URL opens in a browser.",
        "signature_tool": "webhook_delivery_logs",
        "signature_template": (
            "Endpoint {endpoint}: every attempt since {since} received HTTP 301 Moved Permanently with Location: "
            "https://www.{slug}.example/webhooks/ledgerline. Redirects are not followed, so each attempt is recorded as failed "
            "({fail_count} attempts). Before {since} the same URL answered HTTP 200 directly."
        ),
        "fix_summary": "Register the final redirect target as the endpoint URL and resend failed events.",
        "fix_steps": ["Update the endpoint URL to the final https://www. address.", "Resend the failed events."],
        "documented": False,
    },
    {
        "id": "unknown_key_ip_restriction",
        "team": "api",
        "cluster": "auth_rejected",
        "title": "A team member enabled an IP restriction on the key, rejecting requests from a new host.",
        "symptoms": "403 errors from part of the infrastructure; the key has all needed scopes.",
        "signature_tool": "api_key_scopes",
        "signature_template": (
            "Keys: rk_live_...{key4b} (restricted, active, scopes complete for the failing calls). IP restriction enabled on "
            "{since} by a team member: allowed 192.0.2.0/28 only. Failing requests ({err_count}) originated from 198.18.{o3}.{o4}, "
            "a host outside the allowed list; requests from 192.0.2.0/28 succeed."
        ),
        "fix_summary": "Add the new host's address to the key's IP restriction or route the calls through an allowed host.",
        "fix_steps": ["Add the new host address to the key's IP restriction.", "Retry the failing requests."],
        "documented": False,
    },
    {
        "id": "unknown_connected_account_header",
        "team": "api",
        "cluster": "auth_rejected",
        "title": "Platform requests for connected sellers' objects omit the Ledgerline-Account header.",
        "symptoms": "403 errors on some charge reads and refunds; the key has all scopes.",
        "signature_tool": "recent_api_errors",
        "signature_template": (
            "Last 24h: {err_count} requests failed with HTTP 403 permission_error on GET /v1/charges/{{id}} and POST /v1/refunds. "
            "Message: 'The resource ch_{ch1} belongs to connected account acct_{conn}. Send the Ledgerline-Account header to act "
            "on behalf of that account.' All failing objects belong to {conn_n} connected seller accounts under this platform "
            "account; requests for the platform's own charges succeed."
        ),
        "fix_summary": "Send the Ledgerline-Account header with the connected account ID on requests for sellers' objects.",
        "fix_steps": ["Add the Ledgerline-Account header for connected-account objects.", "Retry the failed requests."],
        "documented": False,
    },
    {
        "id": "unknown_issuer_fx_fee",
        "team": "billing",
        "cluster": "duplicate_charge",
        "title": "Card issuer posted its cross-border fee as a separate statement line.",
        "symptoms": "Customer with a foreign card reports two statement lines for one payment.",
        "signature_tool": "payment_method_status",
        "signature_template": (
            "Customer cus_{cus}, card {card_brand} ****{card4_c} issued in Japan: charge ch_{ch1} for {amount} {cur} captured once "
            "on {date}. No other charges, verifications or authorizations exist for this card. The issuer applies a cross-border "
            "fee, which banks post as a separate statement line not created by Ledgerline."
        ),
        "fix_summary": "Explain that the second line is the issuer's cross-border fee; no refund from the merchant is due.",
        "fix_steps": ["Tell the customer the second line is their issuer's fee.", "Refer fee questions to the card issuer."],
        "documented": False,
    },
    {
        "id": "unknown_duplicate_customer_subs",
        "team": "billing",
        "cluster": "duplicate_charge",
        "title": "Signup flow created two customer records, each with its own active subscription.",
        "symptoms": "Subscriber charged twice for the same plan without a plan change.",
        "signature_tool": "invoice_history",
        "signature_template": (
            "Customers cus_{cus} and cus_{cus2} share the same email address and were created 3 s apart on {since} by the signup "
            "flow. Each has an active subscription to {plan_b} (sub_{sub} and sub_{sub2}); invoices in_{in1} and in_{in2} for "
            "{full_amt} {cur} were both paid on {date}. No plan change or proration items."
        ),
        "fix_summary": "Cancel and refund the duplicate subscription and make signup reuse an existing customer by email.",
        "fix_steps": ["Cancel the duplicate subscription and refund its invoice.", "Deduplicate customers in the signup flow."],
        "documented": False,
    },
    {
        "id": "unknown_payout_bank_holiday",
        "team": "billing",
        "cluster": "payout_missing",
        "title": "Payout is in transit but the destination bank is closed for a public holiday.",
        "symptoms": "Expected payout has not arrived although it was created.",
        "signature_tool": "account_status",
        "signature_template": (
            "Account {acct} ({customer}): status active, plan {plan}. Payout {payout_id} for {payout_amt} {cur} created on {since}, "
            "status in_transit; the destination bank's country observes a public holiday on {date}, expected arrival moved to "
            "{next_bd}. Destination verified. Rolling reserve: none."
        ),
        "fix_summary": "Tell the customer the payout is in transit and arrives on the next banking day.",
        "fix_steps": ["Share the payout ID and the new expected arrival date."],
        "documented": False,
    },
    {
        "id": "unknown_payout_currency_mismatch",
        "team": "billing",
        "cluster": "payout_missing",
        "title": "Bank returned the payout because the destination account does not accept the payout currency.",
        "symptoms": "Payout created but never received; payouts now paused.",
        "signature_tool": "payment_method_status",
        "signature_template": (
            "Payout destination bank account ****{bank4b} at {bank_name}, verified on {bank_change}. Payout {payout_id} for "
            "{payout_amt} {cur} was returned by the bank on {date}: failure_code account_currency_mismatch (the account accepts "
            "{other_cur} only). Funds returned to the balance; payouts paused for this destination."
        ),
        "fix_summary": "Add a destination account in the payout currency or change the payout currency, then resume payouts.",
        "fix_steps": ["Add a bank account that accepts the payout currency.", "Resume payouts and pay out the returned funds."],
        "documented": False,
    },
]

# Phrases that would explain an undocumented cause. Product docs (docs/ and docs_large/) must not contain them.
UNDOCUMENTED_KEYWORDS: dict[str, list[str]] = {
    "webhook_ip_allowlist_stale": ["egress", "allowlist", "allow-list", "allow list", "ip range", "source ip", "firewall",
                                   "203.0.113"],
    "card_authorization_hold": ["authorization hold", "pending authorization", "uncaptured", "void the authorization",
                                "zero-amount verification"],
    "payout_negative_balance": ["negative balance", "balance recovery", "debit balance", "deficit", "top up the balance"],
}

# --- Observation templates ----------------------------------------------------------------------

# Normal output per tool; the generator picks one variant per ticket.
NORMAL_OBS: dict[str, list[str]] = {
    "account_status": [
        "Account {acct} ({customer}): status active, plan {plan}, no restrictions. Balance: {balance} {cur} available, "
        "{pending} {cur} pending. Payouts: daily, T+2; last payout {last_payout_id} of {last_payout} {cur} paid on {prev_day}; "
        "next payout scheduled {next_day}. Rolling reserve: none. Dispute rate (30 days): {dispute_low}%.",
        "Account {acct} ({customer}): status active, plan {plan}. Balance: {balance} {cur} available, {pending} {cur} pending. "
        "Payouts: daily, T+2, last payout {last_payout_id} paid on {prev_day}. Rolling reserve: none. Dispute rate (30 days): "
        "{dispute_low}%. Open item: business address confirmation due {due_date} (no effect on processing or payouts).",
    ],
    "api_key_scopes": [
        "Keys: sk_live_...{key4} (secret, active, created {key_created}, last used {date}); rk_live_...{key4b} (restricted, "
        "active, scopes charges:read, charges:write, refunds:read, refunds:write, customers:read, last used {date}); "
        "sk_test_...{key4c} (active). No expired, revoked or IP-restricted keys used in the last 7 days.",
        "Keys: sk_live_...{key4} (secret, active, created {key_created}); pk_live_...{key4c} (publishable). Key events in the "
        "last 30 days: none. No expired, revoked or IP-restricted keys in use.",
    ],
    "webhook_delivery_logs": [
        "Endpoint {endpoint} (enabled, {n_types} event types). Last 7 days: {att_ok} deliveries, all succeeded with HTTP 200; "
        "median response time {latency} ms. No failing attempts.",
        "Endpoint {endpoint} (enabled, {n_types} event types). Last 7 days: {att_ok} deliveries; {transient} failed once with "
        "HTTP 503 on {prev_day} between 02:10 and 02:14 UTC and succeeded on the first retry. Median response time {latency} ms. "
        "Endpoint status: healthy.",
    ],
    "recent_api_errors": [
        "Last 7 days: {req_total} requests, {err_small} errors. Breakdown: {e400} x 400 invalid_request_error "
        "(parameter_missing: currency) on POST /v1/charges; {e402} x 402 card_error (card_declined); {e404} x 404 "
        "resource_missing on GET /v1/customers/{{id}}. No 401, 403, 409 or 5xx responses.",
        "Last 7 days: {req_total} requests, {err_small} errors, all 402 card_error declines (insufficient_funds, "
        "do_not_honor) at a normal rate. No authentication, permission, idempotency or server errors.",
    ],
    "invoice_history": [
        "Ledgerline plan invoices: {inv_prev2} and {inv_prev1} ({plan} plan) paid on time. Invoices issued by the account in "
        "the last 30 days: {inv_count} finalized, {inv_paid} paid, {inv_open} open; no proration line items; no balance "
        "adjustments.",
        "Ledgerline plan invoices: {inv_prev1} ({plan} plan) paid. Invoices issued by the account in the last 30 days: "
        "{inv_count} finalized, {inv_paid} paid; 1 draft voided by a team member on {prev_day} before finalization. No "
        "balance adjustments.",
    ],
    "payment_method_status": [
        "Billing card {card_brand} ****{card4}, expires {card_exp}, valid. Payout destination: bank account ****{bank4} at "
        "{bank_name} ({cur}), verified on {bank_verified}. No returned payouts. Customer cards on recent charges: no open "
        "verifications.",
        "Billing card {card_brand} ****{card4}, valid; next Ledgerline plan charge on {due_date}. Payout destination ****{bank4} "
        "({bank_name}) verified. Last 7 days: {e402} customer card declines at a normal rate, no open verifications.",
    ],
    "rate_limit_usage": [
        "Last 24h: peak {peak} req/s at {peak_time} UTC ({peak_pct}% of the 100 req/s live limit), average {avg} req/s. "
        "429 responses: 0. Busiest endpoint: {busy_ep}.",
        "Last 24h: peak {peak} req/s ({peak_pct}% of the 100 req/s live limit). 429 responses: {n429} on "
        "GET /v1/charges/search between {peak_time} and {peak_time_end} UTC during a reporting job, all retried successfully. "
        "Concurrency peak 14 of 50.",
    ],
    "region_settings": [
        "Data residency region: {region_name} ({region_code}). API host: {api_host}; API requests in the last 24h reached "
        "this host. Webhook deliveries are sent from 198.51.100.0/24 and 203.0.113.64/26; no network-level connection "
        "failures recorded for the account's endpoints. Region moves: none scheduled.",
    ],
}

# Ambiguous output shared by every cause of a cluster (overridden by the signature tool).
CLUSTER_OBS: dict[str, dict[str, str]] = {
    "auth_rejected": {
        "recent_api_errors": (
            "Last 24h: {err_count} of {req_count} requests failed with HTTP {auth_status} {auth_type}, first at {since} "
            "{roll_time} UTC, on {auth_paths}. Response message: 'The request could not be authorized.' Other errors at "
            "background level ({e400} x 400 invalid_request_error)."
        ),
    },
}

# Extra per-cause outputs that keep the other tools consistent without revealing the cause.
SUPPORT_OBS: dict[str, dict[str, str]] = {
    "webhook_ip_allowlist_stale": {
        "webhook_delivery_logs": (
            "Endpoint {endpoint}: {fail_count} of the last {att_count} attempts since {since} failed with 'connection timed out "
            "after 10 s' (no TCP handshake completed, no HTTP status). Attempts before {since} succeeded with HTTP 200, median "
            "{latency} ms. Retry queue: {queued} events."
        ),
    },
    "payout_bank_verification": {
        "account_status": (
            "Account {acct} ({customer}): status active, plan {plan}. Balance: {held_amt} {cur} available, {pending} {cur} "
            "pending. Payouts: on hold, no payout sent since {since}; schedule daily, T+2. Rolling reserve: none. Dispute rate "
            "(30 days): {dispute_low}%."
        ),
    },
    "payout_negative_balance": {
        "account_status": (
            "Account {acct} ({customer}): status active, plan {plan}. Balance: 0.00 {cur} available, {pending} {cur} pending. "
            "Payouts: daily, T+2; no payout created since {since} (nothing available to pay out). Payout destination verified. "
            "Rolling reserve: none. Dispute rate (30 days): {dispute_low}%."
        ),
    },
    "unknown_payout_currency_mismatch": {
        "account_status": (
            "Account {acct} ({customer}): status active, plan {plan}. Payouts: paused since {date} after a failed payout; "
            "balance {held_amt} {cur} available. Rolling reserve: none."
        ),
    },
}

# Per-cause context overrides (templates formatted against the base context).
CTX_OVERRIDES: dict[str, dict[str, str]] = {
    "api_key_missing_scope": {"auth_status": "403", "auth_type": "permission_error", "auth_paths": "{scope_path} only"},
    "api_key_roll_expired": {"auth_status": "401", "auth_type": "authentication_error", "auth_paths": "all endpoints"},
    "api_region_host_mismatch": {"auth_status": "401", "auth_type": "authentication_error", "auth_paths": "all endpoints",
                                 "err_count": "{req_count}"},
    "unknown_key_ip_restriction": {"auth_status": "403", "auth_type": "permission_error", "auth_paths": "all endpoints"},
}
