# Ruby SDK: Installation and Configuration

The official Ruby library wraps the Ledgerline REST API so that you can create charges, issue refunds, manage customers and verify webhook signatures without writing HTTP code yourself. This guide explains how to install the package, supply credentials and tune the client for production use. The current major version of the library is 5.

## Requirements

The library supports Ruby 3.0 or later. It talks to `https://api.ledgerline.example` over HTTPS and sends the `Authorization: Bearer <key>` header on every request. Webhook signature verification using the `v2` scheme is available in every release from 5.0 onward, so make sure you do not install an older major version.

## Installation

Install the package from its standard registry:

```bash
gem install ledgerline
```

With Bundler, add `gem 'ledgerline', '~> 5.0'` to your Gemfile and run `bundle install`.

## Configuring the client

Create one client when your application starts and reuse it for every request. The client holds connection pools and retry settings, so building a new one for each request wastes resources.

```ruby
require 'ledgerline'

Ledgerline.api_key = ENV.fetch('LEDGERLINE_API_KEY')
Ledgerline.api_version = '2026-06-01'
Ledgerline.max_retries = 2
Ledgerline.open_timeout = 30
```

Load the key from an environment variable or a secret manager instead of committing it to source control. Use a `sk_test_...` secret key while you develop and a `sk_live_...` key in production. Restricted keys such as `rk_live_...` work as well and are limited to the scopes you granted, for example `charges:read` or `refunds:write`.

## Configuration options

- **API version.** The library pins a default version, but you should set `2026-06-01` explicitly so that upgrading the library never changes API behavior silently. The value is sent in the `Ledgerline-Version` header.
- **Retries.** Network failures and `429` responses are retried with exponential backoff. The client honors the `Retry-After` header when the API sends one.
- **Timeout.** Set a timeout that matches your own latency budget. Thirty seconds is a reasonable upper bound.
- **Base URL.** To keep data in the European Union, point the client at `https://eu.api.ledgerline.example`.

## Verifying the setup

Make a read request, such as listing a single charge, and confirm that you receive a response with an object whose identifier begins with `ch_`. If the request fails, check the key prefix and the API version header first. For deeper diagnosis see the troubleshooting guide in `troubleshooting.md`.
