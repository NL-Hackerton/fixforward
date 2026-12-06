# Resetting Sandbox Data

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
