# iOS SDK

The Ledgerline iOS SDK lets you collect card details inside your iPhone or iPad application without the numbers ever reaching your servers. The SDK sends the details directly to Ledgerline and returns a payment method token that your backend can use to create a charge. This approach keeps your PCI scope small.

## Requirements

The SDK supports iOS 15 and later and is written in Swift. It can be added with Swift Package Manager or CocoaPods. The package name is `Ledgerline` and the repository lives under the `ledgerline` organization.

## Installation

With Swift Package Manager, open your project in Xcode, choose to add a package dependency and enter the repository address. Select version 5.0 or later. With CocoaPods, add `pod 'Ledgerline', '~> 5.0'` to your Podfile and run `pod install`.

## Configuration

Configure the SDK once, as early as possible, with a publishable key. Never embed a secret key in a mobile application, because it can be extracted from the app bundle.

```swift
import Ledgerline

LedgerlineConfiguration.shared.publishableKey = "pk_test_example"
```

## Collecting a card

The SDK offers a ready-made card entry sheet that validates the number, expiry date and security code as the customer types, and supports Apple Pay where it is enabled for your account.

```swift
let sheet = CardEntrySheet(amountDescription: "Order 8841")
sheet.present(from: self) { result in
    switch result {
    case .completed(let paymentMethod):
        sendToBackend(paymentMethod.id)
    case .canceled:
        break
    case .failed(let error):
        show(error.localizedDescription)
    }
}
```

## Creating the charge

Send the returned payment method identifier to your server, and create the charge there with your secret key and an idempotency key. Never trust a client to tell you the amount. Calculate it on the server from your own order data.

## Customization

You can adjust colors, fonts and corner radii through the appearance object so that the sheet matches your application. The SDK supports dark mode and Dynamic Type, and the labels are localized in more than 20 languages.

## Testing

Use a `pk_test_` key and the test card number 4242 4242 4242 4242 with any future expiry date and any security code. The simulator supports the card sheet, but Apple Pay must be tested on a physical device.

## Distribution notes

Include a clear purpose string if you request camera access for card scanning. Review the SDK's privacy manifest, which is bundled with the package, when you complete your App Store privacy answers.
