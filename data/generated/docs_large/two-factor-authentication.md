# Two-Factor Authentication

Two-factor authentication, often shortened to 2FA, protects your dashboard account by requiring a second proof of identity in addition to your password. Even if your password is stolen, an attacker cannot sign in without the second factor. Ledgerline recommends that every team member enables it, and accounts can require it for the whole team.

## Supported methods

- **Authenticator app.** An application on your phone generates a six-digit code that changes every 30 seconds. This is the recommended method.
- **Security key.** A physical key that supports the WebAuthn standard. This method resists phishing and is recommended for owners and administrators.
- **Text message.** A code sent to your phone number. It is the least secure option because phone numbers can be transferred to another person, and it should be used only as a fallback.

## Turning on 2FA

1. Sign in to the dashboard and open your profile settings.
2. Select the security section and choose to enable two-factor authentication.
3. Pick a method. For an authenticator app, scan the displayed QR code, then enter the first code to confirm that it works.
4. Save the recovery codes that are shown. Each code can be used once if you lose your device.

## Requiring 2FA for the team

Owners can make 2FA mandatory in the team settings. Members who have not yet enabled it are asked to do so at their next sign-in and cannot use the dashboard until they complete the setup. New invitations always include the setup step.

## Signing in

After you enter your password, you are asked for the code or security key. You can choose to trust a device for 30 days, in which case the second factor is requested less often. Trusted devices are revoked automatically if you change your password.

## Losing your device

If you lose your phone or key, use one of your recovery codes to sign in and then register a new method. If you have no recovery codes, ask an owner of your account to reset your 2FA, which will require you to set it up again at the next login. Owners who are locked out can start an identity verification process with support, which takes several business days.

## Sensitive actions

Even after you sign in, some actions request the second factor again. These include viewing a secret key, changing the payout bank account and removing a team member.

## Good practice

Store recovery codes in a password manager, register more than one method, and avoid sharing a single login among several people.
