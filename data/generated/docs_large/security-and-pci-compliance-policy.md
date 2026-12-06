# Security and PCI Compliance Policy

Ledgerline handles payment data on behalf of thousands of businesses, and we design our systems on the assumption that every layer must be protected. This document summarizes our security practices and explains what is expected from you as a merchant.

## PCI DSS status

Ledgerline is validated as a PCI DSS Level 1 service provider. An annual assessment is performed by an independent qualified assessor, and the attestation of compliance is available from the dashboard under the compliance section. Your own PCI scope depends on how you collect card details.

## Reducing your scope

The simplest way to stay in a small scope is to make sure that card numbers never touch your servers. Use the hosted payment fields and the mobile SDKs, which send card details directly to Ledgerline and give you a token in return. Integrations of this kind generally qualify for the shortest self-assessment questionnaire. If you decide to send card numbers to your own servers, you take on a much larger set of requirements and must tell us before you do so.

## Platform security

- **Encryption:** all traffic uses TLS 1.2 or later, and stored sensitive data is encrypted with keys managed in dedicated hardware security modules.
- **Access control:** employees receive the minimum access they need, authenticate with hardware-backed second factors and are reviewed every quarter.
- **Logging:** security-relevant events are logged and monitored around the clock.
- **Testing:** we run regular penetration tests, code reviews and dependency scans, and we operate a responsible disclosure program.
- **Resilience:** infrastructure is spread over several availability zones, and recovery procedures are tested at least twice a year.

## Merchant responsibilities

You are responsible for keeping secret keys confidential, using restricted keys with the narrowest possible scopes, requiring two-factor authentication for team members, and verifying webhook signatures. Webhook endpoints must use HTTPS with a valid, publicly trusted certificate. Remove dashboard access promptly when someone leaves your organization. Keep your server software and the Ledgerline SDKs up to date; we recommend major version 5 or later.

## Incident response

If we discover an incident that affects your data, we notify you without undue delay and in any case within 72 hours of confirmation, together with the facts we have and the steps we are taking. If you discover a problem with your own systems, such as a leaked key, roll the key at once and contact us.

## Reporting vulnerabilities

Please report suspected vulnerabilities through the responsible disclosure form. We acknowledge reports within two business days and do not take legal action against good-faith research that follows the program rules.
