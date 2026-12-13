# Coroutine and Flow tests

## Control scheduling

Use the project's existing test setup. With [kotlinx-coroutines-test](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-test/), return `runTest` directly from the test and share its `testScheduler` across test dispatchers. Check which dispatcher actually runs each delay. Work on a real dispatcher can escape virtual time. Use the project's injection points and restore any [Main dispatcher override](https://developer.android.com/kotlin/coroutines/test) after the test.

Check the resolved library version for [opt-in requirements](https://kotlinlang.org/docs/opt-in-requirements.html) on scheduler helpers such as `runCurrent()` and `advanceUntilIdle()`. Follow the project's opt-in convention so new warnings do not break strict builds.

Use `runCurrent()` to start queued work at the current instant. [Advancing time](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-test/kotlinx.coroutines.test/-test-coroutine-scheduler/advance-time-by.html) can leave work at the exact endpoint queued. Run that work explicitly when the assertion needs it. Draining the scheduler before a cancellation check can let the operation finish normally.

## Observe cancellation and cleanup

- Start collection and establish that work is in flight using an emission or another observable signal. Cancel while the operation is pending, wait for termination and assert the resulting values, absence of late effects and release of owned resources. Checking a job flag alone can miss a swallowed cancellation.
- For [Flow tests](https://developer.android.com/kotlin/flow/test), subscribe before triggering events. Assert the sequence when each emission matters. For conflated state, check the intended state without assuming every intermediate value is delivered.
- Bound collection of non-terminating streams. Cancel and join collectors owned by the test, or use the test's background scope for automatic cleanup. When cleanup itself is under test, wait for it before asserting.
