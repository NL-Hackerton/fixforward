# Accepting Cards in South Korea

Ledgerline supports payments from customers in South Korea in Korean won. This guide covers the currency rules, the customer experience and the practical steps to prepare an account for Korean customers.

## Currency

The Korean won has no minor unit. When you create a charge with the currency `krw`, the `amount` is the whole number of won. A charge for 15,000 won uses `amount: 15000`, not `1500000`. This differs from currencies such as the US dollar, where `1999` means 19.99. Always check that your price formatting code does not multiply won amounts by one hundred.

```json
{
  "amount": 15000,
  "currency": "krw",
  "payment_method": "pm_test_visa"
}
```

## Supported cards

Customers can pay with major domestic cards as well as international cards that carry a Visa or Mastercard logo. Domestic cards are issued by Korean banks and card companies, and many of them require extra verification steps when they are used online. Support for domestic cards depends on your account's verification status, so confirm in the dashboard that the Korean payment methods are enabled before launch.

## Customer authentication

Online payments in Korea commonly involve an approval step in the cardholder's banking or card application. Your checkout must give the customer enough time to complete this step. If you use the hosted payment page or the mobile SDKs, the flow is handled for you, including the redirect to the issuer's application and the return to your site. When you build your own flow, listen for the `charge.succeeded` webhook event rather than assuming success from the browser redirect.

## Installment plans

Many Korean cardholders prefer installment payments. You can offer installments of 2 to 12 months on supported cards by passing the number of months with the payment request. Interest-free installment promotions are usually funded by the issuer and are available only on selected cards and months.

## Receipts and tax

Korean customers frequently expect a cash receipt or a tax invoice. Collect the required business registration number during checkout for corporate buyers and store it as customer metadata. Issue the legal documents through your own accounting system and use Ledgerline invoices only as payment records.

## Language and presentation

Show prices in won with a thousands separator and no decimal places. Provide a Korean-language statement descriptor where possible, so that customers recognize the charge on their card statement. The dashboard and customer emails can be localized from the settings page.

## Settlement

Payouts for won charges follow the normal schedule, with funds available two business days after the charge. If your bank account uses a different currency, the payout is converted at the rate shown in your payout report. See the multi-currency pricing guide for more details on conversion.
