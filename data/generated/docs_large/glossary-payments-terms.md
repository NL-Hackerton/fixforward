# Glossary: Payments Terms

This glossary defines the payment vocabulary used throughout the Ledgerline documentation. Terms are listed in the order in which they typically appear in a card payment.

## Acquirer

The bank or financial institution that processes card payments on behalf of a merchant and settles the funds. Ledgerline works with acquirers so that you do not need a separate merchant bank relationship for each region.

## Issuer

The bank that issued the customer's card. The issuer decides whether to approve a payment and is the party that handles most customer questions about a card statement.

## Card network

The company that operates the rules and infrastructure connecting issuers and acquirers, such as Visa or Mastercard. Network rules determine fees, refund time limits and dispute procedures.

## Charge

A single attempt to collect a payment from a customer. Charge objects have identifiers beginning with `ch_` and carry an amount, a currency and a status.

## Minor unit

The smallest denomination of a currency. API amounts are always expressed in minor units, so `1999` in US dollars is 19.99. Currencies such as the Korean won have no minor unit and use whole numbers.

## Payment method

The instrument a customer pays with, for example a card or a bank account. Payment methods can be saved to a customer and reused for later charges.

## Decline

A refusal by the issuer or by a risk check to complete a payment. Declines include a code that indicates the broad reason, such as insufficient funds or an expired card.

## Refund

A return of money from a merchant to a customer for a previous charge. Refund identifiers begin with `re_`, and a charge can be refunded in full or in several partial amounts.

## Settlement

The movement of collected funds from the card networks to Ledgerline and then to the merchant. Settlement timing differs from the time of the charge itself.

## Interchange

A fee paid by the acquirer to the issuer on each card transaction. Interchange varies by card type and region and forms part of the overall processing cost.

## Statement descriptor

The text that appears on a customer's card statement. A clear descriptor reduces confusion and lowers the number of unrecognized-payment disputes.

## Currency code

A three-letter ISO 4217 code such as `usd`, `eur` or `krw` that identifies the currency of an amount. Codes are lowercase in API requests.
