# Java SDK: Installation and Configuration

The official Java library wraps the Ledgerline REST API so that you can create charges, issue refunds, manage customers and verify webhook signatures without writing HTTP code yourself. This guide explains how to install the package, supply credentials and tune the client for production use. The current major version of the library is 5.

## Requirements

The library supports Java 11 or later. It talks to `https://api.ledgerline.example` over HTTPS and sends the `Authorization: Bearer <key>` header on every request. Webhook signature verification using the `v2` scheme is available in every release from 5.0 onward, so make sure you do not install an older major version.

## Installation

Install the package from its standard registry:

```xml
<dependency>
  <groupId>com.ledgerline</groupId>
  <artifactId>ledgerline-java</artifactId>
  <version>5.0.0</version>
</dependency>
```

For Gradle, use `implementation 'com.ledgerline:ledgerline-java:5.0.0'`. Check the release notes for the latest 5.x version.

## Configuring the client

Create one client when your application starts and reuse it for every request. The client holds connection pools and retry settings, so building a new one for each request wastes resources.

```java
LedgerlineClient client = LedgerlineClient.builder()
    .setApiKey(System.getenv("LEDGERLINE_API_KEY"))
    .setApiVersion("2026-06-01")
    .setMaxRetries(2)
    .setTimeout(Duration.ofSeconds(30))
    .build();
```

Load the key from an environment variable or a secret manager instead of committing it to source control. Use a `sk_test_...` secret key while you develop and a `sk_live_...` key in production. Restricted keys such as `rk_live_...` work as well and are limited to the scopes you granted, for example `charges:read` or `refunds:write`.

## Configuration options

- **API version.** The library pins a default version, but you should set `2026-06-01` explicitly so that upgrading the library never changes API behavior silently. The value is sent in the `Ledgerline-Version` header.
- **Retries.** Network failures and `429` responses are retried with exponential backoff. The client honors the `Retry-After` header when the API sends one.
- **Timeout.** Set a timeout that matches your own latency budget. Thirty seconds is a reasonable upper bound.
- **Base URL.** To keep data in the European Union, point the client at `https://eu.api.ledgerline.example`.

## Verifying the setup

Make a read request, such as listing a single charge, and confirm that you receive a response with an object whose identifier begins with `ch_`. If the request fails, check the key prefix and the API version header first. For deeper diagnosis see the troubleshooting guide in `troubleshooting.md`.
