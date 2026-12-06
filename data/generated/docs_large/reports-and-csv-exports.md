# Reports and CSV Exports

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
