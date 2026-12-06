# Glossary: Security Terms

This glossary defines security terms used in the Ledgerline documentation and in the dashboard. Practical instructions are given in the security and two-factor authentication guides.

## Authentication

The process of proving identity. For the API, authentication is performed with a key. For the dashboard, it is performed with a password and optionally a second factor.

## Authorization

The decision about what an authenticated party may do. In Ledgerline, authorization is controlled by key scopes and by dashboard team roles.

## Two-factor authentication

A sign-in method that requires a password plus a second proof, such as a code from an authenticator app. It protects accounts when a password is stolen.

## Least privilege

The principle of granting only the permissions that a person or system needs. Restricted keys and limited roles implement this principle.

## Key rotation

The practice of replacing a credential on a regular schedule or after suspected exposure. Rolling a key creates an overlap window, 24 hours by default and at most 7 days.

## HMAC

A hash-based message authentication code. Webhook signatures are an HMAC-SHA256 computed over the timestamp and payload using the signing secret.

## Replay attack

An attack in which a captured message is sent again later. Webhook verification rejects signatures whose timestamp is more than 300 seconds away from the current time.

## TLS

Transport Layer Security, the protocol that encrypts data in transit. All API traffic and all webhook endpoints must use HTTPS with a valid, publicly trusted certificate.

## Tokenization

Replacing sensitive card data with a non-sensitive token. Tokens can be stored and used by your systems without exposing card numbers.

## Encryption at rest

Protection of stored data with encryption so that it cannot be read from disk without the keys.

## Audit log

A chronological record of security-relevant actions in the dashboard, such as key creation and role changes.

## Session timeout

The period of inactivity after which a dashboard user is signed out automatically.
