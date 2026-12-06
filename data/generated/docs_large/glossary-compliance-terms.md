# Glossary: Compliance Terms

The following terms appear in the legal and regulatory parts of the Ledgerline documentation. They are explained here in plain language and are not legal advice.

## PCI DSS

The Payment Card Industry Data Security Standard, a set of requirements for organizations that store, process or transmit card data. Ledgerline is certified, and your obligations depend on how you integrate.

## SAQ

A Self-Assessment Questionnaire used by merchants to confirm PCI compliance. Integrations that use hosted fields or tokenization generally qualify for the shortest form.

## KYC

Know Your Customer. The identity verification Ledgerline performs on merchants before enabling live payments.

## KYB

Know Your Business. The verification of a company's legal entity, ownership and activities as part of onboarding.

## AML

Anti-money-laundering rules that require monitoring of transactions and reporting of suspicious activity.

## GDPR

The General Data Protection Regulation of the European Union, which governs the handling of personal data. Ledgerline provides a data processing agreement and an EU data-residency host.

## Data controller

The party that decides why and how personal data is processed. In most integrations, the merchant is the controller of its customers' data.

## Data processor

The party that processes personal data on behalf of a controller. Ledgerline acts as a processor for the personal data you send to the API.

## Data residency

The requirement that data is stored in a particular geographic region. The host `https://eu.api.ledgerline.example` keeps data in the European Union.

## Strong customer authentication

A requirement in some regions that online payments be verified with two independent factors, for example a password and a code sent to a phone.

## Chargeback

A forced reversal of a card payment initiated by the cardholder's issuer. Handling rules are described in the dispute handling policy.

## Sanctions screening

The checking of customers and transactions against government lists of restricted parties. Ledgerline does not process payments for sanctioned parties.
