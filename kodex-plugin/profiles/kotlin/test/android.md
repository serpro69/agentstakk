# Android test coverage

## Resolve the runtime

Trace the applied plugin, variant, source-set mappings, test dependencies and runner to the configured task. Identify which checks run [locally and on a device](https://developer.android.com/training/testing/fundamentals). A host test can exercise the logic behind a screen without launching that screen on Android.

Treat directory names as clues. For example, `androidTest` can mean local tests in a [legacy KMP layout](https://kotlinlang.org/docs/multiplatform/multiplatform-android-layout.html) or instrumentation in a [standard Android module](https://developer.android.com/studio/test/test-in-android-studio). Check whether the project enables [KMP host and device tests](https://developer.android.com/kotlin/multiplatform/plugin) and follow custom wiring.

## Verify the changed behavior

- Match the check to the contract. For a lifecycle change, exercise the relevant transitions, including stop, restart or recreation where applicable. Check that updates resume once and destroyed views stop receiving them.
- Before running, confirm the required SDK, build tools and runner. For [instrumentation](https://developer.android.com/studio/test/command-line), check the required device, emulator or managed device environment. Preserve variant and device filters.
- Report host and device results separately by task and variant. If a prerequisite is unavailable, name the missing check and affected behavior. Credit only the evidence available for each runtime.
