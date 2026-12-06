# Data Retention Policy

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
