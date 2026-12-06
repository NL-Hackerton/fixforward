"""Static filler documentation for the fictional Ledgerline payments API."""

# ---------------------------------------------------------------------------
# SDK guides (6 SDKs x 4 topics)
# ---------------------------------------------------------------------------

_SDKS = [
    {
        "slug": "python",
        "name": "Python",
        "pkg": "ledgerline",
        "lang": "python",
        "req": "Python 3.8 or later",
        "install": "pip install ledgerline",
        "install_note": "Pin the dependency in your requirements file or lock file, for example `ledgerline>=5.0,<6.0`.",
        "config": (
            "import os\n"
            "import ledgerline\n\n"
            "client = ledgerline.Client(\n"
            "    api_key=os.environ[\"LEDGERLINE_API_KEY\"],\n"
            "    api_version=\"2026-06-01\",\n"
            "    max_retries=2,\n"
            "    timeout=30,\n"
            ")"
        ),
        "charge": (
            "charge = client.charges.create(\n"
            "    amount=1999,\n"
            "    currency=\"usd\",\n"
            "    customer=\"cus_8f2a91\",\n"
            "    payment_method=\"pm_test_visa\",\n"
            "    idempotency_key=\"order-8841-attempt-1\",\n"
            ")\n"
            "print(charge.id, charge.status)"
        ),
        "refund": (
            "refund = client.refunds.create(\n"
            "    charge=charge.id,\n"
            "    amount=500,\n"
            "    idempotency_key=\"order-8841-refund-1\",\n"
            ")"
        ),
        "errors": (
            "try:\n"
            "    client.charges.create(amount=1999, currency=\"usd\", customer=\"cus_8f2a91\")\n"
            "except ledgerline.RateLimitError as exc:\n"
            "    time.sleep(exc.retry_after)\n"
            "except ledgerline.APIError as exc:\n"
            "    log.error(\"charge failed: %s (request %s)\", exc.message, exc.request_id)"
        ),
        "list": (
            "page = client.charges.list(limit=50, customer=\"cus_8f2a91\")\n"
            "for charge in page.data:\n"
            "    print(charge.id, charge.amount)\n"
            "if page.has_more:\n"
            "    next_page = client.charges.list(limit=50, starting_after=page.data[-1].id)"
        ),
        "auto": (
            "for charge in client.charges.list(limit=100).auto_paging_iter():\n"
            "    process(charge)"
        ),
        "test": (
            "import ledgerline\n\n"
            "def test_charge_succeeds():\n"
            "    client = ledgerline.Client(api_key=\"sk_test_example\")\n"
            "    charge = client.charges.create(\n"
            "        amount=2500, currency=\"usd\", payment_method=\"pm_test_visa\"\n"
            "    )\n"
            "    assert charge.status == \"succeeded\""
        ),
        "runner": "pytest",
    },
    {
        "slug": "nodejs",
        "name": "Node.js",
        "pkg": "@ledgerline/node",
        "lang": "javascript",
        "req": "Node.js 18 or later",
        "install": "npm install @ledgerline/node",
        "install_note": "Yarn and pnpm work the same way. The package ships its own TypeScript type definitions, so no separate types package is needed.",
        "config": (
            "import Ledgerline from '@ledgerline/node';\n\n"
            "const ledgerline = new Ledgerline(process.env.LEDGERLINE_API_KEY, {\n"
            "  apiVersion: '2026-06-01',\n"
            "  maxRetries: 2,\n"
            "  timeout: 30000,\n"
            "});"
        ),
        "charge": (
            "const charge = await ledgerline.charges.create(\n"
            "  {\n"
            "    amount: 1999,\n"
            "    currency: 'usd',\n"
            "    customer: 'cus_8f2a91',\n"
            "    payment_method: 'pm_test_visa',\n"
            "  },\n"
            "  { idempotencyKey: 'order-8841-attempt-1' }\n"
            ");\n"
            "console.log(charge.id, charge.status);"
        ),
        "refund": (
            "const refund = await ledgerline.refunds.create(\n"
            "  { charge: charge.id, amount: 500 },\n"
            "  { idempotencyKey: 'order-8841-refund-1' }\n"
            ");"
        ),
        "errors": (
            "try {\n"
            "  await ledgerline.charges.create({ amount: 1999, currency: 'usd' });\n"
            "} catch (err) {\n"
            "  if (err instanceof Ledgerline.errors.RateLimitError) {\n"
            "    await sleep(err.retryAfter * 1000);\n"
            "  } else {\n"
            "    console.error(err.message, err.requestId);\n"
            "  }\n"
            "}"
        ),
        "list": (
            "const page = await ledgerline.charges.list({ limit: 50, customer: 'cus_8f2a91' });\n"
            "for (const charge of page.data) {\n"
            "  console.log(charge.id, charge.amount);\n"
            "}\n"
            "if (page.has_more) {\n"
            "  const next = await ledgerline.charges.list({\n"
            "    limit: 50,\n"
            "    starting_after: page.data[page.data.length - 1].id,\n"
            "  });\n"
            "}"
        ),
        "auto": (
            "for await (const charge of ledgerline.charges.list({ limit: 100 })) {\n"
            "  await process(charge);\n"
            "}"
        ),
        "test": (
            "import Ledgerline from '@ledgerline/node';\n\n"
            "test('charge succeeds in test mode', async () => {\n"
            "  const ledgerline = new Ledgerline('sk_test_example');\n"
            "  const charge = await ledgerline.charges.create({\n"
            "    amount: 2500,\n"
            "    currency: 'usd',\n"
            "    payment_method: 'pm_test_visa',\n"
            "  });\n"
            "  expect(charge.status).toBe('succeeded');\n"
            "});"
        ),
        "runner": "Jest",
    },
    {
        "slug": "ruby",
        "name": "Ruby",
        "pkg": "ledgerline",
        "lang": "ruby",
        "req": "Ruby 3.0 or later",
        "install": "gem install ledgerline",
        "install_note": "With Bundler, add `gem 'ledgerline', '~> 5.0'` to your Gemfile and run `bundle install`.",
        "config": (
            "require 'ledgerline'\n\n"
            "Ledgerline.api_key = ENV.fetch('LEDGERLINE_API_KEY')\n"
            "Ledgerline.api_version = '2026-06-01'\n"
            "Ledgerline.max_retries = 2\n"
            "Ledgerline.open_timeout = 30"
        ),
        "charge": (
            "charge = Ledgerline::Charge.create(\n"
            "  {\n"
            "    amount: 1999,\n"
            "    currency: 'usd',\n"
            "    customer: 'cus_8f2a91',\n"
            "    payment_method: 'pm_test_visa'\n"
            "  },\n"
            "  { idempotency_key: 'order-8841-attempt-1' }\n"
            ")\n"
            "puts charge.id, charge.status"
        ),
        "refund": (
            "refund = Ledgerline::Refund.create(\n"
            "  { charge: charge.id, amount: 500 },\n"
            "  { idempotency_key: 'order-8841-refund-1' }\n"
            ")"
        ),
        "errors": (
            "begin\n"
            "  Ledgerline::Charge.create(amount: 1999, currency: 'usd')\n"
            "rescue Ledgerline::RateLimitError => e\n"
            "  sleep(e.retry_after)\n"
            "rescue Ledgerline::APIError => e\n"
            "  logger.error(\"#{e.message} (request #{e.request_id})\")\n"
            "end"
        ),
        "list": (
            "page = Ledgerline::Charge.list(limit: 50, customer: 'cus_8f2a91')\n"
            "page.data.each { |charge| puts charge.id, charge.amount }\n"
            "if page.has_more\n"
            "  next_page = Ledgerline::Charge.list(limit: 50, starting_after: page.data.last.id)\n"
            "end"
        ),
        "auto": (
            "Ledgerline::Charge.list(limit: 100).auto_paging_each do |charge|\n"
            "  process(charge)\n"
            "end"
        ),
        "test": (
            "RSpec.describe 'charges in test mode' do\n"
            "  before { Ledgerline.api_key = 'sk_test_example' }\n\n"
            "  it 'succeeds with a test payment method' do\n"
            "    charge = Ledgerline::Charge.create(\n"
            "      amount: 2500, currency: 'usd', payment_method: 'pm_test_visa'\n"
            "    )\n"
            "    expect(charge.status).to eq('succeeded')\n"
            "  end\n"
            "end"
        ),
        "runner": "RSpec",
    },
    {
        "slug": "go",
        "name": "Go",
        "pkg": "github.com/ledgerline/ledgerline-go",
        "lang": "go",
        "req": "Go 1.21 or later",
        "install": "go get github.com/ledgerline/ledgerline-go/v5",
        "install_note": "The module path includes the major version suffix `/v5`, as is standard for Go modules.",
        "config": (
            "import (\n"
            "    \"os\"\n\n"
            "    ledgerline \"github.com/ledgerline/ledgerline-go/v5\"\n"
            ")\n\n"
            "client := ledgerline.NewClient(os.Getenv(\"LEDGERLINE_API_KEY\"), &ledgerline.Config{\n"
            "    APIVersion: \"2026-06-01\",\n"
            "    MaxRetries: 2,\n"
            "    Timeout:    30 * time.Second,\n"
            "})"
        ),
        "charge": (
            "params := &ledgerline.ChargeParams{\n"
            "    Amount:        ledgerline.Int64(1999),\n"
            "    Currency:      ledgerline.String(\"usd\"),\n"
            "    Customer:      ledgerline.String(\"cus_8f2a91\"),\n"
            "    PaymentMethod: ledgerline.String(\"pm_test_visa\"),\n"
            "}\n"
            "params.SetIdempotencyKey(\"order-8841-attempt-1\")\n"
            "charge, err := client.Charges.New(ctx, params)\n"
            "if err != nil {\n"
            "    return err\n"
            "}\n"
            "fmt.Println(charge.ID, charge.Status)"
        ),
        "refund": (
            "refund, err := client.Refunds.New(ctx, &ledgerline.RefundParams{\n"
            "    Charge: ledgerline.String(charge.ID),\n"
            "    Amount: ledgerline.Int64(500),\n"
            "})"
        ),
        "errors": (
            "var rlErr *ledgerline.RateLimitError\n"
            "if errors.As(err, &rlErr) {\n"
            "    time.Sleep(rlErr.RetryAfter)\n"
            "} else if err != nil {\n"
            "    log.Printf(\"charge failed: %v\", err)\n"
            "}"
        ),
        "list": (
            "list, err := client.Charges.List(ctx, &ledgerline.ChargeListParams{\n"
            "    Limit:    ledgerline.Int64(50),\n"
            "    Customer: ledgerline.String(\"cus_8f2a91\"),\n"
            "})\n"
            "for _, c := range list.Data {\n"
            "    fmt.Println(c.ID, c.Amount)\n"
            "}\n"
            "if list.HasMore {\n"
            "    last := list.Data[len(list.Data)-1].ID\n"
            "    // pass last as StartingAfter on the next request\n"
            "    _ = last\n"
            "}"
        ),
        "auto": (
            "iter := client.Charges.Iter(ctx, &ledgerline.ChargeListParams{\n"
            "    Limit: ledgerline.Int64(100),\n"
            "})\n"
            "for iter.Next() {\n"
            "    process(iter.Charge())\n"
            "}\n"
            "if err := iter.Err(); err != nil {\n"
            "    return err\n"
            "}"
        ),
        "test": (
            "func TestChargeSucceeds(t *testing.T) {\n"
            "    client := ledgerline.NewClient(\"sk_test_example\", nil)\n"
            "    charge, err := client.Charges.New(context.Background(), &ledgerline.ChargeParams{\n"
            "        Amount:        ledgerline.Int64(2500),\n"
            "        Currency:      ledgerline.String(\"usd\"),\n"
            "        PaymentMethod: ledgerline.String(\"pm_test_visa\"),\n"
            "    })\n"
            "    if err != nil || charge.Status != \"succeeded\" {\n"
            "        t.Fatalf(\"unexpected result: %v %v\", charge, err)\n"
            "    }\n"
            "}"
        ),
        "runner": "the standard `testing` package",
    },
    {
        "slug": "java",
        "name": "Java",
        "pkg": "com.ledgerline:ledgerline-java",
        "lang": "java",
        "req": "Java 11 or later",
        "install": (
            "<dependency>\n"
            "  <groupId>com.ledgerline</groupId>\n"
            "  <artifactId>ledgerline-java</artifactId>\n"
            "  <version>5.0.0</version>\n"
            "</dependency>"
        ),
        "install_note": "For Gradle, use `implementation 'com.ledgerline:ledgerline-java:5.0.0'`. Check the release notes for the latest 5.x version.",
        "config": (
            "LedgerlineClient client = LedgerlineClient.builder()\n"
            "    .setApiKey(System.getenv(\"LEDGERLINE_API_KEY\"))\n"
            "    .setApiVersion(\"2026-06-01\")\n"
            "    .setMaxRetries(2)\n"
            "    .setTimeout(Duration.ofSeconds(30))\n"
            "    .build();"
        ),
        "charge": (
            "ChargeCreateParams params = ChargeCreateParams.builder()\n"
            "    .setAmount(1999L)\n"
            "    .setCurrency(\"usd\")\n"
            "    .setCustomer(\"cus_8f2a91\")\n"
            "    .setPaymentMethod(\"pm_test_visa\")\n"
            "    .build();\n"
            "RequestOptions options = RequestOptions.builder()\n"
            "    .setIdempotencyKey(\"order-8841-attempt-1\")\n"
            "    .build();\n"
            "Charge charge = client.charges().create(params, options);"
        ),
        "refund": (
            "RefundCreateParams refundParams = RefundCreateParams.builder()\n"
            "    .setCharge(charge.getId())\n"
            "    .setAmount(500L)\n"
            "    .build();\n"
            "Refund refund = client.refunds().create(refundParams);"
        ),
        "errors": (
            "try {\n"
            "    client.charges().create(params);\n"
            "} catch (RateLimitException e) {\n"
            "    Thread.sleep(e.getRetryAfter().toMillis());\n"
            "} catch (LedgerlineException e) {\n"
            "    logger.error(\"{} (request {})\", e.getMessage(), e.getRequestId());\n"
            "}"
        ),
        "list": (
            "ChargeListParams params = ChargeListParams.builder()\n"
            "    .setLimit(50L)\n"
            "    .setCustomer(\"cus_8f2a91\")\n"
            "    .build();\n"
            "LedgerlineCollection<Charge> page = client.charges().list(params);\n"
            "for (Charge charge : page.getData()) {\n"
            "    System.out.println(charge.getId());\n"
            "}\n"
            "boolean more = page.getHasMore();"
        ),
        "auto": (
            "for (Charge charge : client.charges().list(params).autoPagingIterable()) {\n"
            "    process(charge);\n"
            "}"
        ),
        "test": (
            "@Test\n"
            "void chargeSucceedsInTestMode() throws LedgerlineException {\n"
            "    LedgerlineClient client = LedgerlineClient.builder()\n"
            "        .setApiKey(\"sk_test_example\").build();\n"
            "    Charge charge = client.charges().create(ChargeCreateParams.builder()\n"
            "        .setAmount(2500L).setCurrency(\"usd\")\n"
            "        .setPaymentMethod(\"pm_test_visa\").build());\n"
            "    assertEquals(\"succeeded\", charge.getStatus());\n"
            "}"
        ),
        "runner": "JUnit",
    },
    {
        "slug": "php",
        "name": "PHP",
        "pkg": "ledgerline/ledgerline-php",
        "lang": "php",
        "req": "PHP 8.1 or later",
        "install": "composer require ledgerline/ledgerline-php",
        "install_note": "Composer adds the package to `composer.json` and loads it through the standard autoloader.",
        "config": (
            "require_once 'vendor/autoload.php';\n\n"
            "$client = new \\Ledgerline\\LedgerlineClient([\n"
            "    'api_key' => getenv('LEDGERLINE_API_KEY'),\n"
            "    'api_version' => '2026-06-01',\n"
            "    'max_retries' => 2,\n"
            "    'timeout' => 30,\n"
            "]);"
        ),
        "charge": (
            "$charge = $client->charges->create([\n"
            "    'amount' => 1999,\n"
            "    'currency' => 'usd',\n"
            "    'customer' => 'cus_8f2a91',\n"
            "    'payment_method' => 'pm_test_visa',\n"
            "], ['idempotency_key' => 'order-8841-attempt-1']);\n"
            "echo $charge->id . ' ' . $charge->status;"
        ),
        "refund": (
            "$refund = $client->refunds->create([\n"
            "    'charge' => $charge->id,\n"
            "    'amount' => 500,\n"
            "], ['idempotency_key' => 'order-8841-refund-1']);"
        ),
        "errors": (
            "try {\n"
            "    $client->charges->create(['amount' => 1999, 'currency' => 'usd']);\n"
            "} catch (\\Ledgerline\\Exception\\RateLimitException $e) {\n"
            "    sleep($e->getRetryAfter());\n"
            "} catch (\\Ledgerline\\Exception\\ApiException $e) {\n"
            "    error_log($e->getMessage() . ' request ' . $e->getRequestId());\n"
            "}"
        ),
        "list": (
            "$page = $client->charges->all(['limit' => 50, 'customer' => 'cus_8f2a91']);\n"
            "foreach ($page->data as $charge) {\n"
            "    echo $charge->id . \"\\n\";\n"
            "}\n"
            "if ($page->has_more) {\n"
            "    $last = end($page->data);\n"
            "    $next = $client->charges->all(['limit' => 50, 'starting_after' => $last->id]);\n"
            "}"
        ),
        "auto": (
            "foreach ($client->charges->all(['limit' => 100])->autoPagingIterator() as $charge) {\n"
            "    process($charge);\n"
            "}"
        ),
        "test": (
            "public function testChargeSucceedsInTestMode(): void\n"
            "{\n"
            "    $client = new \\Ledgerline\\LedgerlineClient(['api_key' => 'sk_test_example']);\n"
            "    $charge = $client->charges->create([\n"
            "        'amount' => 2500,\n"
            "        'currency' => 'usd',\n"
            "        'payment_method' => 'pm_test_visa',\n"
            "    ]);\n"
            "    $this->assertSame('succeeded', $charge->status);\n"
            "}"
        ),
        "runner": "PHPUnit",
    },
]


def _fence(lang: str, code: str) -> str:
    return "```" + lang + "\n" + code + "\n```"


def _sdk_install(s: dict) -> tuple[str, str]:
    n = s["name"]
    body = f"""# {n} SDK: Installation and Configuration

The official {n} library wraps the Ledgerline REST API so that you can create charges, issue refunds, manage customers and verify webhook signatures without writing HTTP code yourself. This guide explains how to install the package, supply credentials and tune the client for production use. The current major version of the library is 5.

## Requirements

The library supports {s["req"]}. It talks to `https://api.ledgerline.example` over HTTPS and sends the `Authorization: Bearer <key>` header on every request. Webhook signature verification using the `v2` scheme is available in every release from 5.0 onward, so make sure you do not install an older major version.

## Installation

Install the package from its standard registry:

{_fence("bash" if s["slug"] != "java" else "xml", s["install"])}

{s["install_note"]}

## Configuring the client

Create one client when your application starts and reuse it for every request. The client holds connection pools and retry settings, so building a new one for each request wastes resources.

{_fence(s["lang"], s["config"])}

Load the key from an environment variable or a secret manager instead of committing it to source control. Use a `sk_test_...` secret key while you develop and a `sk_live_...` key in production. Restricted keys such as `rk_live_...` work as well and are limited to the scopes you granted, for example `charges:read` or `refunds:write`.

## Configuration options

- **API version.** The library pins a default version, but you should set `2026-06-01` explicitly so that upgrading the library never changes API behavior silently. The value is sent in the `Ledgerline-Version` header.
- **Retries.** Network failures and `429` responses are retried with exponential backoff. The client honors the `Retry-After` header when the API sends one.
- **Timeout.** Set a timeout that matches your own latency budget. Thirty seconds is a reasonable upper bound.
- **Base URL.** To keep data in the European Union, point the client at `https://eu.api.ledgerline.example`.

## Verifying the setup

Make a read request, such as listing a single charge, and confirm that you receive a response with an object whose identifier begins with `ch_`. If the request fails, check the key prefix and the API version header first. For deeper diagnosis see the troubleshooting guide in `troubleshooting.md`.
"""
    return f"{s['slug']}-installation-and-configuration.md", body


def _sdk_charges(s: dict) -> tuple[str, str]:
    n = s["name"]
    body = f"""# {n} SDK: Creating Charges and Refunds

This guide shows how to create a charge and issue a refund with the {n} library. It assumes you have already installed the package and configured a client as described in the installation guide. Object identifiers follow the usual Ledgerline prefixes: charges begin with `ch_`, refunds with `re_` and customers with `cus_`.

## Creating a charge

A charge requires an amount in the currency's minor unit, a three-letter currency code and a payment method. An `amount` of `1999` with the currency `usd` represents 19.99 US dollars. Currencies without a minor unit, such as the Korean won, use the whole-number value directly, so `amount: 1999` in `krw` is 1,999 won.

{_fence(s["lang"], s["charge"])}

Always pass an idempotency key when you create a charge. The key is sent in the `Idempotency-Key` header, and the API stores it for 24 hours. If your process crashes or the network drops after the request was sent, retrying with the same key returns the original result instead of creating a second charge. Derive the key from something stable in your own system, such as an order identifier and an attempt counter, rather than from a random value generated on every call.

## Issuing a refund

A refund references the original charge. Leave out the amount to refund the full remaining balance of the charge, or pass an amount in minor units for a partial refund. Several partial refunds are allowed as long as their total does not exceed the charge amount.

{_fence(s["lang"], s["refund"])}

Refunds require the `refunds:write` scope when you use a restricted key. The refund object is returned immediately with a status that moves from `pending` to `succeeded` once the card network accepts it.

## Handling errors

Wrap calls so that you can distinguish transient problems from permanent ones. Rate limit errors should be retried after the delay given in `Retry-After`. Card declines and validation errors will not succeed if you repeat them unchanged, so surface them to the customer or to your support tooling.

{_fence(s["lang"], s["errors"])}

Log the request identifier that every error carries. Support can use it to find the exact request on the Ledgerline side.

## Next steps

Do not rely on the synchronous response alone to fulfill an order. Subscribe to webhook events such as `charge.succeeded` and `refund.updated` so that your system learns about later status changes. If something looks wrong, read `troubleshooting.md` before contacting support.
"""
    return f"{s['slug']}-creating-charges-and-refunds.md", body


def _sdk_pagination(s: dict) -> tuple[str, str]:
    n = s["name"]
    body = f"""# {n} SDK: Pagination and Listing Objects

Every list endpoint in the Ledgerline API returns a bounded page of results. The {n} library exposes these pages directly and also offers a helper that walks through all pages for you. This guide explains how cursor-based pagination works and how to use each style from {n}.

## How list responses are shaped

A list request returns an object with three fields: `object`, which is always `list`, a `data` array holding the results, and a boolean `has_more` that tells you whether additional results exist. Results are ordered by creation time with the newest first. You can list charges, refunds, payouts, customers, subscriptions, invoices and events in the same way.

## Page size and cursors

The `limit` parameter controls the page size. It accepts values from 1 to 100 and defaults to 10. To move forward, pass `starting_after` with the identifier of the last object you received. To move backward, pass `ending_before` with the identifier of the first object. Cursors are object identifiers, never page numbers, so inserting new objects while you paginate does not cause you to skip or repeat items.

## Fetching a single page

{_fence(s["lang"], s["list"])}

Filters such as `customer`, `status` and the `created` range can be combined with pagination. When you add a filter, keep it identical across every page of one traversal.

## Automatic pagination

If you want every matching object, use the auto-pagination helper. It requests pages lazily, so memory use stays flat even for very large result sets.

{_fence(s["lang"], s["auto"])}

Auto-pagination issues one HTTP request per page. A traversal of a large account can therefore consume a meaningful share of your rate limit, which is 100 requests per second in live mode and 25 in test mode. Use the maximum page size of 100 to keep the number of requests low, and stop iterating as soon as you have what you need.

## Practical advice

- Prefer filters over client-side filtering. Narrowing by `customer` or `created` is faster and cheaper than downloading everything.
- For recurring exports, store the identifier of the newest object you processed and resume from there on the next run.
- For large data sets that you analyze offline, the CSV exports in the dashboard are often a better fit than the API.
- If a request returns a `429` response, wait for the number of seconds in `Retry-After` before continuing. The library does this automatically when retries are enabled.
"""
    return f"{s['slug']}-pagination-and-listing-objects.md", body


def _sdk_testing(s: dict) -> tuple[str, str]:
    n = s["name"]
    body = f"""# {n} SDK: Testing with Test Mode

Test mode lets you exercise your {n} integration against the real Ledgerline API without moving money. This guide describes how test mode behaves and shows a minimal automated test written for {s["runner"]}.

## What test mode is

Every account has a live environment and a test environment. The two are completely separate: they have their own keys, customers, charges, subscriptions and webhook endpoints. Objects created with a test key never appear in live mode, and no real card networks or banks are involved. You select the environment simply by choosing which secret key you configure. Keys that start with `sk_test_` use test mode, while keys that start with `sk_live_` use live mode. The dashboard also has a toggle that switches the view between the two.

## Test payment methods

In test mode you pay with special payment method tokens and card numbers. The token `pm_test_visa` always succeeds. Other tokens simulate declines, insufficient funds and expired cards so that you can check how your application reacts. You can also enter the card number 4242 4242 4242 4242 with any future expiry date and any three-digit security code in a hosted form. A full list of test values is available in the dashboard developer section.

## Writing an automated test

{_fence(s["lang"], s["test"])}

Keep the test key out of the repository. Read it from your continuous integration secret store and fail the build clearly when it is missing.

## Limits and behavior to expect

- Test mode is rate limited to 25 requests per second, lower than the 100 requests per second allowed in live mode. Run large test suites with some concurrency control, and let the library retry `429` responses.
- Idempotency keys behave exactly as in live mode and are remembered for 24 hours, so reuse of a fixed key across test runs returns the earlier result. Generate a fresh key per test run.
- Payouts in test mode are simulated and no funds are transferred.
- Webhook events are delivered to test endpoints and are signed with the test signing secret, which starts with `whsec_`.

## Keeping tests clean

Create the customers and charges a test needs inside the test itself, and avoid depending on data left by earlier runs. If your sandbox becomes cluttered, you can reset it from the dashboard as described in the sandbox reset guide. Before going live, switch the key, confirm the API host, and run a small real transaction that you refund afterwards.
"""
    return f"{s['slug']}-testing-with-test-mode.md", body


def _build_sdk_docs() -> list[tuple[str, str]]:
    docs: list[tuple[str, str]] = []
    for s in _SDKS:
        docs.append(_sdk_install(s))
        docs.append(_sdk_charges(s))
        docs.append(_sdk_pagination(s))
        docs.append(_sdk_testing(s))
    return docs


# ---------------------------------------------------------------------------
# Glossaries
# ---------------------------------------------------------------------------


def _glossary(filename: str, title: str, intro: str, terms: list[tuple[str, str]]) -> tuple[str, str]:
    lines = [f"# {title}", "", intro, ""]
    for term, definition in terms:
        lines.append(f"## {term}")
        lines.append("")
        lines.append(definition)
        lines.append("")
    return filename, "\n".join(lines)


_GLOSSARIES = [
    _glossary(
        "glossary-payments-terms.md",
        "Glossary: Payments Terms",
        "This glossary defines the payment vocabulary used throughout the Ledgerline documentation. Terms are listed in the order in which they typically appear in a card payment.",
        [
            ("Acquirer", "The bank or financial institution that processes card payments on behalf of a merchant and settles the funds. Ledgerline works with acquirers so that you do not need a separate merchant bank relationship for each region."),
            ("Issuer", "The bank that issued the customer's card. The issuer decides whether to approve a payment and is the party that handles most customer questions about a card statement."),
            ("Card network", "The company that operates the rules and infrastructure connecting issuers and acquirers, such as Visa or Mastercard. Network rules determine fees, refund time limits and dispute procedures."),
            ("Charge", "A single attempt to collect a payment from a customer. Charge objects have identifiers beginning with `ch_` and carry an amount, a currency and a status."),
            ("Minor unit", "The smallest denomination of a currency. API amounts are always expressed in minor units, so `1999` in US dollars is 19.99. Currencies such as the Korean won have no minor unit and use whole numbers."),
            ("Payment method", "The instrument a customer pays with, for example a card or a bank account. Payment methods can be saved to a customer and reused for later charges."),
            ("Decline", "A refusal by the issuer or by a risk check to complete a payment. Declines include a code that indicates the broad reason, such as insufficient funds or an expired card."),
            ("Refund", "A return of money from a merchant to a customer for a previous charge. Refund identifiers begin with `re_`, and a charge can be refunded in full or in several partial amounts."),
            ("Settlement", "The movement of collected funds from the card networks to Ledgerline and then to the merchant. Settlement timing differs from the time of the charge itself."),
            ("Interchange", "A fee paid by the acquirer to the issuer on each card transaction. Interchange varies by card type and region and forms part of the overall processing cost."),
            ("Statement descriptor", "The text that appears on a customer's card statement. A clear descriptor reduces confusion and lowers the number of unrecognized-payment disputes."),
            ("Currency code", "A three-letter ISO 4217 code such as `usd`, `eur` or `krw` that identifies the currency of an amount. Codes are lowercase in API requests."),
        ],
    ),
    _glossary(
        "glossary-payouts-terms.md",
        "Glossary: Payouts Terms",
        "This glossary explains the terms associated with moving money from your Ledgerline account to your bank. For the full reference on schedules and behavior, see the payouts documentation.",
        [
            ("Payout", "A transfer of available funds from Ledgerline to your bank account. Payout identifiers begin with `po_`. Payouts follow a daily schedule by default."),
            ("Available funds", "Money from completed charges that has passed the settlement period and can be included in a payout. Funds become available two business days after the charge (T+2)."),
            ("Pending funds", "Money from recent charges that has been collected but is not yet available for payout. Pending funds move to available funds automatically once the settlement period ends."),
            ("Business day", "A weekday that is not a bank holiday in the relevant banking region. Payout timing is counted in business days, so a charge on a Friday may become available on the following Tuesday."),
            ("Payout schedule", "The rule that determines how often payouts are created. The default is daily, and accounts may choose a weekly or monthly schedule from the dashboard."),
            ("Destination account", "The bank account that receives payouts. A destination account must be verified before payouts to it can be sent."),
            ("Bank account verification", "The process of confirming that you control a destination account, typically by matching small test deposits or by confirming ownership documents. Unverified accounts cannot receive payouts."),
            ("Rolling reserve", "A percentage of incoming funds held back for a fixed period. A reserve may be applied to an account after an elevated dispute rate and is released automatically when the period ends."),
            ("Payout descriptor", "The reference text that appears on your bank statement for a payout, which helps your finance team match deposits to the payout report."),
            ("Reconciliation", "The process of matching payouts with the underlying charges, refunds and fees. The payout reconciliation report lists every transaction included in each payout."),
            ("Arrival date", "The date on which a payout is expected to reach your bank. The date depends on the bank's processing time and can be later than the payout creation date."),
        ],
    ),
    _glossary(
        "glossary-billing-and-subscriptions-terms.md",
        "Glossary: Billing and Subscriptions Terms",
        "The terms below describe the objects and concepts used when you bill customers repeatedly. They apply to subscriptions, invoices and the customer portal.",
        [
            ("Customer", "A record that represents a person or business you bill. Customer identifiers begin with `cus_`, and a customer holds saved payment methods, an email address and billing details."),
            ("Subscription", "An agreement to bill a customer on a recurring schedule. Subscription identifiers begin with `sub_` and reference one or more prices."),
            ("Price", "The amount, currency and billing interval that define how much a customer pays. A product can have several prices, for example monthly and yearly."),
            ("Invoice", "A document that lists the amounts a customer owes for a billing period. Invoice identifiers begin with `in_`."),
            ("Billing cycle", "The repeating period between invoices, such as one month. The cycle anchor is the day on which each new period begins."),
            ("Proration", "The adjustment applied when a subscription changes in the middle of a cycle. The customer is credited for unused time on the old price and charged for the remaining time on the new one."),
            ("Trial period", "A span at the start of a subscription during which no payment is collected. When the trial ends, the first invoice is generated automatically."),
            ("Dunning", "The process of retrying failed subscription payments and notifying the customer. Retry timing and email templates are configurable in the dashboard."),
            ("Credit note", "A document that reduces the amount owed on an invoice after it has been finalized, for example because of a service issue."),
            ("Usage-based billing", "A pricing model in which the invoice amount depends on reported consumption during the cycle, such as the number of API calls."),
            ("Coupon", "A reusable discount that can be applied to a customer or subscription as a fixed amount or a percentage, for a limited or unlimited time."),
            ("Cancellation", "The ending of a subscription. It can take effect immediately or at the end of the current period, and the choice determines whether a final invoice is created."),
        ],
    ),
    _glossary(
        "glossary-developer-terms.md",
        "Glossary: Developer Terms",
        "This glossary collects the technical terms that appear in the Ledgerline API reference and SDK guides.",
        [
            ("API key", "A credential that authenticates requests. Secret keys start with `sk_live_` or `sk_test_`, and restricted keys start with `rk_live_` and carry specific scopes."),
            ("Bearer token", "The format used in the `Authorization` header. Requests send `Authorization: Bearer <key>` over HTTPS."),
            ("Scope", "A permission attached to a restricted key, such as `charges:read` or `payouts:write`. A request that needs a scope the key lacks is rejected."),
            ("API version", "A dated identifier, such as `2026-06-01`, sent in the `Ledgerline-Version` header. It fixes the shape of requests and responses so that changes do not break existing integrations."),
            ("Idempotency key", "A unique value sent in the `Idempotency-Key` header that makes a request safe to retry. Keys are stored for 24 hours."),
            ("Webhook", "An HTTP callback that Ledgerline sends to your server when an event occurs. Each delivery is signed so that you can verify its origin."),
            ("Event", "A record of something that happened in your account. Event identifiers begin with `evt_`, and each event has a type such as `charge.succeeded`."),
            ("Signing secret", "A value beginning with `whsec_` that is used to verify webhook signatures. Every webhook endpoint has its own secret."),
            ("Rate limit", "The maximum number of requests allowed per second. The limit is 100 in live mode and 25 in test mode, and excess requests receive a `429` response."),
            ("Cursor", "An object identifier used to move through list results. `starting_after` and `ending_before` are the cursor parameters."),
            ("Request ID", "A unique identifier returned in the response headers of every request. Quote it when you contact support."),
            ("Expandable field", "A response field that normally contains only an identifier but can be replaced with the full object when you request expansion."),
            ("Test mode", "A separate environment that uses `sk_test_` keys and simulated payment methods, so that no real money moves."),
        ],
    ),
    _glossary(
        "glossary-security-terms.md",
        "Glossary: Security Terms",
        "This glossary defines security terms used in the Ledgerline documentation and in the dashboard. Practical instructions are given in the security and two-factor authentication guides.",
        [
            ("Authentication", "The process of proving identity. For the API, authentication is performed with a key. For the dashboard, it is performed with a password and optionally a second factor."),
            ("Authorization", "The decision about what an authenticated party may do. In Ledgerline, authorization is controlled by key scopes and by dashboard team roles."),
            ("Two-factor authentication", "A sign-in method that requires a password plus a second proof, such as a code from an authenticator app. It protects accounts when a password is stolen."),
            ("Least privilege", "The principle of granting only the permissions that a person or system needs. Restricted keys and limited roles implement this principle."),
            ("Key rotation", "The practice of replacing a credential on a regular schedule or after suspected exposure. Rolling a key creates an overlap window, 24 hours by default and at most 7 days."),
            ("HMAC", "A hash-based message authentication code. Webhook signatures are an HMAC-SHA256 computed over the timestamp and payload using the signing secret."),
            ("Replay attack", "An attack in which a captured message is sent again later. Webhook verification rejects signatures whose timestamp is more than 300 seconds away from the current time."),
            ("TLS", "Transport Layer Security, the protocol that encrypts data in transit. All API traffic and all webhook endpoints must use HTTPS with a valid, publicly trusted certificate."),
            ("Tokenization", "Replacing sensitive card data with a non-sensitive token. Tokens can be stored and used by your systems without exposing card numbers."),
            ("Encryption at rest", "Protection of stored data with encryption so that it cannot be read from disk without the keys."),
            ("Audit log", "A chronological record of security-relevant actions in the dashboard, such as key creation and role changes."),
            ("Session timeout", "The period of inactivity after which a dashboard user is signed out automatically."),
        ],
    ),
    _glossary(
        "glossary-compliance-terms.md",
        "Glossary: Compliance Terms",
        "The following terms appear in the legal and regulatory parts of the Ledgerline documentation. They are explained here in plain language and are not legal advice.",
        [
            ("PCI DSS", "The Payment Card Industry Data Security Standard, a set of requirements for organizations that store, process or transmit card data. Ledgerline is certified, and your obligations depend on how you integrate."),
            ("SAQ", "A Self-Assessment Questionnaire used by merchants to confirm PCI compliance. Integrations that use hosted fields or tokenization generally qualify for the shortest form."),
            ("KYC", "Know Your Customer. The identity verification Ledgerline performs on merchants before enabling live payments."),
            ("KYB", "Know Your Business. The verification of a company's legal entity, ownership and activities as part of onboarding."),
            ("AML", "Anti-money-laundering rules that require monitoring of transactions and reporting of suspicious activity."),
            ("GDPR", "The General Data Protection Regulation of the European Union, which governs the handling of personal data. Ledgerline provides a data processing agreement and an EU data-residency host."),
            ("Data controller", "The party that decides why and how personal data is processed. In most integrations, the merchant is the controller of its customers' data."),
            ("Data processor", "The party that processes personal data on behalf of a controller. Ledgerline acts as a processor for the personal data you send to the API."),
            ("Data residency", "The requirement that data is stored in a particular geographic region. The host `https://eu.api.ledgerline.example` keeps data in the European Union."),
            ("Strong customer authentication", "A requirement in some regions that online payments be verified with two independent factors, for example a password and a code sent to a phone."),
            ("Chargeback", "A forced reversal of a card payment initiated by the cardholder's issuer. Handling rules are described in the dispute handling policy."),
            ("Sanctions screening", "The checking of customers and transactions against government lists of restricted parties. Ledgerline does not process payments for sanctioned parties."),
        ],
    ),
]


# ---------------------------------------------------------------------------
# Policies
# ---------------------------------------------------------------------------

_POLICIES = [
    (
        "acceptable-use-policy.md",
        """# Acceptable Use Policy

This policy describes how you may and may not use the Ledgerline services. It applies to every account, to every person who acts on behalf of an account, and to every application that calls the Ledgerline API. By using the services you agree to follow it.

## Permitted use

You may use Ledgerline to accept payments for legitimate goods and services, to manage customers, subscriptions and invoices, and to send payouts to your verified bank accounts. You may build integrations for your own business or for clients, provided that you remain responsible for their behavior.

## Prohibited activities

You must not use the services to do any of the following:

- Process payments for activities that are illegal in the places where you or your customers are located.
- Process payments for businesses listed in the prohibited businesses policy.
- Submit transactions that you know to be fraudulent, or test stolen card numbers against the live API.
- Pass transactions made by another business through your account without prior written approval.
- Create several accounts in order to avoid limits, reviews or a previous account closure.
- Misrepresent your identity, your business or the nature of your products when you apply or when you answer a verification request.
- Interfere with the operation of the services, including by deliberately exceeding rate limits or probing for weaknesses without permission.

## Protecting credentials

You are responsible for all activity that takes place with your keys and your dashboard logins. Keep secret keys on servers, never in mobile applications or public repositories. Roll a key immediately if you suspect that it has been exposed. Enable two-factor authentication for every dashboard user.

## Customer treatment

You must describe your products and prices accurately, make your refund and cancellation terms easy to find, and use a recognizable statement descriptor. Subscription customers must be told clearly when and how often they will be charged.

## Monitoring and enforcement

Ledgerline monitors usage patterns to detect abuse and to protect merchants and cardholders. If we believe that this policy has been violated, we may request information, apply limits, hold payouts while we investigate, suspend access, or close the account. Where possible we will notify you first and give you a reasonable chance to respond.

## Reporting violations

If you believe that someone is using Ledgerline in a way that breaks this policy, send a report to the trust team through the contact form on the dashboard. Include as much detail as you can, such as identifiers of the objects involved.

## Changes

We may update this policy as our services and legal obligations change. Significant changes are announced on the dashboard at least 30 days before they take effect.
""",
    ),
    (
        "privacy-policy.md",
        """# Privacy Policy

This policy explains what personal data Ledgerline collects, why we collect it, how long we keep it and what rights you have. It covers the website, the dashboard and the API.

## Roles

For the personal data of your own customers that you send to the API, such as names, email addresses and card details, you are the data controller and Ledgerline is the data processor. For data about you and your team members, such as dashboard login details and business verification documents, Ledgerline is the controller.

## Data we collect

- **Account data:** names, email addresses, phone numbers, company details and the identity information needed for verification.
- **Transaction data:** amounts, currencies, timestamps, payment method details in tokenized form, customer identifiers and the metadata you attach to objects.
- **Technical data:** IP addresses of dashboard sessions, device and browser information, API request logs and request identifiers.
- **Communications:** messages you send to support and your notification preferences.

## How we use data

We use data to provide and secure the services, to process payments and payouts, to prevent fraud, to meet legal obligations such as anti-money-laundering rules, to provide support and to improve the products. We do not sell personal data, and we do not use cardholder data for advertising.

## Sharing

We share data only with card networks, acquirers and banks that are needed to complete transactions, with service providers who operate infrastructure on our behalf under written agreements, and with authorities when the law requires it. Our current list of sub-processors is available in the dashboard.

## Location of data

Data is stored in the region of the host you use. Accounts that use `https://eu.api.ledgerline.example` keep their primary data in the European Union. Where data is transferred internationally, we rely on recognized transfer mechanisms such as standard contractual clauses.

## Your rights

Depending on where you live, you may have the right to access, correct, delete or export your personal data, to object to certain processing and to withdraw consent. If you are a customer of one of our merchants, contact that merchant first, because the merchant controls the purposes of the processing. Requests to Ledgerline can be made through the privacy form on the dashboard, and we respond within 30 days.

## Security

We protect data with encryption in transit and at rest, access controls, logging and regular independent assessments. See the security and PCI compliance policy for details.

## Contact

Questions about this policy can be sent to the privacy team through the dashboard contact form.
""",
    ),
    (
        "data-retention-policy.md",
        """# Data Retention Policy

This policy states how long Ledgerline keeps different kinds of data and what happens when the retention period ends. Retention periods balance legal requirements, your operational needs and the principle of keeping personal data no longer than necessary.

## Principles

We keep data only for as long as it is needed for the purpose for which it was collected, or for as long as the law requires. When data is no longer needed, we delete it or anonymize it so that it can no longer be linked to a person.

## Retention periods

| Data category | Retention |
| --- | --- |
| Transaction records (charges, refunds, payouts) | 7 years after the transaction, to meet financial record-keeping rules |
| Invoices and billing documents | 7 years after issue |
| Customer objects and saved payment methods | Until you delete them, or 3 years after the last activity |
| API request logs | 90 days |
| Webhook delivery logs | 30 days |
| Idempotency keys | 24 hours |
| Dashboard audit logs | 2 years |
| Identity verification documents | 5 years after the account is closed |
| Support conversations | 3 years after the conversation ends |
| Test mode data | Until you reset the sandbox, or 12 months of inactivity |

## Card data

Full card numbers are stored only in the secure vault and only as long as the payment method is saved to a customer. When you delete a payment method or the customer, the card data is removed from the vault. Security codes are never stored after a payment attempt.

## Deletion requests

You can delete customers through the API or the dashboard. Deleting a customer removes personal fields from the customer object, but transaction records that we must keep by law remain, with personal details replaced by anonymous identifiers where the law allows. A deletion request that is submitted for your own team members is handled within 30 days.

## Legal holds

If we are legally required to preserve data, for example because of an investigation or a pending legal claim, the normal deletion schedule is suspended for the affected records until the hold is lifted.

## Backups

Deleted data may persist in encrypted backups for up to 35 days. Backups are not used to restore individual deleted records, and they are overwritten on a rolling basis.

## Exports

Before closing an account, export the reports and records you need from the dashboard. After closure, access to the dashboard ends, but retention periods in this policy continue to apply.
""",
    ),
    (
        "security-and-pci-compliance-policy.md",
        """# Security and PCI Compliance Policy

Ledgerline handles payment data on behalf of thousands of businesses, and we design our systems on the assumption that every layer must be protected. This document summarizes our security practices and explains what is expected from you as a merchant.

## PCI DSS status

Ledgerline is validated as a PCI DSS Level 1 service provider. An annual assessment is performed by an independent qualified assessor, and the attestation of compliance is available from the dashboard under the compliance section. Your own PCI scope depends on how you collect card details.

## Reducing your scope

The simplest way to stay in a small scope is to make sure that card numbers never touch your servers. Use the hosted payment fields and the mobile SDKs, which send card details directly to Ledgerline and give you a token in return. Integrations of this kind generally qualify for the shortest self-assessment questionnaire. If you decide to send card numbers to your own servers, you take on a much larger set of requirements and must tell us before you do so.

## Platform security

- **Encryption:** all traffic uses TLS 1.2 or later, and stored sensitive data is encrypted with keys managed in dedicated hardware security modules.
- **Access control:** employees receive the minimum access they need, authenticate with hardware-backed second factors and are reviewed every quarter.
- **Logging:** security-relevant events are logged and monitored around the clock.
- **Testing:** we run regular penetration tests, code reviews and dependency scans, and we operate a responsible disclosure program.
- **Resilience:** infrastructure is spread over several availability zones, and recovery procedures are tested at least twice a year.

## Merchant responsibilities

You are responsible for keeping secret keys confidential, using restricted keys with the narrowest possible scopes, requiring two-factor authentication for team members, and verifying webhook signatures. Webhook endpoints must use HTTPS with a valid, publicly trusted certificate. Remove dashboard access promptly when someone leaves your organization. Keep your server software and the Ledgerline SDKs up to date; we recommend major version 5 or later.

## Incident response

If we discover an incident that affects your data, we notify you without undue delay and in any case within 72 hours of confirmation, together with the facts we have and the steps we are taking. If you discover a problem with your own systems, such as a leaked key, roll the key at once and contact us.

## Reporting vulnerabilities

Please report suspected vulnerabilities through the responsible disclosure form. We acknowledge reports within two business days and do not take legal action against good-faith research that follows the program rules.
""",
    ),
    (
        "service-level-agreement.md",
        """# Service Level Agreement

This document describes the availability that Ledgerline commits to for the production API and the remedies that apply when we fall short. It applies to live mode only. Test mode is provided without an availability commitment.

## Scope

The commitment covers the following services, all measured at the public endpoints `https://api.ledgerline.example` and `https://eu.api.ledgerline.example`:

- Creating and retrieving charges, refunds, customers, subscriptions and invoices.
- Creating payouts and retrieving their status.
- Delivery of webhook events.

The dashboard at `https://dashboard.ledgerline.example` is operated on a reasonable-efforts basis and is not included in the calculation.

## Availability commitment

Ledgerline commits to a monthly uptime percentage of 99.95 percent for the covered services. Uptime is calculated as the number of minutes in the month minus the minutes of downtime, divided by the total number of minutes. A minute counts as downtime if more than 5 percent of valid API requests return a server error or time out during that minute.

## Exclusions

The following are not counted as downtime:

- Scheduled maintenance announced at least 5 days in advance, limited to 4 hours per month.
- Requests that are rejected because of your own rate limit, invalid credentials or malformed input.
- Failures caused by your network, your systems or third-party services you depend on.
- Outages of card networks or banks that are outside our control.
- Suspension of your account under the acceptable use policy.

## Service credits

If the monthly uptime percentage falls below the commitment, you may claim a credit against future processing fees.

| Monthly uptime | Credit |
| --- | --- |
| Below 99.95 percent but at least 99.9 percent | 10 percent of the month's fees |
| Below 99.9 percent but at least 99.0 percent | 25 percent of the month's fees |
| Below 99.0 percent | 50 percent of the month's fees |

Credits must be requested through the dashboard within 30 days of the end of the month in which the incident occurred, and the request should include the affected times and request identifiers. Credits are the sole remedy for failure to meet the commitment.

## Status and communication

Current and past incidents are published on the status page. During an incident we post an initial acknowledgement within 30 minutes and provide updates at least every hour until it is resolved, followed by a written summary within 5 business days for major incidents.

## Support response targets

Critical issues that block payment processing receive a first response within 1 hour, 24 hours a day. Other requests are answered within one business day.
""",
    ),
    (
        "dispute-handling-policy.md",
        """# Dispute Handling Policy

A dispute occurs when a cardholder asks their issuing bank to reverse a payment. This policy explains how Ledgerline handles disputes, what is expected from merchants and how dispute rates can affect an account.

## How disputes begin

A cardholder may contact the issuer because they do not recognize a payment, say that goods were not received, or believe that an amount is wrong. The issuer then opens a dispute with the card network, and the amount of the disputed charge is withdrawn from your funds while the case is open. You are notified by email, in the dashboard and through a `dispute.created` webhook event.

## Your response window

You normally have between 7 and 21 days to answer, depending on the card network. The deadline is shown on the dispute page and in the `evidence_due_by` field. If you do not respond in time, the dispute is lost automatically. Submit evidence early, because the issuer's decision can take several weeks after submission.

## Evidence that helps

Useful evidence includes:

- Proof of delivery, such as tracking numbers and signed receipts.
- Records that show that the customer used the product or service.
- Communication with the customer, including agreement to your terms and refund policy.
- A clear description of the transaction and a recognizable statement descriptor.
- For subscriptions, proof that the customer was told about the recurring schedule and did not cancel.

Upload files in PDF, JPEG or PNG format with a combined size under 5 MB, and add a short written summary that guides the reviewer through the documents.

## Accepting a dispute

If you agree with the cardholder, you can accept the dispute or issue a refund before the deadline. Accepting closes the case immediately. Note that refunding a charge that is already under dispute is generally not possible, so choose one path only.

## Fees

A dispute fee applies to each case, and the fee is returned to you if you win. The current amounts are listed in your pricing agreement.

## Dispute rates and reserves

Card networks monitor the ratio of disputes to transactions. If your rate stays above 0.75 percent for a calendar month, we contact you with an improvement plan. Persistently high rates may lead to a rolling reserve on payouts, to additional verification or, in serious cases, to account review. We encourage you to reduce disputes through clear descriptors, prompt support and easy refunds.

## Prevention tips

Respond quickly to customers, keep delivery records, make cancellation simple and send receipts to every customer. Enabling the customer portal lets subscribers manage their own plans and reduces confusion about charges.
""",
    ),
    (
        "prohibited-businesses-policy.md",
        """# Prohibited Businesses Policy

Ledgerline cannot support every type of business. Card networks, banks and the laws of the places we operate in restrict some activities, and some present risks that we are not able to manage. This policy lists the categories that are prohibited and the categories that need prior approval.

## Prohibited categories

You may not use Ledgerline to accept payments for:

- Illegal products or services, including controlled substances and counterfeit goods.
- Weapons, ammunition and explosives.
- Adult content involving minors, or any content that is exploitative or non-consensual.
- Gambling, betting and games of chance that are not licensed in the relevant jurisdictions.
- Pyramid schemes, multi-level marketing schemes that pay for recruitment, and get-rich-quick offers.
- Unlicensed money transmission, sale of virtual currency without the required registrations, and unregulated lending.
- Items that infringe intellectual property rights.
- Tobacco and vaping products sold online without age verification and the required licences.
- Services that facilitate fraud, such as stolen identity data, and fake documents.
- Debt collection for illegal or unenforceable debts.
- Any business that appears on a sanctions list or is located in a sanctioned territory.

## Businesses that need approval

The following categories are allowed only after a review by our risk team. Approval can include conditions, such as lower limits or a rolling reserve.

- Travel and ticketing that charges well before delivery.
- Subscriptions with free trials that convert automatically.
- Digital goods and software sold with extended refund periods.
- Pharmacies and health products.
- Crowdfunding and fundraising platforms.
- Marketplaces and platforms that pay out to third parties.

## How reviews work

When you apply, you describe your products, your customers and your expected volumes. We may ask for licences, a website review and sample receipts. Reviews usually take two to five business days. We review accounts again if the nature of the business changes or if monitoring reveals activity that does not match the description you provided.

## Consequences of violations

If an account is found to be conducting prohibited activity, we may refuse transactions, withhold payouts for the time needed to investigate and settle disputes, close the account and report the activity to the authorities where the law requires it.

## Asking before you start

If you are unsure whether your business falls into one of these categories, ask the risk team through the dashboard before you launch. It is much easier to obtain approval at the start than to resolve a closure later.
""",
    ),
    (
        "cookie-policy.md",
        """# Cookie Policy

This policy explains how Ledgerline uses cookies and similar technologies on the marketing website, in the dashboard and in hosted payment pages. Cookies are small text files that a site stores in your browser so that it can remember information between visits.

## Types of cookies we use

**Strictly necessary cookies.** These make the service work and cannot be turned off. They keep you signed in to the dashboard, protect forms against cross-site request forgery, remember your two-factor authentication status and balance traffic across servers. Without them, the dashboard would not function.

**Preference cookies.** These remember choices such as your language, the time zone used in reports and whether the dashboard is showing test mode or live mode.

**Analytics cookies.** These help us understand which documentation pages and dashboard features are used so that we can improve them. The data is aggregated, and we configure analytics so that full IP addresses are not stored.

**Marketing cookies.** On the public website only, we may use cookies that measure the effectiveness of our campaigns. They are never used on hosted payment pages or inside the dashboard.

## Cookies on payment pages

Hosted payment pages use a limited set of cookies to prevent fraud, to remember that a payment form was submitted and to support secure card entry. These cookies do not contain card numbers, and they are not used for advertising.

## Cookie lifetimes

| Category | Typical lifetime |
| --- | --- |
| Session cookies | Deleted when you close the browser |
| Dashboard sign-in | Up to 12 hours of activity, or 30 days if you choose to stay signed in |
| Preferences | 12 months |
| Analytics | 13 months |
| Marketing | 6 months |

## Managing your choices

When you first visit the public website, a banner lets you accept or decline optional cookies. You can change your selection at any time from the cookie settings link in the footer. You can also block or delete cookies in your browser settings, but blocking strictly necessary cookies will stop you from using the dashboard.

## Third parties

Some analytics and marketing cookies are set by service providers acting on our behalf. They may only use the information to provide their service to us, and the list of providers is available in the cookie settings dialog.

## Do Not Track

Where your browser sends a Do Not Track or Global Privacy Control signal, we treat it as a request to decline optional cookies.

## Updates

We may update this policy when we change the cookies we use. The date of the latest revision appears at the bottom of the page, and substantial changes are announced in advance.
""",
    ),
]


# ---------------------------------------------------------------------------
# Guides
# ---------------------------------------------------------------------------

_GUIDES = [
    (
        "accepting-cards-in-south-korea.md",
        """# Accepting Cards in South Korea

Ledgerline supports payments from customers in South Korea in Korean won. This guide covers the currency rules, the customer experience and the practical steps to prepare an account for Korean customers.

## Currency

The Korean won has no minor unit. When you create a charge with the currency `krw`, the `amount` is the whole number of won. A charge for 15,000 won uses `amount: 15000`, not `1500000`. This differs from currencies such as the US dollar, where `1999` means 19.99. Always check that your price formatting code does not multiply won amounts by one hundred.

```json
{
  "amount": 15000,
  "currency": "krw",
  "payment_method": "pm_test_visa"
}
```

## Supported cards

Customers can pay with major domestic cards as well as international cards that carry a Visa or Mastercard logo. Domestic cards are issued by Korean banks and card companies, and many of them require extra verification steps when they are used online. Support for domestic cards depends on your account's verification status, so confirm in the dashboard that the Korean payment methods are enabled before launch.

## Customer authentication

Online payments in Korea commonly involve an approval step in the cardholder's banking or card application. Your checkout must give the customer enough time to complete this step. If you use the hosted payment page or the mobile SDKs, the flow is handled for you, including the redirect to the issuer's application and the return to your site. When you build your own flow, listen for the `charge.succeeded` webhook event rather than assuming success from the browser redirect.

## Installment plans

Many Korean cardholders prefer installment payments. You can offer installments of 2 to 12 months on supported cards by passing the number of months with the payment request. Interest-free installment promotions are usually funded by the issuer and are available only on selected cards and months.

## Receipts and tax

Korean customers frequently expect a cash receipt or a tax invoice. Collect the required business registration number during checkout for corporate buyers and store it as customer metadata. Issue the legal documents through your own accounting system and use Ledgerline invoices only as payment records.

## Language and presentation

Show prices in won with a thousands separator and no decimal places. Provide a Korean-language statement descriptor where possible, so that customers recognize the charge on their card statement. The dashboard and customer emails can be localized from the settings page.

## Settlement

Payouts for won charges follow the normal schedule, with funds available two business days after the charge. If your bank account uses a different currency, the payout is converted at the rate shown in your payout report. See the multi-currency pricing guide for more details on conversion.
""",
    ),
    (
        "multi-currency-pricing.md",
        """# Multi-Currency Pricing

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
""",
    ),
    (
        "customer-portal.md",
        """# Customer Portal

The customer portal is a hosted page where your customers can manage their own billing without contacting you. It reduces support load and lowers the chance that a confused customer files a dispute. This guide describes what the portal offers and how to enable it.

## What customers can do

Customers who open the portal can:

- View their active subscriptions and the next billing date.
- Update or replace the card used for payment.
- Change plans, with proration shown before they confirm.
- Cancel a subscription, either immediately or at the end of the current period.
- Download past invoices and receipts as PDF files.
- Update their name, email address and billing address.

You decide which of these actions are available. For example, you may allow card updates and invoice downloads but require that cancellations go through your own flow.

## Enabling the portal

Open the dashboard and go to the billing settings, then choose the customer portal section. Select the features you want to offer, add links to your terms of service and privacy policy, and pick the products that customers may switch between. Save the configuration. A separate configuration exists for test mode, so you can try the portal before it is visible to real customers.

## Creating portal sessions

A portal session is a short-lived link that is tied to one customer. Create a session on your server and redirect the customer to the returned address.

```json
POST /v1/portal/sessions
{
  "customer": "cus_8f2a91",
  "return_url": "https://shop.example/account"
}
```

The response includes a `url` field. Sessions expire after a short time, so create the session at the moment when the customer clicks the link, not in advance. Never put your secret key into a web page to do this.

## Branding

The portal uses your logo, accent color and business name from the branding settings. The language follows the customer's browser, with English as the fallback. Emails sent by the portal come from a Ledgerline address unless you configure a custom sender.

## Webhooks

Changes made in the portal produce the usual events, such as `subscription.updated` and `customer.updated`. Listen for them to keep your own database in step.

## Good practice

Place a clearly visible link to the portal in your account page and in each receipt email. Customers who can cancel easily are less likely to dispute a charge they no longer want, and your dispute rate stays healthier.
""",
    ),
    (
        "reports-and-csv-exports.md",
        """# Reports and CSV Exports

The dashboard provides built-in reports for finance, operations and analysis. Every report can be exported as a CSV file so that you can open it in a spreadsheet or load it into a warehouse. This guide describes the available reports and how exports work.

## Available reports

- **Payments report.** Lists charges with their amounts, fees, status, customer and payment method type.
- **Refunds report.** Lists refunds with the original charge, the reason and the processing status.
- **Payout reconciliation.** For each payout, lists every charge, refund, fee and adjustment that it includes, so that your bank deposit can be matched exactly.
- **Subscriptions report.** Shows active, trialing and canceled subscriptions, monthly recurring revenue and churn.
- **Invoices report.** Lists invoices with their due dates, amounts and collection status.
- **Disputes report.** Lists disputes, evidence deadlines and outcomes.
- **Tax report.** Summarizes amounts by tax rate and jurisdiction for the period you select.

## Creating an export

Open the report, choose the date range and apply any filters, such as currency or customer. Select the export button and pick the columns that you want. Small exports download immediately. Large exports are prepared in the background, and you receive an email with a download link when the file is ready. The link stays valid for 7 days and requires you to be signed in.

## File format

CSV files use UTF-8 encoding with a header row. Amounts are written in major units with a decimal point, such as `19.99`, and the currency is in a separate column. Timestamps are in UTC and follow the ISO 8601 format. If you open files in a spreadsheet application that expects a different encoding, import the file and choose UTF-8 explicitly to avoid garbled characters in names.

## Scheduled exports

You can schedule a report to be generated daily, weekly or monthly and delivered by email to selected team members. Scheduled reports use a relative date range, such as the previous month, so that each run covers a fresh period.

## Permissions

Only team members with a role that includes report access can create exports. Reports that contain customer details require a role with permission to view personal data. See the team roles guide for the details.

## Using the API instead

If you need data in near real time, use the list endpoints of the API with pagination, or subscribe to webhook events. Exports are designed for periodic review and accounting rather than for continuous synchronization.
""",
    ),
    (
        "team-roles-and-dashboard-permissions.md",
        """# Team Roles and Dashboard Permissions

You can invite colleagues to your Ledgerline account and give each of them a role that matches their job. Roles determine which parts of the dashboard a person can see and what they can change. This guide explains the available roles and how to manage them.

## Built-in roles

| Role | Purpose |
| --- | --- |
| Owner | Full control, including closing the account and changing the legal entity. Every account has at least one owner. |
| Administrator | Manages team members, settings and API keys, but cannot close the account. |
| Developer | Views and creates API keys within their allowed scopes, manages webhook endpoints and uses test mode freely. |
| Finance | Views payments, payouts, invoices and reports, and can export data. Cannot change settings. |
| Support | Views customers and charges, issues refunds up to a limit and responds to disputes. |
| Read-only | Views dashboards without the ability to change anything or see full customer details. |

## Inviting people

Open the team page in the dashboard, choose to invite a member and enter their email address. Pick a role and send the invitation. The invitation is valid for 7 days. The recipient creates a login and is asked to set up two-factor authentication before they can reach any data.

## Changing and removing access

Owners and administrators can change a role at any time. The change takes effect on the person's next page load. When someone leaves your organization, remove them immediately. Removing a member signs them out of every session. If that person created API keys, review those keys and roll any that you do not recognize.

## Sensitive permissions

Some actions are protected separately from the role:

- Viewing a secret key requires recent re-authentication.
- Changing the payout bank account requires confirmation from a second administrator when you have more than one.
- Exporting data that contains personal details is recorded in the audit log.

## Test mode and live mode

Developers can work in test mode without restrictions. Access to live mode data depends on the role. You can give a contractor access to test mode only by choosing the limited developer role.

## Auditing

Every role change, key creation and export appears in the audit log, which is visible to owners and administrators. Review it regularly, especially after staff changes.

## Recommendations

Follow the principle of least privilege: give people the smallest role that allows them to do their work, keep the number of owners low and require two-factor authentication for everyone.
""",
    ),
    (
        "two-factor-authentication.md",
        """# Two-Factor Authentication

Two-factor authentication, often shortened to 2FA, protects your dashboard account by requiring a second proof of identity in addition to your password. Even if your password is stolen, an attacker cannot sign in without the second factor. Ledgerline recommends that every team member enables it, and accounts can require it for the whole team.

## Supported methods

- **Authenticator app.** An application on your phone generates a six-digit code that changes every 30 seconds. This is the recommended method.
- **Security key.** A physical key that supports the WebAuthn standard. This method resists phishing and is recommended for owners and administrators.
- **Text message.** A code sent to your phone number. It is the least secure option because phone numbers can be transferred to another person, and it should be used only as a fallback.

## Turning on 2FA

1. Sign in to the dashboard and open your profile settings.
2. Select the security section and choose to enable two-factor authentication.
3. Pick a method. For an authenticator app, scan the displayed QR code, then enter the first code to confirm that it works.
4. Save the recovery codes that are shown. Each code can be used once if you lose your device.

## Requiring 2FA for the team

Owners can make 2FA mandatory in the team settings. Members who have not yet enabled it are asked to do so at their next sign-in and cannot use the dashboard until they complete the setup. New invitations always include the setup step.

## Signing in

After you enter your password, you are asked for the code or security key. You can choose to trust a device for 30 days, in which case the second factor is requested less often. Trusted devices are revoked automatically if you change your password.

## Losing your device

If you lose your phone or key, use one of your recovery codes to sign in and then register a new method. If you have no recovery codes, ask an owner of your account to reset your 2FA, which will require you to set it up again at the next login. Owners who are locked out can start an identity verification process with support, which takes several business days.

## Sensitive actions

Even after you sign in, some actions request the second factor again. These include viewing a secret key, changing the payout bank account and removing a team member.

## Good practice

Store recovery codes in a password manager, register more than one method, and avoid sharing a single login among several people.
""",
    ),
    (
        "resetting-sandbox-data.md",
        """# Resetting Sandbox Data

Test mode, also called the sandbox, keeps everything you create while you develop: customers, charges, subscriptions, invoices and webhook events. Over time this data can grow large or become confusing. You can reset the sandbox to start again with a clean state. This guide explains what a reset removes, what it keeps and how to perform it.

## What is deleted

A reset permanently deletes all test mode objects, including:

- Customers and their saved test payment methods.
- Charges, refunds and payouts created with test keys.
- Subscriptions, invoices, coupons, prices and products.
- Disputes and events, along with delivery logs for test webhooks.
- Reports and exports generated from test data.

## What is kept

A reset does not affect live mode in any way. The following settings are retained:

- Test API keys and restricted test keys.
- Webhook endpoint configurations and their signing secrets.
- Team members, roles and branding.
- Account settings, such as the statement descriptor and portal configuration.

If you want to delete a test key or an endpoint, you must do that separately.

## How to reset

1. Switch the dashboard to test mode using the toggle in the header.
2. Open the developer settings and select the test data section.
3. Choose to delete all test data. The dashboard shows a summary of how many objects of each type will be removed.
4. Type the name of your account to confirm and submit.

Only owners and administrators can perform a reset. The action is recorded in the audit log. A reset normally completes within a few minutes, and a large sandbox may take longer. During that time, API requests in test mode may return errors about missing objects.

## Resetting from the API

There is no public API call to reset the sandbox, which is intentional, so that a leaked test key cannot be used to remove data. If you need to clean up objects regularly in automated tests, delete the specific objects you created, for example customers, at the end of each test.

## Planning for a reset

Before you reset, make sure that no automated tests or colleagues are in the middle of a run. Identifiers such as customer or price IDs will no longer exist, so any configuration that refers to them must be recreated. Idempotency keys are cleared as well, which means a previously used key can now create a new object.

## After the reset

Recreate the products and prices your tests depend on, preferably through a setup script that you keep in version control. Re-running that script after each reset takes only a moment and keeps environments consistent between developers.
""",
    ),
    (
        "migrating-from-api-version-2025-01-01.md",
        """# Migrating from API Version 2025-01-01

This guide helps you move an integration from API version `2025-01-01` to the current version `2026-06-01`. API versions are selected with the `Ledgerline-Version` header. Your account's default version does not change when new versions are released, so you upgrade when you are ready.

## Migration approach

1. Read the list of changes below and note which ones affect your code.
2. Upgrade the SDK to major version 5, which targets the new version and verifies the `v2` webhook signature scheme.
3. Send the header `Ledgerline-Version: 2026-06-01` in test mode and run your test suite.
4. Update your webhook handlers and deploy them before changing the version in live mode.
5. Roll out the new version gradually, for example one service at a time.

You can send different versions on different requests, which allows a staged migration without a single cutover.

## Notable changes

**Webhook signatures.** The legacy `v1` signature scheme was retired on 2026-11-16. Endpoints must verify the `Ledgerline-Signature` header in the form `t=<unix>,v2=<hex>`, an HMAC-SHA256 of the timestamp and payload using the endpoint's `whsec_` secret. Reject requests whose timestamp differs from the current time by more than 300 seconds. SDKs from version 5.0 do this for you.

**Amounts as integers only.** Amount fields no longer accept decimal strings. Send integers in minor units, for example `1999` for 19.99 USD.

**List responses.** Lists always return an object with `data` and `has_more`. The older `total_count` field is no longer included, because computing it was slow on large accounts. Use cursors to traverse results.

**Expandable fields.** The `customer` field on a charge returns an identifier by default. Use the `expand` parameter to receive the full customer object.

**Renamed fields.** The refund field `reason_code` is now `reason`, and the subscription field `plan` has been replaced by `items`, which supports several prices on one subscription.

**Error format.** Errors now include a stable `code` string and a `request_id`. Match on the code instead of the message text.

## Testing the migration

Replay representative requests in test mode with the new version, compare the responses with the old ones and check each field your code reads. Create test events and make sure your webhook endpoint accepts the new signature format.

## Rolling back

If you find a problem after deploying, set the version header back to `2025-01-01` for the affected requests. Older versions remain available for the period announced in the changelog, so complete the migration before that time ends.
""",
    ),
    (
        "ios-sdk.md",
        """# iOS SDK

The Ledgerline iOS SDK lets you collect card details inside your iPhone or iPad application without the numbers ever reaching your servers. The SDK sends the details directly to Ledgerline and returns a payment method token that your backend can use to create a charge. This approach keeps your PCI scope small.

## Requirements

The SDK supports iOS 15 and later and is written in Swift. It can be added with Swift Package Manager or CocoaPods. The package name is `Ledgerline` and the repository lives under the `ledgerline` organization.

## Installation

With Swift Package Manager, open your project in Xcode, choose to add a package dependency and enter the repository address. Select version 5.0 or later. With CocoaPods, add `pod 'Ledgerline', '~> 5.0'` to your Podfile and run `pod install`.

## Configuration

Configure the SDK once, as early as possible, with a publishable key. Never embed a secret key in a mobile application, because it can be extracted from the app bundle.

```swift
import Ledgerline

LedgerlineConfiguration.shared.publishableKey = "pk_test_example"
```

## Collecting a card

The SDK offers a ready-made card entry sheet that validates the number, expiry date and security code as the customer types, and supports Apple Pay where it is enabled for your account.

```swift
let sheet = CardEntrySheet(amountDescription: "Order 8841")
sheet.present(from: self) { result in
    switch result {
    case .completed(let paymentMethod):
        sendToBackend(paymentMethod.id)
    case .canceled:
        break
    case .failed(let error):
        show(error.localizedDescription)
    }
}
```

## Creating the charge

Send the returned payment method identifier to your server, and create the charge there with your secret key and an idempotency key. Never trust a client to tell you the amount. Calculate it on the server from your own order data.

## Customization

You can adjust colors, fonts and corner radii through the appearance object so that the sheet matches your application. The SDK supports dark mode and Dynamic Type, and the labels are localized in more than 20 languages.

## Testing

Use a `pk_test_` key and the test card number 4242 4242 4242 4242 with any future expiry date and any security code. The simulator supports the card sheet, but Apple Pay must be tested on a physical device.

## Distribution notes

Include a clear purpose string if you request camera access for card scanning. Review the SDK's privacy manifest, which is bundled with the package, when you complete your App Store privacy answers.
""",
    ),
    (
        "android-sdk.md",
        """# Android SDK

The Ledgerline Android SDK lets you collect card details inside your Android application and exchange them for a payment method token. Card numbers go directly from the device to Ledgerline, so they never pass through your servers, which keeps your PCI scope small.

## Requirements

The SDK supports Android 7.0 (API level 24) and later. It is written in Kotlin and is also usable from Java. The library is published to Maven Central under the group `com.ledgerline`.

## Installation

Add the dependency to your module's Gradle file:

```kotlin
dependencies {
    implementation("com.ledgerline:ledgerline-android:5.0.0")
}
```

Sync the project after you edit the file. Check the release notes for the latest 5.x version.

## Configuration

Initialize the SDK in your `Application` class with a publishable key. Never put a secret key in the application, because the package can be decompiled and the key extracted.

```kotlin
class ShopApp : Application() {
    override fun onCreate() {
        super.onCreate()
        Ledgerline.init(this, "pk_test_example")
    }
}
```

## Collecting a card

The SDK provides a prebuilt card entry activity that validates the number, expiry date and security code, supports autofill and works with Google Pay when it is enabled for your account.

```kotlin
val launcher = registerForActivityResult(CardEntryContract()) { result ->
    when (result) {
        is CardEntryResult.Completed -> sendToBackend(result.paymentMethod.id)
        is CardEntryResult.Canceled -> Unit
        is CardEntryResult.Failed -> showError(result.error.message)
    }
}
launcher.launch(CardEntryConfig(amountDescription = "Order 8841"))
```

## Creating the charge

Pass the payment method identifier to your server and create the charge there with your secret key and an idempotency key. Compute the amount on the server from your own records, and never accept an amount sent by the client without checking it.

## Customization

Provide a theme overlay to change colors, typography and shapes. The SDK follows the system dark theme by default and respects font scaling. Strings are localized into more than 20 languages, and you can override any of them in your own resources.

## Testing

Use a `pk_test_` key together with the test card number 4242 4242 4242 4242, any future expiry date and any security code. Google Pay can be tried on an emulator that has the Play Services image, using the test environment setting.

## Release builds

If you enable code shrinking, the SDK ships its own consumer rules for R8, so no extra configuration is needed. Keep the SDK updated, because security fixes are delivered through minor releases of major version 5.
""",
    ),
]


FILLER_DOCS: list[tuple[str, str]] = (
    _build_sdk_docs() + _GLOSSARIES + _POLICIES + _GUIDES
)
