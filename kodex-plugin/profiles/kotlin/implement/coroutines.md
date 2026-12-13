# Coroutine ownership and cancellation

## Tie work to its owner

- Identify who needs the result, how long the work may run and who observes failures. Keep caller-owned work in the caller's scope. Use [structured concurrency](https://kotlinlang.org/docs/coroutines-basics.html) when concurrent children must finish before returning. Work that must outlive the call needs an existing longer-lived owner and an explicit shutdown path.
- Decide what happens if one child fails. In an ordinary scope a non-cancellation failure can cancel the parent and siblings. Use [supervision](https://kotlinlang.org/docs/exception-handling.html#supervision) only for independent work and handle each child's failure. Await results that callers depend on.

## Preserve cancellation

- Recover only from the expected failure around the operation that can raise it. [`runCatching`](https://kotlinlang.org/api/core/kotlin-stdlib/kotlin/run-catching.html) captures any throwable, including `CancellationException`. If a broad catch or result conversion is necessary, rethrow cancellation before applying a fallback, retrying or publishing a failure. Propagate unrelated errors.
- A suspending function can still block its thread. Move blocking I/O and expensive computation to the project's appropriate I/O and CPU dispatchers respectively. A dispatcher switch alone cannot interrupt a blocking call. Use the operation's cancellation mechanism where available. In long loops without suspension, [check for cancellation](https://kotlinlang.org/api/kotlinx.coroutines/kotlinx-coroutines-core/kotlinx.coroutines/ensure-active.html).
- Release owned resources in `finally`. Check success, recoverable failure and cancellation separately. Cancel while work is pending and verify cleanup runs without returning a fallback or starting another attempt.

## Follow the Flow lifetime

Each collector of a [cold Flow](https://kotlinlang.org/docs/coroutines-flow.html) starts new upstream work. For shared streams, check the producer's scope, sharing policy and replay behavior separately from the collector's lifetime. Bind collection to its consumer, unregister callbacks on cancellation and check that a resubscription leaves no duplicate work.
