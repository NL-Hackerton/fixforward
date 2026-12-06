# Android SDK

The Ledgerline Android SDK lets you collect card details inside your Android application and exchange them for a payment method token. Card numbers go directly from the device to Ledgerline, so they never pass through your servers, which keeps your PCI scope small.

## Requirements

The SDK supports Android 7.0 (API level 24) and later. It is written in Kotlin and is also usable from Java. The library is published to Maven Central under the group `com.ledgerline`.

## Installation

Add the dependency to your module's Gradle file:

```kotlin
dependencies {
    implementation("com.ledgerline:ledgerline-android:5.0.0")
}
```

Sync the project after you edit the file. Check the release notes for the latest 5.x version.

## Configuration

Initialize the SDK in your `Application` class with a publishable key. Never put a secret key in the application, because the package can be decompiled and the key extracted.

```kotlin
class ShopApp : Application() {
    override fun onCreate() {
        super.onCreate()
        Ledgerline.init(this, "pk_test_example")
    }
}
```

## Collecting a card

The SDK provides a prebuilt card entry activity that validates the number, expiry date and security code, supports autofill and works with Google Pay when it is enabled for your account.

```kotlin
val launcher = registerForActivityResult(CardEntryContract()) { result ->
    when (result) {
        is CardEntryResult.Completed -> sendToBackend(result.paymentMethod.id)
        is CardEntryResult.Canceled -> Unit
        is CardEntryResult.Failed -> showError(result.error.message)
    }
}
launcher.launch(CardEntryConfig(amountDescription = "Order 8841"))
```

## Creating the charge

Pass the payment method identifier to your server and create the charge there with your secret key and an idempotency key. Compute the amount on the server from your own records, and never accept an amount sent by the client without checking it.

## Customization

Provide a theme overlay to change colors, typography and shapes. The SDK follows the system dark theme by default and respects font scaling. Strings are localized into more than 20 languages, and you can override any of them in your own resources.

## Testing

Use a `pk_test_` key together with the test card number 4242 4242 4242 4242, any future expiry date and any security code. Google Pay can be tried on an emulator that has the Play Services image, using the test environment setting.

## Release builds

If you enable code shrinking, the SDK ships its own consumer rules for R8, so no extra configuration is needed. Keep the SDK updated, because security fixes are delivered through minor releases of major version 5.
