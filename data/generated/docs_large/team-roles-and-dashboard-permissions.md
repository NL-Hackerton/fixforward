# Team Roles and Dashboard Permissions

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
