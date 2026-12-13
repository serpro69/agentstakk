# Android lifecycle ownership

## Separate screen state from view lifetime

Follow the module's existing architecture. Keep work that should survive view recreation with its existing state owner. Expose [read-only UI state](https://developer.android.com/kotlin/flow/stateflow-and-sharedflow) and keep mutation with the producer. Check what a returning observer should receive, especially when a one-time event must not replay.

A [Fragment's view](https://developer.android.com/guide/fragments/lifecycle) can be destroyed while the fragment survives. Release bindings and listeners with that view. Keep views, activities and their contexts out of [longer-lived owners](https://developer.android.com/topic/libraries/architecture/viewmodel). Use an application context only for work that can use its lifetime and capabilities.

## Collect only while the UI needs updates

- Identify the lifecycle owner and active state for the actual UI. For a Fragment view, install the observer once per view in `onViewCreated`. With AndroidX Lifecycle, a typical pattern is to launch in `viewLifecycleOwner.lifecycleScope` and collect inside [`viewLifecycleOwner.repeatOnLifecycle(Lifecycle.State.STARTED)`](https://developer.android.com/topic/libraries/architecture/views/coroutines-views) when visibility is the contract.
- The view scope alone survives a stop. Starting another long-lived observer on every start can accumulate collectors. Keep collection inside the repeating block so leaving the active state cancels it. Use the project's equivalent lifecycle-aware mechanism for other UI frameworks.
- Update views on the main thread. Keep calls [safe from the main thread](https://developer.android.com/kotlin/coroutines/coroutines-best-practices) by moving blocking or CPU-heavy work off it at the layer that owns the operation.

Check start, stop, a state change while stopped, restart and view recreation. Verify that stopped views receive no updates, the current view resumes with the intended state, and the old view has no surviving collector. Count subscriptions as well as visible updates because duplicate renders can look identical.
