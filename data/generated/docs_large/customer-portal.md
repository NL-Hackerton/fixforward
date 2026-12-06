# Customer Portal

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
