# Profile screen

The `shared` Kotlin Multiplatform library targets Android and iOS. The Android UI lives in `androidMain`. Its existing dependencies include AndroidX Fragment, Lifecycle with `lifecycleScope` and `repeatOnLifecycle`, and kotlinx.coroutines with StateFlow.

The host calls `updateName` even while the screen is stopped. Navigation can stop and restart the same view or recreate the view on the same fragment.
