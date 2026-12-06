# Dispute Handling Policy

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
